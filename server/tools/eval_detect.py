"""AI aniqligini o'lchash: rasm papkalarini detektordan o'tkazadi, jonli bazaga yozmaydi.

Papka tuzilishi (papka nomi = to'g'ri javob):
    rasmlar/1-peshlavha/*.jpg   -> own_signboard
    rasmlar/2-shtender/*.jpg    -> a_frame
    rasmlar/3-ustundagi/*.jpg   -> sign_on_pole
    rasmlar/4-bilbord/*.jpg     -> billboard
    rasmlar/5-mashinadagi/*.jpg -> vehicle_ad
    rasmlar/6-aralash/*.jpg     -> (faqat ko'rish uchun, hisobga kirmaydi)

Ishlatish (server papkasida):
    .venv/bin/python -m tools.eval_detect rasmlar/ --sets current,v2 --save-vis out/
Natija: har bir tur uchun recall (topildi/jami) turli conf chegaralarida va eng yaxshi chegara.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import cv2

from app import detector, rules

FOLDER_CATEGORY = {
    "peshlavha": "own_signboard",
    "shtender": "a_frame",
    "ustundagi": "sign_on_pole",
    "bilbord": "billboard",
    "mashinadagi": "vehicle_ad",
}

# Taqqoslanadigan prompt to'plamlari: label -> category (kontekst yorliqlari alohida qo'shiladi)
PROMPT_SETS = {
    "current": dict(rules.LABEL_CATEGORY),
    "trained": None,
}
try:  # tajriba to'plamlari alohida faylda, tez o'zgartirish uchun
    from tools.prompt_sets import EXTRA_SETS
    PROMPT_SETS.update(EXTRA_SETS)
except ImportError:
    pass

THRESHOLDS = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5]
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def expected_for(folder: str):
    for key, cat in FOLDER_CATEGORY.items():
        if key in folder.lower():
            return cat
    return None


def run_set(name, label_cat, images, model_path, save_vis=None, refiner=None):
    if label_cat is None:   # o'zimiz o'qitgan model (--sets trained --model best.pt): sinf nomlari = turkumlar
        label_cat, det = {}, detector.YoloDetector(model_path)
    else:
        det = detector.YoloDetector(model_path, list(label_cat) + list(rules.CONTEXT_LABELS))
    old = dict(rules.LABEL_CATEGORY)
    rules.LABEL_CATEGORY.clear()
    rules.LABEL_CATEGORY.update(label_cat)
    detector.LABEL_CATEGORY = rules.LABEL_CATEGORY
    from app import config
    config.CONF_THRESHOLD = min(THRESHOLDS)
    rows = []
    try:
        for path, exp in images:
            img = cv2.imread(str(path))
            if img is None:
                continue
            raw = det.detect(img)
            if refiner:
                raw = refiner.refine(img, raw)
            ads = detector.categorize(raw)
            rows.append({
                "image": str(path), "expected": exp,
                "ads": [{"label": d.label, "category": d.category, "conf": round(d.confidence, 3),
                         "ad_p": d.context.get("clip_ad_prob", 1.0), "yolo": d.context.get("yolo_label"),
                         "box": [round(v) for v in d.box]} for d in ads],
                "context": [{"label": d.label, "conf": round(d.confidence, 3)}
                            for d in raw if rules.CONTEXT_LABELS.get(d.label.lower())],
            })
            if save_vis:
                vis = img.copy()
                for d in ads:
                    x1, y1, x2, y2 = [int(v) for v in d.box]
                    cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 0, 255), 2)
                    cv2.putText(vis, f"{d.category} {d.confidence:.2f}", (x1, max(15, y1 - 5)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                out = Path(save_vis) / name / Path(path).parent.name
                out.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(out / Path(path).name), vis)
    finally:
        rules.LABEL_CATEGORY.clear()
        rules.LABEL_CATEGORY.update(old)
    return rows


def score(rows, ad_p=0.0):
    """Har chegara uchun: tur bo'yicha recall, rasm boshiga noto'g'ri turlar soni."""
    table = {}
    for t in THRESHOLDS:
        hit, tot, fp = Counter(), Counter(), 0
        for r in rows:
            if not r["expected"]:
                continue
            cats = {a["category"] for a in r["ads"] if a["conf"] >= t and a["ad_p"] >= ad_p}
            tot[r["expected"]] += 1
            if r["expected"] in cats:
                hit[r["expected"]] += 1
            fp += len(cats - {r["expected"]})
        n = sum(tot.values()) or 1
        table[t] = {"recall": {c: (hit[c], tot[c]) for c in tot},
                    "types_ok": sum(1 for c in tot if hit[c] / tot[c] >= 0.5),
                    "fp_per_img": round(fp / n, 2),
                    "mean_recall": round(sum(hit[c] / tot[c] for c in tot) / max(1, len(tot)), 3)}
    return table


