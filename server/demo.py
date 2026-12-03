"""Taqdimot uchun demo: real keyslarga o'xshash 6 ta holatni butun zanjir orqali o'tkazadi
(detektor -> turkum -> OCR/til -> reyestr -> qoidabuzarlik -> dashboard).

Kamera va AI modelsiz ishlaydi: rasm sun'iy chiziladi, detektor va OCR natijasi oldindan beriladi.
Ishlatish:  python seed.py && python demo.py     (keyin http://localhost:8000 ni oching)
"""
import os

os.environ.setdefault("DETECTOR", "mock")

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import detector, ocr  # noqa: E402
from app.detector import Detection  # noqa: E402
from app.main import app  # noqa: E402
from app.ocr import TextItem  # noqa: E402

KEY = {"X-API-Key": os.getenv("DEVICE_API_KEY", "hakaton-secret")}

# (nomi, lat, lon, [(label, box, rang, yozuv)], OCR matnlari)
SCENES = [
    ("O'z binosidagi peshlavha (o'zbekcha)", 41.3155, 69.2490,
     [("shop name sign above entrance", (150, 90, 650, 190), (40, 110, 30), "Oziq-ovqat do'koni"),
      ("shop entrance", (250, 190, 550, 560), (70, 70, 70), "")], {}),
    ("Faqat rus tilidagi peshlavha", 41.3260, 69.2280,
     [("shop name sign above entrance", (150, 90, 650, 190), (150, 30, 30), "Магазин Продукты")], {}),
    ("Fasaddan tashqaridagi ustun (pasportsiz)", 41.2990, 69.2400,
     [("freestanding pole sign", (330, 120, 470, 330), (30, 60, 160), "Dorixona")], {}),
    ("Yo'lakdagi shtender", 41.3060, 69.2820,
     [("a-frame sidewalk sign", (320, 260, 480, 520), (20, 20, 20), "Coffee Sale")], {}),
    ("Pasportsiz reklamali mashina", 41.3330, 69.2650,
     [("car", (80, 180, 720, 520), (200, 200, 200), "01 A 777 AA"),
      ("advertising banner", (200, 230, 600, 380), (230, 120, 0), "Mebel arzon narxda")], {}),
    ("Ruxsatnomali bilbord", 41.3111, 69.2797,
     [("billboard", (100, 60, 700, 360), (90, 30, 120), "Yangi uylar")], {}),
]


class SceneDetector(detector.BaseDetector):
    def __init__(self, dets):
        self.dets = dets

    def detect(self, img):
        return [Detection(label, 0.9, box) for label, box, _, _ in self.dets]


class SceneOCR(ocr.BaseOCR):
    """Kesilgan kadr eni bo'yicha shu obyektning yozuvini qaytaradi."""

    def __init__(self, dets):
        self.by_w = {}
        for label, (x1, y1, x2, y2), _, text in dets:
            if text:
                self.by_w.setdefault(x2 - x1, []).append(TextItem(text, (x2 - x1) * (y2 - y1) * 0.3))
                self.by_w.setdefault(x2 - x1 + 20, []).append(TextItem(text, 1))  # mashina (pad=10)

    def read(self, img):
        return self.by_w.get(img.shape[1], [])


def _font(size):
    try:
        from PIL import ImageFont
        for f in ("DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"):
            try:
                return ImageFont.truetype(f, size)
            except OSError:
                continue
    except ImportError:
        pass
    return None


def draw(dets):
    img = np.full((600, 800, 3), (170, 160, 150), np.uint8)
    cv2.rectangle(img, (0, 520), (800, 600), (90, 90, 90), -1)
    for _, (x1, y1, x2, y2), color, _ in dets:
        cv2.rectangle(img, (x1, y1), (x2, y2), color, -1)
    font = _font(30)
    for label, (x1, y1, x2, y2), _, text in dets:
        if not text or label == "car":
            continue
        if font:  # kirill harflari uchun PIL
            from PIL import Image, ImageDraw
            pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            ImageDraw.Draw(pil).text((x1 + 12, (y1 + y2) // 2 - 18), text, font=font, fill=(255, 255, 255))
            img = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
        else:
            cv2.putText(img, text, (x1 + 10, (y1 + y2) // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    return cv2.imencode(".jpg", img)[1].tobytes()


def main():
    client = TestClient(app)
    for name, lat, lon, dets, _ in SCENES:
        detector.set_detector(SceneDetector(dets))
        ocr.set_ocr(SceneOCR(dets))
        r = client.post("/api/v1/frames", data={"camera_id": "demo-mashina", "lat": lat, "lon": lon},
                        files={"image": ("f.jpg", draw(dets), "image/jpeg")}, headers=KEY).json()
        for d in r["detections"]:
            print(f"{name:42s} -> {d['category_uz']}: {d['status_uz']} — {d['reason_uz']}")


if __name__ == "__main__":
    main()
