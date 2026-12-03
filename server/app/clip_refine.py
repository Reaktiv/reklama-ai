"""2-bosqich: YOLO-World topgan har bir reklama ramkasini CLIP bilan qayta tasniflash.

YOLO-World ramkani yaxshi topadi, lekin turlarni (peshlavha / bilbord / shtender...) chalkashtiradi.
CLIP ramkani atrofi bilan (ustun, oyoq, eshik, g'ildirak) ko'rib, turni tanlaydi va reklama
bo'lmagan narsalarni (deraza, eshik, mashina o'zi) olib tashlaydi.

Yoqish: CLIP_REFINE=1 (standart). Og'irligi: weights/clip/ViT-B-32.pt (~350 MB, GPU da ~0.4 GB).
"""
from typing import List

import cv2
import numpy as np

from . import config
from .rules import CONTEXT_LABELS, LABEL_CATEGORY

# turkum -> CLIP matnlari. "none" — reklama emas.
PROMPTS = {
    "own_signboard": ["a photo of a shop name sign above a store entrance",
                      "a photo of a storefront signboard on a building facade"],
    "a_frame": ["a photo of a sandwich board sign standing on the sidewalk",
                "a photo of an A-frame advertising stand on the pavement"],
    "sign_on_pole": ["a photo of an advertising banner hanging on a street lamp post",
                     "a photo of a poster attached to a utility pole"],
    "billboard": ["a photo of a large roadside billboard on a tall post",
                  "a photo of a big outdoor advertising billboard"],
    "vehicle_ad": ["a photo of a car with advertising printed on its side",
                   "a photo of a bus covered with an advertisement"],
    "banner": ["a photo of a fabric advertising banner on a building wall"],
    "banner_over_road": ["a photo of a banner stretched across the street"],
    "rooftop": ["a photo of a large advertising sign on top of a building roof"],
    "sign_on_tree": ["a photo of an advertisement sign nailed to a tree"],
    "none": ["a photo of a window", "a photo of a door", "a photo of a plain building wall",
             "a photo of a tree", "a photo of the sky", "a photo of a person",
             "a photo of a plain car", "a photo of a road", "a photo of a traffic sign"],
}

# turkum -> LABEL_CATEGORY dagi kanonik yorliq (bazaga yoziladigan nom)
def _canon_label(cat: str) -> str:
    for label, c in LABEL_CATEGORY.items():
        if c == cat:
            return label
    return cat


class ClipRefiner:
    def __init__(self, model_name="ViT-B/32", download_root=None):
        import clip
        import torch

        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model, self.preprocess = clip.load(model_name, device=self.device,
                                                download_root=download_root or str(config.BASE_DIR / "weights" / "clip"))
        self.cats, texts = [], []
        for cat, ps in PROMPTS.items():
            for p in ps:
                self.cats.append(cat)
                texts.append(p)
        with torch.no_grad():
            t = self.model.encode_text(clip.tokenize(texts).to(self.device)).float()
        self.text = t / t.norm(dim=-1, keepdim=True)
        self.cat_names = list(PROMPTS)
        self.cat_idx = np.array([self.cat_names.index(c) for c in self.cats])

    def classify(self, crops: List[np.ndarray]) -> np.ndarray:
        """Har bir crop uchun turkumlar ehtimoli (len(crops) x len(cat_names))."""
        from PIL import Image

        torch = self.torch
        batch = torch.stack([self.preprocess(Image.fromarray(cv2.cvtColor(c, cv2.COLOR_BGR2RGB))) for c in crops])
        with torch.no_grad():
            f = self.model.encode_image(batch.to(self.device)).float()
        f = f / f.norm(dim=-1, keepdim=True)
        logits = (100.0 * f @ self.text.T).cpu().numpy()          # crops x prompts
        # har turkum uchun eng yaxshi promptni olamiz, so'ng softmax
        per_cat = np.full((len(crops), len(self.cat_names)), -1e9)
        for j, ci in enumerate(self.cat_idx):
            per_cat[:, ci] = np.maximum(per_cat[:, ci], logits[:, j])
        e = np.exp(per_cat - per_cat.max(1, keepdims=True))
        return e / e.sum(1, keepdims=True)

    def refine(self, img: np.ndarray, dets: list) -> list:
        """Reklama ramkalariga yangi yorliq beradi, reklama emaslarini va takrorlarni olib tashlaydi."""
        ads = [d for d in dets if not CONTEXT_LABELS.get(d.label.lower())]
        ctx = [d for d in dets if CONTEXT_LABELS.get(d.label.lower())]
        if not ads:
            return dets
        h, w = img.shape[:2]
        crops = []
        for d in ads:
            x1, y1, x2, y2 = d.box
            px, py = (x2 - x1) * config.CLIP_PAD, (y2 - y1) * config.CLIP_PAD
            crops.append(img[int(max(0, y1 - py)):int(min(h, y2 + py)), int(max(0, x1 - px)):int(min(w, x2 + px))])
        probs = self.classify(crops)
        none_i = self.cat_names.index("none")
        kept = []
        for d, p in zip(ads, probs):
            ad_p = 1.0 - p[none_i]
            q = p.copy(); q[none_i] = 0
            best = int(q.argmax())
            cat = self.cat_names[best]
            d.context["yolo_label"], d.context["yolo_conf"] = d.label, round(d.confidence, 3)
            d.context["clip_ad_prob"], d.context["clip_cat_prob"] = round(float(ad_p), 3), round(float(q[best] / max(ad_p, 1e-6)), 3)
            if ad_p < config.CLIP_MIN_AD_PROB:
                continue
            d.label = _canon_label(cat)
            # yakuniy ishonch: YOLO ramka ishonchi va CLIP "bu reklama" ehtimoli
            d.confidence = float(np.sqrt(d.confidence * ad_p))
            kept.append(d)
        return ctx + _nms(kept, config.CLIP_NMS_IOU)


def _iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0.0


def _nms(dets, thr):
    """Turdan qat'i nazar bitta obyektga bitta ramka."""
    out = []
    for d in sorted(dets, key=lambda d: -d.confidence):
        if all(_iou(d.box, o.box) < thr for o in out):
            out.append(d)
    return out


_refiner = None


def get_refiner():
    global _refiner
    if _refiner is None:
        _refiner = ClipRefiner()
    return _refiner
