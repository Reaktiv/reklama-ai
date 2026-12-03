"""Avto-belgilash: hozirgi AI (YOLO-World + CLIP) rasmlarga oldindan ramka chizadi.
Natija YOLO formatida, Roboflow/CVAT ga yuklab, faqat xatolarni to'g'rilash kifoya.

    .venv/bin/python -m tools.prelabel <rasmlar_papkasi> <chiqish_papkasi> [--min-conf 0.2]

Chiqish:  <out>/images/*.jpg, <out>/labels/*.txt, <out>/data.yaml, <out>/classes.txt
Belgilash qoidalari: tools/BELGILASH.md
"""
import argparse
import shutil
from pathlib import Path

import cv2

# O'qitiladigan sinflar. Tartibni o'zgartirmang: id = ro'yxatdagi o'rni.
CLASSES = ["own_signboard", "a_frame", "sign_on_pole", "billboard", "vehicle_ad", "banner"]
# Boshqa turkumlarni yaqiniga birlashtiramiz (kam uchraydi, alohida o'qitishga ma'lumot yetmaydi)
MERGE = {"sign_on_tree": "sign_on_pole", "banner_over_road": "banner", "rooftop": "billboard",
         "pole_sign": "billboard", "advertising": "banner"}
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--min-conf", type=float, default=0.3, help="shundan past ishonchli ramkalar yozilmaydi")
    ap.add_argument("--min-area", type=float, default=0.003, help="kadr maydonining shu ulushidan kichik ramkalar tashlanadi")
    a = ap.parse_args()

    from app import config, detector
    config.AD_MIN_CONF, config.AD_MIN_CONF_BY_CAT = a.min_conf, {}   # ko'proq nomzod: o'chirish chizishdan oson

    out = Path(a.out)
    (out / "images").mkdir(parents=True, exist_ok=True)
    (out / "labels").mkdir(parents=True, exist_ok=True)
    stats = {c: 0 for c in CLASSES}
    images = [p for p in sorted(Path(a.src).rglob("*")) if p.suffix.lower() in IMG_EXT]
    for i, p in enumerate(images):
        img = cv2.imread(str(p))
        if img is None:
            continue
        h, w = img.shape[:2]
        name = f"{p.parent.name}_{p.stem}".replace(" ", "_")
        lines, seen = [], set()
        for d in detector.detect_ads(img):
            cat = MERGE.get(d.category, d.category)
            if cat not in CLASSES:
                continue
            box = d.context.get("vehicle_box", d.box) if cat == "vehicle_ad" else d.box  # mashina — butun mashina
            x1, y1, x2, y2 = [max(0.0, v) for v in box]
            x2, y2 = min(x2, w), min(y2, h)
            if (x2 - x1) * (y2 - y1) < a.min_area * w * h:
                continue
            if (cat, round(x1), round(y1), round(x2), round(y2)) in seen:   # bir mashinadagi bir nechta reklama
                continue
            seen.add((cat, round(x1), round(y1), round(x2), round(y2)))
            lines.append(f"{CLASSES.index(cat)} {(x1 + x2) / 2 / w:.5f} {(y1 + y2) / 2 / h:.5f} "
                         f"{(x2 - x1) / w:.5f} {(y2 - y1) / h:.5f}")
            stats[cat] += 1
        shutil.copy(p, out / "images" / f"{name}{p.suffix.lower()}")
        (out / "labels" / f"{name}.txt").write_text("\n".join(lines))
        print(f"[{i + 1}/{len(images)}] {name}: {len(lines)} ta ramka")
    (out / "classes.txt").write_text("\n".join(CLASSES))
    (out / "data.yaml").write_text(f"path: {out.resolve().as_posix()}\ntrain: images\nval: images\n"
                                   f"nc: {len(CLASSES)}\nnames: {CLASSES}\n")
    print("Jami ramkalar:", stats)


if __name__ == "__main__":
    main()
