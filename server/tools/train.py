"""O'z reklama detektorimizni o'qitish (YOLOv8, Victus RTX 2050 4 GB).

    .venv/bin/python -m tools.train <dataset/data.yaml> [--epochs 100] [--model yolov8s.pt] [--batch 8]

Dataset: Roboflow'dan "YOLOv8" formatida eksport (train/valid papkalari va data.yaml bilan).
Sinf nomlari tools/prelabel.py CLASSES bilan bir xil bo'lishi kerak (own_signboard, a_frame, ...).
Natija: runs/reklama/<nom>/weights/best.pt. Jonliga qo'yish:
    cp runs/reklama/<nom>/weights/best.pt weights/reklama-best.pt
    va reklama-live xizmatiga DETECTOR=yolo YOLO_MODEL=weights/reklama-best.pt
GPU 4 GB: jonli server ham GPU ishlatadi. Xotira yetmasa --batch 4 yoki o'qitish vaqtida reklama-live ni to'xtating.
"""
import argparse
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--model", default="yolov8s.pt")
    ap.add_argument("--epochs", type=int, default=100)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--name", default="v1")
    ap.add_argument("--patience", type=int, default=25)
    ap.add_argument("--resume", action="store_true", help="runs/reklama/<name>/weights/last.pt dan davom ettirish")
    a = ap.parse_args()

    if a.resume:   # uzilib qolgan o'qitishni oxirgi saqlangan bosqichdan davom ettirish
        from ultralytics import YOLO
        last = Path("runs/reklama").resolve() / a.name / "weights" / "last.pt"
        model = YOLO(str(last))
        model.train(resume=True)
        m = model.val()
        print("mAP50:", round(m.box.map50, 3), "mAP50-95:", round(m.box.map, 3))
        return

    import yaml
    from ultralytics import YOLO

    # Roboflow data.yaml da yo'llar "../train/images" ko'rinishida — papkaga nisbatan mutlaq yo'lga aylantiramiz
    src = Path(a.data).resolve()
    cfg = yaml.safe_load(src.read_text())
    root = Path(cfg.get("path") or src.parent)
    root = root if root.is_absolute() else (src.parent / root).resolve()
    def fix(v):
        p = Path(v)
        cands = [p, root / p, src.parent / p.as_posix().removeprefix("../")]
        return str(next((c.resolve() for c in cands if c.exists()), root / p))
    for k in ("train", "val", "test"):
        if cfg.get(k):   # bitta yo'l yoki ro'yxat (masalan haqiqiy + sun'iy rasmlar)
            cfg[k] = [fix(v) for v in cfg[k]] if isinstance(cfg[k], list) else fix(cfg[k])
    cfg["path"] = str(root)
    fixed = src.with_name("data.fixed.yaml")
    fixed.write_text(yaml.safe_dump(cfg, allow_unicode=True))

    model = YOLO(a.model)
    model.train(data=str(fixed), epochs=a.epochs, imgsz=a.imgsz, batch=a.batch,
                patience=a.patience, project=str(Path("runs/reklama").resolve()), name=a.name, exist_ok=True,
                workers=4, cos_lr=True, close_mosaic=10,
                fliplr=0.5, degrees=3, hsv_v=0.5)   # yozuvlar ko'zgu holatda ham reklama bo'lib qoladi
    m = model.val()
    print("mAP50:", round(m.box.map50, 3), "mAP50-95:", round(m.box.map, 3))
    for j, ci in enumerate(m.box.ap_class_index):
        print(f"  {model.names[int(ci)]:14s} mAP50={m.box.ap50[j]:.3f}")


if __name__ == "__main__":
    main()
