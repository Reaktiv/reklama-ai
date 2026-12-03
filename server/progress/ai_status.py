"""AI o'qitish jarayoni holati: collector.py /ai.json orqali beradi.

Manbalar (EVAL_DIR, standart ~/eval):
  dev/runs/reklama/<nom>/results.csv, args.yaml  — Ultralytics o'qitish natijalari (har epoch)
  ai_stages.json   — bosqichlar ro'yxati [{"title":..., "state": "done|running|todo", "note":...}]
  ai_results.json  — solishtirish natijalari [{"name":..., "f1":..., "precision":..., "recall":..., "live": bool}]
Jonli serverda qaysi model ishlayotgani systemd drop-in faylidan o'qiladi.
"""
import csv
import json
import os
import time
from pathlib import Path

EVAL = Path(os.getenv("EVAL_DIR", Path.home() / "eval"))
RUNS = EVAL / "dev" / "runs" / "reklama"
DROPIN = Path.home() / ".config/systemd/user/reklama-live.service.d/extra-model.conf"
CLASSES = ["own_signboard", "a_frame", "sign_on_pole", "billboard", "vehicle_ad", "banner"]
CLASS_UZ = {"own_signboard": "Peshlavha", "a_frame": "Shtender", "sign_on_pole": "Ustundagi",
            "billboard": "Bilbord", "vehicle_ad": "Mashinadagi", "banner": "Banner"}


def _read_json(p, default):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return default


def _args(run):
    out = {}
    try:
        for line in (run / "args.yaml").read_text().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip()
    except Exception:
        pass
    return out


def _running(run):
    """results.csv oxirgi 90 soniyada o'zgargan bo'lsa — o'qitish ketyapti."""
    files = [run / "results.csv", run / "weights" / "last.pt"]
    newest = max((f.stat().st_mtime for f in files if f.exists()), default=0)
    return time.time() - newest < 90


def _run_info(run):
    rows = []
    try:
        with open(run / "results.csv") as f:
            for r in csv.DictReader(f):
                r = {k.strip(): v for k, v in r.items()}
                rows.append({"epoch": int(float(r["epoch"])),
                             "map50": round(float(r.get("metrics/mAP50(B)", 0)), 3),
                             "precision": round(float(r.get("metrics/precision(B)", 0)), 3),
                             "recall": round(float(r.get("metrics/recall(B)", 0)), 3),
                             "time": float(r.get("time", 0))})
    except Exception:
        pass
    a = _args(run)
    epochs = int(a.get("epochs", 0) or 0)
    patience = int(a.get("patience", 0) or 0)
    best = max(rows, key=lambda r: r["map50"]) if rows else None
    running = bool(rows) and _running(run)
    # Erta to'xtash: eng yaxshi epochdan keyin patience epoch o'tsa tugaydi
    expected_end = min(epochs, (best["epoch"] + patience) if best and patience else epochs) if rows else epochs
    per_epoch = (rows[-1]["time"] / len(rows)) if rows else 0
    left_s = max(0, (expected_end - len(rows))) * per_epoch if running else 0
    return {"name": run.name, "epochs": epochs, "patience": patience, "imgsz": a.get("imgsz"),
            "done": len(rows), "expected_end": expected_end, "running": running,
            "best": best, "history": [{"e": r["epoch"], "m": r["map50"]} for r in rows],
            "eta_min": round(left_s / 60, 1),
            "finished": bool(rows) and not running,
            "data": a.get("data", "")}


def _dataset(data_yaml):
    """Har split uchun rasm va har sinf uchun ramka soni."""
    root = Path(data_yaml).parent if data_yaml else None
    if not root or not root.exists():
        return {}
    out = {"splits": {}, "classes": {c: 0 for c in CLASSES}}
    for split in ("train", "valid", "test"):
        lbl = root / split / "labels"
        if not lbl.exists():
            continue
        files = list(lbl.glob("*.txt"))
        out["splits"][split] = len(files)
        for f in files:
            for line in f.read_text().splitlines():
                s = line.split()
                if len(s) == 5 and int(s[0]) < len(CLASSES):
                    out["classes"][CLASSES[int(s[0])]] += 1
    out["classes_uz"] = [{"key": k, "name": CLASS_UZ[k], "n": v} for k, v in out["classes"].items()]
    return out


def _live_model():
    try:
        txt = DROPIN.read_text()
    except Exception:
        return {"extra_model": None, "desc": "Faqat YOLO-World + CLIP"}
    model = next((l.split("=", 2)[-1] for l in txt.splitlines() if "EXTRA_MODEL=" in l), None)
    return {"extra_model": Path(model).name if model else None,
            "desc": f"YOLO-World + CLIP + {Path(model).stem}" if model else "Faqat YOLO-World + CLIP"}


def ai_status():
    runs = sorted([r for r in RUNS.iterdir() if r.is_dir() and r.name != "smoke"],
                  key=lambda r: (r / "results.csv").stat().st_mtime if (r / "results.csv").exists() else 0) \
        if RUNS.exists() else []
    current = _run_info(runs[-1]) if runs else None
    past = [_run_info(r) for r in runs[:-1]]
    return {
        "time": time.strftime("%H:%M:%S"),
        "stages": _read_json(EVAL / "ai_stages.json", []),
        "training": current,
        "past_runs": [{"name": p["name"], "best": p["best"], "imgsz": p["imgsz"], "done": p["done"]} for p in past],
        "dataset": _dataset(current["data"]) if current else {},
        "results": _read_json(EVAL / "ai_results.json", []),
        "live": _live_model(),
    }
