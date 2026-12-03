"""AI detektor: kadrdan reklama obyektlarini topadi va turini aniqlaydi.

Detektor rejimlari (DETECTOR):
  * yolo-world — ochiq lug'atli YOLO. rules.LABEL_CATEGORY dagi matnlar bo'yicha datasetsiz qidiradi.
  * yolo       — o'zingiz o'qitgan YOLO modeli (best.pt). Sinf nomlari LABEL_CATEGORY kalitlari bilan bir xil bo'lsin.
  * mock       — OpenCV kontur evristikasi (GPU/torch kerak emas, test uchun).

Har bir topilgan reklama uchun:
  1. turkum (bilbord, shtender, o'z peshlavhasi, transport...) aniqlanadi;
  2. transport ichida bo'lsa — transportdagi reklama, davlat raqami o'qiladi;
  3. QR kod o'qiladi;
  4. OCR bilan yozuv o'qiladi va tili aniqlanadi.
"""
from dataclasses import dataclass, field
from typing import List, Optional

import cv2
import numpy as np

from . import config, content, ocr
from .rules import CATEGORY_UZ, CONTEXT_LABELS, LABEL_CATEGORY


@dataclass
class Detection:
    label: str
    confidence: float
    box: tuple                      # (x1, y1, x2, y2) piksellarda
    category: str = "advertising"
    qr_text: Optional[str] = None
    language: Optional[ocr.LanguageReport] = None
    plate: Optional[str] = None
    context: dict = field(default_factory=dict)


class BaseDetector:
    def detect(self, img: np.ndarray) -> List[Detection]:
        raise NotImplementedError


class YoloDetector(BaseDetector):
    def __init__(self, model_path: str, classes: Optional[list] = None):
        from ultralytics import YOLO, YOLOWorld  # og'ir import, faqat kerak bo'lsa

        if classes:
            self.model = YOLOWorld(model_path)
            self.model.set_classes(classes)
        else:
            self.model = YOLO(model_path)
        self.conf = None   # None — config.CONF_THRESHOLD

    def detect(self, img):
        res = self.model.predict(img, conf=self.conf or config.CONF_THRESHOLD, verbose=False)[0]
        out = []
        for b in res.boxes:
            x1, y1, x2, y2 = [float(v) for v in b.xyxy[0].tolist()]
            out.append(Detection(res.names[int(b.cls)], float(b.conf), (x1, y1, x2, y2)))
        return out


class MockDetector(BaseDetector):
    """Kadrdagi katta to'rtburchak shakllarni 'advertising stand' deb hisoblaydi."""

    def detect(self, img):
        h, w = img.shape[:2]
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
        edges = cv2.dilate(edges, None, iterations=2)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        out = []
        for c in contours:
            x, y, bw, bh = cv2.boundingRect(c)
            area_ratio = (bw * bh) / float(w * h)
            if 0.03 < area_ratio < 0.9:
                approx = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
                if len(approx) == 4:
                    out.append(Detection("advertising stand", round(min(0.99, 0.5 + area_ratio), 2),
                                         (x, y, x + bw, y + bh)))
        return out


_qr = cv2.QRCodeDetector()


def read_qr(img: np.ndarray) -> Optional[str]:
    """Reklamaga yopishtirilgan ruxsatnoma QR kodini o'qiydi."""
    try:
        text, _, _ = _qr.detectAndDecode(img)
        return text or None
    except cv2.error:
        return None


_detector: Optional[BaseDetector] = None


def get_detector() -> BaseDetector:
    global _detector
    if _detector is None:
        mode = config.DETECTOR
        if mode == "yolo-world":
            _detector = YoloDetector(config.YOLO_MODEL, config.YOLO_CLASSES)
        elif mode == "yolo":
            _detector = YoloDetector(config.YOLO_MODEL)
        else:
            _detector = MockDetector()
    return _detector


def set_detector(d: BaseDetector):
    """Testlar va tajriba uchun detektorni almashtirish."""
    global _detector
    _detector = d


# ----------------------------------------------------------------------------- yordamchi
def _center_inside(inner, outer) -> bool:
    cx, cy = (inner[0] + inner[2]) / 2, (inner[1] + inner[3]) / 2
    return outer[0] <= cx <= outer[2] and outer[1] <= cy <= outer[3]


def _above_and_overlapping(sign, entrance) -> bool:
    """Peshlavha kirish/vitrina ustida (yoki ustiga tegib) turibdimi."""
    overlap_x = min(sign[2], entrance[2]) - max(sign[0], entrance[0])
    return overlap_x > 0.3 * (sign[2] - sign[0]) and sign[3] <= entrance[1] + 0.25 * (entrance[3] - entrance[1])


