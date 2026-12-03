"""Kam uchraydigan reklama turlari uchun sun'iy o'qitish rasmlari.

Haqiqiy ko'cha rasmlari (faqat train qismi) fon bo'ladi, ularga quyidagilar qo'shiladi:
  * a_frame      — chizilgan ikki oyoqli A-taxta, ichida haqiqiy reklama bo'lagi (banner/bilbord kesmalari);
  * sign_on_pole — kulrang ustun va unga mahkamlangan vertikal banner (ramka faqat bannerga);
  * vehicle_ad   — haqiqiy reklamali mashina kesmalari (aks ettirish, o'lcham, yorug'lik o'zgarishi bilan).
Har bir obyekt fon yorug'ligi va xiraligiga moslanadi, chetlari yumshatiladi. Mavjud ramkalar ustiga qo'yilmaydi.

    python -m tools.synth <dataset_root> <out_dir> --n 300
<dataset_root> — train/images + train/labels bo'lgan YOLO dataset (test va valid ishlatilmaydi).
"""
import argparse
import random
from pathlib import Path

import cv2
import numpy as np

CLASSES = ["own_signboard", "a_frame", "sign_on_pole", "billboard", "vehicle_ad", "banner"]
A_FRAME, POLE, VEH = 1, 2, 4
IMG_EXT = {".jpg", ".jpeg", ".png"}


def read_labels(p):
    out = []
    if p.exists():
        for line in p.read_text().split("\n"):
            s = line.split()
            if len(s) == 5:
                out.append([int(s[0])] + [float(v) for v in s[1:]])
    return out


def to_xyxy(r, w, h):
    _, x, y, bw, bh = r
    return [(x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h]


def iou(a, b):
    """Kichikroq ramkaga nisbatan ustma-ustlik: obyekt boshqasini to'sib qo'ymasin."""
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    small = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    return ix * iy / small if small > 0 else 0


def collect_crops(root):
    """Reklama tekstura bo'laklari (banner/bilbord) va reklamali mashina kesmalari."""
    textures, vehicles = [], []
    for img_p in sorted((root / "train" / "images").iterdir()):
        if img_p.suffix.lower() not in IMG_EXT:
            continue
        img = cv2.imread(str(img_p)); h, w = img.shape[:2]
        for r in read_labels(root / "train" / "labels" / (img_p.stem + ".txt")):
            x1, y1, x2, y2 = [int(v) for v in to_xyxy(r, w, h)]
            x1, y1, x2, y2 = max(0, x1), max(0, y1), min(w, x2), min(h, y2)
            if x2 - x1 < 20 or y2 - y1 < 20:
                continue
            crop = img[y1:y2, x1:x2].copy()
            if r[0] in (3, 5):               # bilbord, banner — reklama mazmuni
                textures.append(crop)
            elif r[0] == VEH:
                vehicles.append(crop)
    return textures, vehicles


def match_tone(patch, bg_region):
    """Obyektni fonning yorqinligi va kontrastiga yaqinlashtiradi."""
    p = patch.astype(np.float32); b = bg_region.astype(np.float32)
    pm, ps = p.mean(), p.std() + 1e-3
    bm, bs = b.mean(), b.std() + 1e-3
    k = random.uniform(0.35, 0.65)            # to'liq emas, qisman moslash
    p = (p - pm) * (1 + k * (bs / ps - 1)) + pm + k * (bm - pm)
    return np.clip(p, 0, 255).astype(np.uint8)


def blend(bg, patch, mask, x, y):
    """patch ni (x, y) ga yumshoq chetlar bilan joylashtiradi. mask: 0..1 float."""
    h, w = patch.shape[:2]
    H, W = bg.shape[:2]
    if x < 0 or y < 0 or x + w > W or y + h > H:
        return False
    roi = bg[y:y + h, x:x + w].astype(np.float32)
    m = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.2)[..., None]
    bg[y:y + h, x:x + w] = (roi * (1 - m) + patch.astype(np.float32) * m).astype(np.uint8)
    return True


def feather(shape, frac=0.12):
    """Chetlari asta-sekin shaffoflashadigan niqob — to'rtburchak chegarasi ko'rinmasin."""
    h, w = shape
    ry = np.minimum(np.arange(h), np.arange(h)[::-1]) / max(1, h * frac)
    rx = np.minimum(np.arange(w), np.arange(w)[::-1]) / max(1, w * frac)
    return np.clip(np.minimum(ry[:, None], rx[None, :]), 0, 1).astype(np.float32)