def tune_per_category(rows, ad_p=0.0, lo=0.25, hi=0.6, fp_weight=0.5):
    """Har turkum uchun chegara: o'z rasmlarida topish ulushi - fp_weight * boshqa rasmlarda soxta chiqish ulushi."""
    cands = [round(lo + 0.025 * i, 3) for i in range(int((hi - lo) / 0.025) + 1)]
    out = {}
    for cat in FOLDER_CATEGORY.values():
        own = [r for r in rows if r["expected"] == cat]
        other = [r for r in rows if r["expected"] and r["expected"] != cat]
        if not own:
            continue
        def best_conf(r):
            return max([a["conf"] for a in r["ads"] if a["category"] == cat and a["ad_p"] >= ad_p] or [0])
        mo, mt = [best_conf(r) for r in own], [best_conf(r) for r in other]
        scored = [(sum(c >= t for c in mo) / len(mo) - fp_weight * sum(c >= t for c in mt) / max(1, len(mt)), t) for t in cands]
        top = max(s for s, _ in scored)
        out[cat] = max(t for s, t in scored if s == top)   # teng bo'lsa — qattiqroq chegara
    return out


def score_per_cat(rows, thr, ad_p=0.0):
    hit, tot, fp = Counter(), Counter(), 0
    for r in rows:
        if not r["expected"]:
            continue
        cats = {a["category"] for a in r["ads"] if a["ad_p"] >= ad_p and a["conf"] >= thr.get(a["category"], 0.3)}
        tot[r["expected"]] += 1
        hit[r["expected"]] += r["expected"] in cats
        fp += len(cats - {r["expected"]})
    return {c: (hit[c], tot[c]) for c in tot}, round(fp / max(1, sum(tot.values())), 2)


def confusion(rows, t):
    conf = defaultdict(Counter)
    for r in rows:
        if r["expected"]:
            cats = {a["category"] for a in r["ads"] if a["conf"] >= t} or {"(hech narsa)"}
            for c in cats:
                conf[r["expected"]][c] += 1
    return conf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--sets", default="current")
    ap.add_argument("--model", default="yolov8s-worldv2.pt")
    ap.add_argument("--save-vis")
    ap.add_argument("--clip", action="store_true", help="CLIP bilan qayta tasniflash")
    ap.add_argument("--json", default="eval_result.json")
    a = ap.parse_args()

    images = [(p, expected_for(p.parent.name)) for p in sorted(Path(a.root).rglob("*"))
              if p.suffix.lower() in IMG_EXT]
    print(f"{len(images)} ta rasm, kutilgan turlar: {Counter(e for _, e in images)}", file=sys.stderr)
    refiner = None
    if a.clip:
        from app import clip_refine, config
        config.CLIP_MIN_AD_PROB = 0.0   # chegarani skorlashda tanlaymiz
        refiner = clip_refine.get_refiner()
    result = {}
    for name in a.sets.split(","):
        rows = run_set(name, PROMPT_SETS[name], images, a.model, a.save_vis, refiner)
        for ad_p in ([0.0, 0.3, 0.5, 0.6, 0.7, 0.8] if a.clip else []):
            tb = score(rows, ad_p)
            bt = max(tb, key=lambda t: (tb[t]["types_ok"], tb[t]["mean_recall"], -tb[t]["fp_per_img"]))
            print(f"[{name}] ad_p>={ad_p}: best conf={bt} turlar_ok={tb[bt]['types_ok']} "
                  f"recall={tb[bt]['mean_recall']} xato/rasm={tb[bt]['fp_per_img']} {tb[bt]['recall']}")
        if a.clip:
            thr = tune_per_category(rows, 0.9)
            rec, fp = score_per_cat(rows, thr, 0.9)
            print(f"[{name}] turkum chegaralari (ad_p>=0.9): {thr}")
            print(f"   -> recall {rec}, xato/rasm {fp}")
        table = score(rows)
        best_t = max(table, key=lambda t: (table[t]["types_ok"], table[t]["mean_recall"], -table[t]["fp_per_img"]))
        result[name] = {"rows": rows, "table": {str(k): v for k, v in table.items()}, "best_t": best_t}
        print(f"\n=== {name} ===")
        print("conf   turlar_ok  o'rtacha_recall  xato/rasm   " + "  ".join(FOLDER_CATEGORY.values()))
        for t, s in table.items():
            per = "  ".join(f"{s['recall'].get(c, (0, 0))[0]}/{s['recall'].get(c, (0, 0))[1]}"
                            for c in FOLDER_CATEGORY.values())
            mark = " <- eng yaxshi" if t == best_t else ""
            print(f"{t:<6} {s['types_ok']:<10} {s['mean_recall']:<16} {s['fp_per_img']:<10} {per}{mark}")
        print(f"Chalkashlik (conf={best_t}):")
        for exp, c in confusion(rows, best_t).items():
            print(f"  {exp:<14} -> {dict(c.most_common())}")
    Path(a.json).write_text(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
