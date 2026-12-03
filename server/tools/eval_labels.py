"""Belgilangan (YOLO format) test to'plamida hozirgi AI va o'qitilgan modelni solishtirish.

    .venv/bin/python -m tools.eval_labels <test_papka> [--trained runs/reklama/v1/weights/best.pt]

<test_papka> ichida images/ va labels/ (Roboflow eksportidagi test/ yoki valid/).
Har sinf uchun ramka darajasida (IoU >= 0.5) precision / recall va F1 chiqaradi.
Jonli bazaga hech narsa yozmaydi.
"""
import argparse
import os
from collections import Counter
from pathlib import Path

import cv2

from tools.prelabel import CLASSES, MERGE

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0


def load_gt(lbl: Path, w, h):
    out = []
    if lbl.exists():
        for line in lbl.read_text().split("\n"):
            p = line.split()
            if len(p) == 5:
                c, x, y, bw, bh = int(p[0]), *map(float, p[1:])
                out.append((CLASSES[c], ((x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h)))
    return out


def evaluate(predict, items, iou_thr=0.5):
    tp, fp, fn = Counter(), Counter(), Counter()
    for img, gt in items:
        preds = predict(img)
        used = set()
        for cat, box, _ in sorted(preds, key=lambda p: -p[2]):
            best, bj = 0, None
            for j, (gc, gb) in enumerate(gt):
                if j not in used and gc == cat and iou(box, gb) > best:
                    best, bj = iou(box, gb), j
            if best >= iou_thr:
                tp[cat] += 1; used.add(bj)
            else:
                fp[cat] += 1
        for j, (gc, _) in enumerate(gt):
            if j not in used:
                fn[gc] += 1
    rows = {}
    for c in CLASSES:
        p = tp[c] / max(1, tp[c] + fp[c]); r = tp[c] / max(1, tp[c] + fn[c])
        rows[c] = (round(p, 2), round(r, 2), round(2 * p * r / max(1e-9, p + r), 2), tp[c] + fn[c])
    T, F, N = sum(tp.values()), sum(fp.values()), sum(fn.values())
    p, r = T / max(1, T + F), T / max(1, T + N)
    rows["JAMI"] = (round(p, 2), round(r, 2), round(2 * p * r / max(1e-9, p + r), 2), T + N)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--trained")
    ap.add_argument("--conf", type=float, default=0.25, help="o'qitilgan model uchun chegara")
    a = ap.parse_args()
    root = Path(a.root)
    items = []
    for p in sorted((root / "images").iterdir()):
        if p.suffix.lower() in IMG_EXT:
            img = cv2.imread(str(p))
            items.append((img, load_gt(root / "labels" / (p.stem + ".txt"), img.shape[1], img.shape[0])))
    print(f"{len(items)} ta rasm, {sum(len(g) for _, g in items)} ta belgilangan reklama")

    results = {}
    from app import detector

    def current(img):
        out = []
        for d in detector.detect_ads(img):
            cat = MERGE.get(d.category, d.category)
            if cat in CLASSES:
                box = d.context.get("vehicle_box", d.box) if cat == "vehicle_ad" else d.box
                out.append((cat, box, d.confidence))
        return out
    results["hozirgi (YOLO-World+CLIP)"] = evaluate(current, items)

    if a.trained:
        from ultralytics import YOLO
        m = YOLO(a.trained)

        def trained(img):
            r = m.predict(img, conf=a.conf, verbose=False)[0]
            return [(r.names[int(b.cls)], tuple(b.xyxy[0].tolist()), float(b.conf)) for b in r.boxes]
        results["o'qitilgan"] = evaluate(trained, items)

        def ensemble(img):
            """Ikkalasining birlashmasi: ustma-ust tushgan ramkadan (IoU>0.5) ishonchlirog'i qoladi."""
            out = []
            for p in sorted(current(img) + trained(img), key=lambda p: -p[2]):
                if all(iou(p[1], o[1]) < 0.5 for o in out):
                    out.append(p)
            return out
        results["birlashma (hozirgi + o'qitilgan)"] = evaluate(ensemble, items)

    for name, rows in results.items():
        print(f"\n=== {name} ===\n{'sinf':14s} precision recall  F1   (jami)")
        for c, (p, r, f, n) in rows.items():
            print(f"{c:14s} {p:<9} {r:<7} {f:<5} ({n})")


if __name__ == "__main__":
    os.environ.setdefault("DATA_DIR", "/tmp/reklama-eval-data")
    main()
