"""Jonli serverga tegmasdan, CPU da: umumiy CLIP modeli bilan kontent tekshiruvi ishlashini sinash."""
import glob, os, sys
os.environ["CUDA_VISIBLE_DEVICES"] = ""          # GPU ga tegmaymiz (o'qitish ishlayapti)
os.environ.setdefault("DATA_DIR", "/tmp/reklama-smoke")
import cv2, numpy as np
from app import content
print("matn:", [h["code"] for h in content.scan_text("Pivo Sarbast | Сигареты | 1xBet")])
imgs = sys.argv[1:] or sorted(glob.glob("../demo-rasmlar/*.jpg"))[:3]
for p in imgs:
    img = cv2.imread(p)
    print(p, "->", content.scan_image(img))
# sun'iy "pivo" rasmi: sariq shisha shakli
img = np.full((300, 200, 3), 255, np.uint8)
cv2.rectangle(img, (80, 120), (120, 280), (20, 120, 200), -1); cv2.rectangle(img, (92, 60), (108, 120), (20, 120, 200), -1)
cv2.putText(img, "BEER", (60, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 3)
print("sun'iy pivo ->", content.scan_image(img))
print("SMOKE OK")