def _crop(img, box, pad=0):
    h, w = img.shape[:2]
    x1, y1, x2, y2 = [int(v) for v in box]
    return img[max(0, y1 - pad):min(h, y2 + pad), max(0, x1 - pad):min(w, x2 + pad)]


def categorize(dets: List[Detection]) -> List[Detection]:
    """Kontekst obyektlarini (mashina, kirish) ajratadi va reklamalarga turkum beradi."""
    context = [d for d in dets if CONTEXT_LABELS.get(d.label.lower())]
    ads = [d for d in dets if not CONTEXT_LABELS.get(d.label.lower())]
    vehicles = [d for d in context if CONTEXT_LABELS[d.label.lower()] == "vehicle"]
    entrances = [d for d in context if CONTEXT_LABELS[d.label.lower()] == "entrance"]

    for d in ads:
        # O'qitilgan modelda sinf nomi to'g'ridan-to'g'ri turkum bo'lishi mumkin (billboard, a_frame, ...)
        d.category = LABEL_CATEGORY.get(d.label.lower()) or (d.label if d.label in CATEGORY_UZ else "advertising")
        veh = next((v for v in vehicles if _center_inside(d.box, v.box)), None)
        if veh is not None:
            d.category = "vehicle_ad"
            d.context["vehicle_box"] = veh.box
        elif d.category in ("advertising", "banner") and any(_above_and_overlapping(d.box, e.box) for e in entrances):
            # Kirish ustidagi umumiy "signboard" — tadbirkorning o'z peshlavhasi
            d.category = "own_signboard"
    return ads


def detect_ads(img: np.ndarray) -> List[Detection]:
    """Detektor (+ ixtiyoriy CLIP qayta tasniflash) -> turkumlangan reklamalar."""
    raw = get_detector().detect(img)
    if config.CLIP_REFINE:
        from .clip_refine import get_refiner
        raw = get_refiner().refine(img, raw)
    ads = categorize(raw)
    ads = [d for d in ads if d.confidence >= config.AD_MIN_CONF_BY_CAT.get(d.category, config.AD_MIN_CONF)]
    if config.EXTRA_MODEL:
        ads = _merge(ads, get_extra_detector().detect(img))
    return ads


# ----------------------------------------------------------------------------- qo'shimcha model
# EXTRA_MODEL — Toshkent rasmlarida o'zimiz o'qitgan YOLO (sinf nomlari = turkumlar).
# Asosiy detektor bilan birga ishlaydi: ko'proq reklama topadi (test, v3 + EXTRA_CONF 0.55: recall 0.57 -> 0.66),
# precision o'zgarmaydi (0.55). Jonli serverda deploy/reklama-live.service.d orqali yoqilgan.
_extra: Optional[BaseDetector] = None


def get_extra_detector() -> BaseDetector:
    global _extra
    if _extra is None:
        _extra = YoloDetector(config.EXTRA_MODEL)
        _extra.conf = config.EXTRA_CONF
    return _extra


def _box_iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0.0


def _merge(ads: List[Detection], extra: List[Detection]) -> List[Detection]:
    """Ustma-ust tushgan ramkalardan (IoU > 0.5) ishonchlirog'i qoladi."""
    for d in extra:
        d.category = d.label if d.label in CATEGORY_UZ else "advertising"
        d.context["source"] = "extra_model"
    out = []
    for d in sorted(ads + extra, key=lambda d: -d.confidence):
        if all(_box_iou(d.box, o.box) < 0.5 for o in out):
            out.append(d)
    return out


def analyze(img: np.ndarray) -> List[Detection]:
    dets = detect_ads(img)
    engine = ocr.get_ocr()
    for d in dets:
        crop = _crop(img, d.box)
        if crop.size:
            d.qr_text = read_qr(crop)
            d.language = ocr.analyze_language(engine.read(crop))
            try:
                d.language.content_hits = content.scan(crop, d.language.text)
            except Exception as e:  # kontent tekshiruvi asosiy zanjirni buzmasin
                print("Kontent tekshiruvi xatosi:", e)
        if d.category == "vehicle_ad":
            vcrop = _crop(img, d.context.get("vehicle_box", d.box), pad=10)
            texts = [t.text for t in engine.read(vcrop)] if vcrop.size else []
            d.plate = ocr.find_plate(texts)
    # QR kod ramkadan tashqarida qolgan bo'lsa — butun kadrdan ham qidiramiz
    if len(dets) == 1 and not dets[0].qr_text:
        dets[0].qr_text = read_qr(img)
    return dets
