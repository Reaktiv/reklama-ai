"""Sozlamalar: muhit o'zgaruvchilari orqali boshqariladi."""
import os
from pathlib import Path

from .rules import CONTEXT_LABELS, LABEL_CATEGORY

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
MEDIA_DIR = DATA_DIR / "media"
DB_PATH = Path(os.getenv("DB_PATH", DATA_DIR / "reklama.db"))

# Detektor turi: "yolo-world" (o'qitilmagan, matn bo'yicha), "yolo" (o'zingiz o'qitgan model), "mock" (test)
DETECTOR = os.getenv("DETECTOR", "yolo-world")
YOLO_MODEL = os.getenv("YOLO_MODEL", "yolov8s-worldv2.pt")  # custom uchun: runs/detect/train/weights/best.pt
# Standart sinflar: rules.LABEL_CATEGORY (reklama turlari) + rules.CONTEXT_LABELS (mashina, kirish)
_default_classes = ",".join(list(LABEL_CATEGORY) + list(CONTEXT_LABELS))
YOLO_CLASSES = [c.strip() for c in os.getenv("YOLO_CLASSES", _default_classes).split(",") if c.strip()]
CONF_THRESHOLD = float(os.getenv("CONF_THRESHOLD", "0.25"))

# Ruxsatnoma qidirish radiusi va boshqa hududiy qoidalar: rules.py (REGION)
# Bir joydagi takroriy qoidabuzarlikni birlashtirish
DEDUP_RADIUS_M = float(os.getenv("DEDUP_RADIUS_M", "25"))
DEDUP_HOURS = float(os.getenv("DEDUP_HOURS", "24"))

# Qurilmalar uchun API kalit (oddiy MVP himoya)
DEVICE_API_KEY = os.getenv("DEVICE_API_KEY", "hakaton-secret")

DATA_DIR.mkdir(parents=True, exist_ok=True)
MEDIA_DIR.mkdir(parents=True, exist_ok=True)