def degrade(patch, scale_hint):
    """Kichik obyektlar uzoqdan olingandek xiraroq bo'lsin; biroz shovqin."""
    if scale_hint < 60 and random.random() < 0.7:
        patch = cv2.GaussianBlur(patch, (3, 3), random.uniform(0.4, 1.0))
    noise = np.random.normal(0, random.uniform(1, 4), patch.shape).astype(np.float32)
    return np.clip(patch.astype(np.float32) + noise, 0, 255).astype(np.uint8)


def make_aframe(textures, height):
    """Old tomondan ko'rinadigan A-taxta: trapetsiya ramka, ichida reklama, pastda oyoqlar."""
    width = int(height * random.uniform(0.5, 0.75))
    canvas = np.zeros((height, width, 3), np.uint8)
    mask = np.zeros((height, width), np.float32)
    top_w = int(width * random.uniform(0.75, 0.9)); inset = (width - top_w) // 2
    board_h = int(height * random.uniform(0.82, 0.9))
    poly = np.array([[inset, 0], [inset + top_w, 0], [width - 1, board_h], [0, board_h]], np.int32)
    frame_color = random.choice([(25, 25, 25), (230, 230, 230), (40, 40, 140), (20, 90, 160), (60, 60, 60)])
    cv2.fillPoly(canvas, [poly], frame_color); cv2.fillPoly(mask, [poly], 1.0)
    # reklama yuzasi
    t = random.choice(textures)
    m = max(2, int(width * 0.08))
    face = np.array([[inset + m, m], [inset + top_w - m, m], [width - 1 - m, board_h - m], [m, board_h - m]], np.float32)
    src = np.array([[0, 0], [t.shape[1], 0], [t.shape[1], t.shape[0]], [0, t.shape[0]]], np.float32)
    if random.random() < 0.5:   # ba'zan bo'r doska (qora fon + oq yozuv)
        board = np.full((t.shape[0], t.shape[1], 3), random.choice([20, 35]), np.uint8)
        for _ in range(random.randint(3, 6)):
            yy = random.randint(5, max(6, t.shape[0] - 5))
            cv2.line(board, (random.randint(2, 10), yy), (random.randint(t.shape[1] // 2, t.shape[1] - 2), yy),
                     (220, 220, 220), max(1, t.shape[0] // 25))
        t = board
    M = cv2.getPerspectiveTransform(src, face)
    warped = cv2.warpPerspective(t, M, (width, height))
    fmask = np.zeros((height, width), np.uint8); cv2.fillPoly(fmask, [face.astype(np.int32)], 255)
    canvas[fmask > 0] = warped[fmask > 0]
    # oyoqlar
    leg = max(2, width // 14)
    cv2.line(canvas, (2, board_h), (0, height - 1), frame_color, leg); cv2.line(mask, (2, board_h), (0, height - 1), 1.0, leg)
    cv2.line(canvas, (width - 3, board_h), (width - 1, height - 1), frame_color, leg)
    cv2.line(mask, (width - 3, board_h), (width - 1, height - 1), 1.0, leg)
    if random.random() < 0.5:
        canvas, mask = canvas[:, ::-1].copy(), mask[:, ::-1].copy()
    return canvas, mask


def paste_pole_banner(bg, textures, existing):
    """Ustun (yerdan tepaga) va unga osilgan vertikal banner. Qaytaradi: banner ramkasi yoki None."""
    H, W = bg.shape[:2]
    for _ in range(20):
        x = random.randint(int(W * 0.05), int(W * 0.95))
        ground = random.randint(int(H * 0.55), int(H * 0.8))
        pole_h = int(H * random.uniform(0.35, 0.6)); top = max(0, ground - pole_h)
        bw = int(pole_h * random.uniform(0.12, 0.2)); bh = int(bw * random.uniform(2.0, 3.2))
        by = top + int(pole_h * random.uniform(0.08, 0.25))
        side = random.choice([-1, 1])
        bx = x + 3 if side > 0 else x - 3 - bw
        box = [bx, by, bx + bw, by + bh]
        if box[0] < 0 or box[2] >= W or box[3] >= ground:
            continue
        if any(iou(box, e) > 0.05 for e in existing):
            continue
        pw = max(3, int(W * random.uniform(0.005, 0.009)))
        g = random.randint(95, 175); color = (g, g + random.randint(-6, 6), g + random.randint(-6, 6))
        cv2.rectangle(bg, (x - pw // 2, top), (x + pw // 2, ground), color, -1)
        cv2.rectangle(bg, (x - pw // 2 - 1, top), (x + pw // 2 + 1, top + 3), (90, 90, 90), -1)
        t = random.choice(textures)
        t = cv2.resize(t, (bw, bh)) if random.random() < 0.5 else cv2.resize(cv2.rotate(t, cv2.ROTATE_90_CLOCKWISE), (bw, bh))
        t = degrade(match_tone(t, bg[by:by + bh, bx:bx + bw]), bh)
        mask = np.ones((bh, bw), np.float32)
        blend(bg, t, mask, bx, by)
        # mahkamlash qavslari
        for yy in (by + 2, by + bh - 3):
            cv2.line(bg, (x, yy), (bx + (0 if side > 0 else bw), yy), (70, 70, 70), max(1, pw // 2))
        return box
    return None


def paste_object(bg, patch, mask, existing, y_range, h_range):
    H, W = bg.shape[:2]
    for _ in range(20):
        th = int(H * random.uniform(*h_range))
        tw = int(patch.shape[1] * th / patch.shape[0])
        if tw < 8 or tw > W * 0.8:
            continue
        p = cv2.resize(patch, (tw, th)); m = cv2.resize(mask, (tw, th))
        x = random.randint(0, W - tw); y_bottom = int(H * random.uniform(*y_range)); y = y_bottom - th
        if y < 0:
            continue
        box = [x, y, x + tw, y + th]
        if any(iou(box, e) > 0.05 for e in existing):
            continue
        p = degrade(match_tone(p, bg[y:y + th, x:x + tw]), th)
        if blend(bg, p, m, x, y):
            return box
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root"); ap.add_argument("out")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    random.seed(a.seed); np.random.seed(a.seed)
    root, out = Path(a.root), Path(a.out)
    (out / "images").mkdir(parents=True, exist_ok=True); (out / "labels").mkdir(parents=True, exist_ok=True)
    textures, vehicles = collect_crops(root)
    bgs = [p for p in sorted((root / "train" / "images").iterdir()) if p.suffix.lower() in IMG_EXT]
    print(f"{len(bgs)} fon, {len(textures)} tekstura, {len(vehicles)} mashina kesmasi")
    counts = {A_FRAME: 0, POLE: 0, VEH: 0}
    for i in range(a.n):
        bp = random.choice(bgs)
        bg = cv2.imread(str(bp)); H, W = bg.shape[:2]
        labels = read_labels(root / "train" / "labels" / (bp.stem + ".txt"))
        existing = [to_xyxy(r, W, H) for r in labels]
        new = []
        kinds = random.sample([A_FRAME, POLE, VEH], k=random.choice([1, 2, 2, 3]))
        for kind in kinds:
            for _ in range(random.choice([1, 1, 2])):
                if kind == A_FRAME:
                    hpx = int(H * random.uniform(0.08, 0.22))
                    patch, mask = make_aframe(textures, max(24, hpx))
                    box = paste_object(bg, patch, mask, existing + new, (0.62, 0.9), (0.08, 0.22))
                elif kind == POLE:
                    box = paste_pole_banner(bg, textures, existing + new)
                else:
                    v = random.choice(vehicles)
                    if random.random() < 0.5:
                        v = v[:, ::-1].copy()
                    mask = feather(v.shape[:2])
                    box = paste_object(bg, v, mask, existing + new, (0.7, 0.98), (0.15, 0.4))
                if box:
                    new.append(box); labels.append([kind] + [
                        (box[0] + box[2]) / 2 / W, (box[1] + box[3]) / 2 / H, (box[2] - box[0]) / W, (box[3] - box[1]) / H])
                    counts[kind] += 1
        name = f"synth_{i:04d}"
        cv2.imwrite(str(out / "images" / f"{name}.jpg"), bg, [cv2.IMWRITE_JPEG_QUALITY, random.randint(75, 92)])
        (out / "labels" / f"{name}.txt").write_text("\n".join(
            f"{r[0]} {r[1]:.5f} {r[2]:.5f} {r[3]:.5f} {r[4]:.5f}" for r in labels))
    print("qo'shildi:", {CLASSES[k]: v for k, v in counts.items()})


if __name__ == "__main__":
    main()
