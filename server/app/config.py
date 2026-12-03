"""Sozlamalar: muhit o'zgaruvchilari orqali boshqariladi."""
import json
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
# 2-bosqich: CLIP turni qayta aniqlaydi (app/clip_refine.py). Qiymatlar tools/eval_detect.py bilan tanlangan
# (32 ta ochiq rasm, 02.12.2026): CLIPsiz 5 turdan 3 tasi, CLIP bilan 5 tasi topildi.
CLIP_REFINE = os.getenv("CLIP_REFINE", "1" if DETECTOR == "yolo-world" else "0") == "1"
CLIP_PAD = float(os.getenv("CLIP_PAD", "0.3"))                  # ramka atrofidan olinadigan kontekst ulushi
CLIP_MIN_AD_PROB = float(os.getenv("CLIP_MIN_AD_PROB", "0.9"))  # "bu reklama" ehtimoli shundan past bo'lsa tashlanadi
CLIP_NMS_IOU = float(os.getenv("CLIP_NMS_IOU", "0.5"))
# YOLO ramka chegarasi: CLIP bo'lsa past (ko'p nomzod), CLIP o'zi saralaydi
CONF_THRESHOLD = float(os.getenv("CONF_THRESHOLD", "0.05" if CLIP_REFINE else "0.25"))
AD_MIN_CONF = float(os.getenv("AD_MIN_CONF", "0.3" if CLIP_REFINE else "0"))  # yakuniy ishonch = sqrt(yolo * clip)
# Har turkum uchun alohida chegara (tools/eval_detect.py tune_per_category). Ro'yxatda yo'q turkumga AD_MIN_CONF.
# Misol: AD_MIN_CONF_BY_CAT='{"a_frame": 0.5}'
_cat_default = ('{"own_signboard": 0.325, "a_frame": 0.575, "sign_on_pole": 0.3, "billboard": 0.425, "vehicle_ad": 0.425}'
                if CLIP_REFINE else "{}")
AD_MIN_CONF_BY_CAT = json.loads(os.getenv("AD_MIN_CONF_BY_CAT", _cat_default))

# Toshkent rasmlarida o'qitilgan qo'shimcha model (detector._merge). Bo'sh — o'chiq.
# Yoqish: EXTRA_MODEL=weights/reklama-v1.pt
EXTRA_MODEL = os.getenv("EXTRA_MODEL", "")
EXTRA_CONF = float(os.getenv("EXTRA_CONF", "0.4"))

# Bir necha kadr bo'yicha ovoz berish (app/voting.py): reklama shuncha kadrda ko'rinsagina qoidabuzarlik yoziladi.
# Qo'lda yuklangan bitta rasm uchun so'rovda min_hits=1 yuboriladi (dashboard shunday qiladi).
VOTE_MIN_HITS = int(os.getenv("VOTE_MIN_HITS", "2" if DETECTOR == "yolo-world" else "1"))
VOTE_WINDOW = int(os.getenv("VOTE_WINDOW", "5"))          # oxirgi nechta kadrga qaraladi
VOTE_SECONDS = float(os.getenv("VOTE_SECONDS", "120"))    # shundan eski kadrlar unutiladi
VOTE_IOU = float(os.getenv("VOTE_IOU", "0.3"))
VOTE_RADIUS_M = float(os.getenv("VOTE_RADIUS_M", "50"))  # harakatdagi kamera: 2 s da ~25 m yuradi

# Ruxsatnoma qidirish radiusi va boshqa hududiy qoidalar: rules.py (REGION)
# Bir joydagi takroriy qoidabuzarlikni birlashtirish
DEDUP_RADIUS_M = float(os.getenv("DEDUP_RADIUS_M", "25"))
DEDUP_HOURS = float(os.getenv("DEDUP_HOURS", "24"))

# Qurilmalar uchun API kalit (oddiy MVP himoya)
DEVICE_API_KEY = os.getenv("DEVICE_API_KEY", "hakaton-secret")

DATA_DIR.mkdir(parents=True, exist_ok=True)
MEDIA_DIR.mkdir(parents=True, exist_ok=True)
