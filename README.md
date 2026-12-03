# Noqonuniy reklama aniqlovchi AI — hakaton MVP

Ko'chadagi kameralar (ESP32-CAM yoki IP kamera + Raspberry Pi) kadrlarni serverga yuboradi.
Server AI yordamida reklama obyektlarini (billboard, stend, banner, peshtaxta) topadi, ularni
**ruxsatnomalar reyestri** bilan solishtiradi va noqonuniylarini xaritadagi dashboardda ko'rsatadi.

## Arxitektura

```
 ┌──────────────┐  HTTP POST (JPEG + GPS)        ┌──────────────────────────────────────┐
 │ ESP32-CAM    │ ─ /api/v1/frames/raw ────────▶ │ FastAPI server                       │
 │ (+ NEO-6M)   │                                │  1. Kadrni qabul qilish (API kalit)   │
 └──────────────┘                                │  2. AI detektor (YOLO-World / YOLO)   │
 ┌──────────────┐  HTTP POST multipart           │  3. Har bir reklamada QR o'qish       │
 │ Raspberry Pi │ ─ /api/v1/frames ────────────▶ │  4. Qonuniylik qoidalari (legality)   │
 │ + IP kamera  │  (faqat sahna o'zgarganda,     │  5. Takrorlarni birlashtirish (dedup) │
 │ (RTSP) / USB │   offline navbat bilan)        │  6. SQLite + rasmlar (data/media)     │
 └──────────────┘                                └──────────────┬───────────────────────┘
                                                                │ REST
                                                 ┌──────────────▼───────────────────────┐
                                                 │ Dashboard (Leaflet xarita):          │
                                                 │ qoidabuzarliklar, ruxsatnomalar,     │
                                                 │ taqiqlangan hududlar, statistika      │
                                                 └──────────────────────────────────────┘
```

## "Noqonuniy" qanday aniqlanadi

AI faqat *nima turganini* topadi (bilbord, shtender, peshlavha, reklamali mashina) va yozuvni o'qiydi.
Qaror `server/app/legality.py` va `server/app/rules.py` dagi qoidalar bilan qabul qilinadi.
Bitta reklama bir nechta qoidani buzishi mumkin, har biri alohida modda bilan ko'rsatiladi.
Huquqiy asos: `research/tashqi-reklama-qonunchilik.md`.

| Turkum | Qanday tekshiriladi | Natija |
|---|---|---|
| **O'z binosidagi peshlavha** (kirish ustida, nomi/faoliyat turi) | 13.10.2026 VMQ qarori: reklama emas, pasport kerak emas | `exempt`. Aksiya/narx yozilgan bo'lsa — `signboard_has_ad` (tekshirish kerak) |
| **Fasaddan tashqaridagi ustun, stend, bilbord, banner** | O'lchamidan qat'i nazar reklama: taqiqlangan tur → reklamasiz hudud (+50 m) → QR → 40 m reyestr | `banned_type`, `forbidden_zone`, `qr_unknown`, `qr_mismatch`, `expired`, `no_permit` |
| **Shtender, daraxt/ustundagi, yo'l ustidagi banner** | Toshkent profilida taqiqlangan turlar | `banned_type` |
| **Transportdagi reklama** | Davlat raqami OCR → transport reklamasi reyestri. Takrorlar joy emas, raqam bo'yicha birlashtiriladi | `vehicle_no_passport`, `vehicle_expired`, `plate_unread` |
| **Til (hamma turkum)** | OCR → har bir so'z tili (o'zbek lotin/kirill, rus, ingliz), tovar belgilari hisobga olinmaydi | `foreign_only` (faqat chet tilida), `translation_over` (chet tili > 40%) |

Holatlar: `illegal` (qoidabuzarlik ehtimoli), `warning` (inspektor ko'rishi kerak), `legal`, `exempt`.
Har bir ish uchun **dalil varaqasi** bor (`/violations/{id}/report`): rasm, koordinata, vaqt, buzilgan modda.
Tizim jarima solmaydi: oxirgi qarorni inspektor qabul qiladi.

### OCR (yozuvni o'qish)

```bash
sudo apt install tesseract-ocr tesseract-ocr-uzb tesseract-ocr-uzb-cyrl tesseract-ocr-rus
pip install pytesseract          # yoki: pip install easyocr  (GPU bo'lsa)
```

OCR o'rnatilmagan bo'lsa tizim ishlayveradi, faqat til va davlat raqami tekshiruvi o'chadi.

### Taqdimot demosi (kamera va AI siz)

```bash
cd server && python seed.py && python demo.py && uvicorn app.main:app --port 8000
```

Jonli server ishlayotgan bo'lsa, unga tegmasdan alohida zaxira demo: `cd server && bash demo-zaxira.sh` (8002-port, `data-demo` papka).
To'liq sahna ssenariysi va zaxira reja: [DEMO.md](DEMO.md).

`demo.py` 6 ta real holatni butun zanjirdan o'tkazadi: o'zbekcha peshlavha (reklama emas), faqat rus tilidagi
peshlavha, pasportsiz ustun, yo'lakdagi shtender, pasportsiz reklamali mashina, ruxsatnomali bilbord.

## Tez ishga tushirish (server)

```bash
cd server
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python seed.py                        # Toshkent bo'yicha demo ruxsatnomalar
uvicorn app.main:app --host 0.0.0.0 --port 8000
# Dashboard:  http://localhost:8000      API hujjatlari: http://localhost:8000/docs
```

GPU/torch o'rnatmasdan sinash uchun: `DETECTOR=mock uvicorn app.main:app ...`
(OpenCV bilan katta to'rtburchak shakllarni topadi).

Testlar: `pip install -r requirements-dev.txt && pytest -q`

### Sozlamalar (muhit o'zgaruvchilari)

| O'zgaruvchi | Standart | Izoh |
|---|---|---|
| `DETECTOR` | `yolo-world` | `yolo-world`, `yolo` (o'z modelingiz), `mock` |
| `YOLO_MODEL` | `yolov8s-worldv2.pt` | o'qitilgan model uchun `.../best.pt` |
| `YOLO_CLASSES` | billboard, advertising banner, ... | YOLO-World qidiradigan matnli sinflar |
| `CONF_THRESHOLD` | `0.25` | ishonch chegarasi |
| `REGION` | `toshkent` | qoidalar profili (`rules.py`): taqiqlangan turlar, radius, bufer |
| `OCR_ENGINE` | `auto` | `tesseract`, `easyocr`, `none` |
| `DEDUP_RADIUS_M` / `DEDUP_HOURS` | `25` / `24` | bir joydagi takrorlarni birlashtirish |
| `DEVICE_API_KEY` | `hakaton-secret` | qurilmalar kaliti — **almashtiring** |

## Hardware

Korpus (foamiksdan): `simulyatsiya/qurilma-3d-v3-foamiks.html` (3D model, yig'ish tartibi) va 1:1 bichish shabloni `simulyatsiya/foamiks-shablon-1x1.svg`. Loyiha rejasi: [PLAN.md](PLAN.md).

**ESP32-CAM** — `hardware/esp32cam/esp32cam.ino`. WiFi, server IP va `CAMERA_ID` ni yozing,
Arduino IDE da "AI Thinker ESP32-CAM" bilan yuklang. GPS bo'lmasa kamerani joylashuvi bilan ro'yxatdan o'tkazing:

```bash
curl -X POST http://SERVER:8000/api/cameras -H 'Content-Type: application/json' \
     -d '{"id":"esp32-cam-01","name":"Amir Temur 1","lat":41.3111,"lon":69.2797}'
```

**Raspberry Pi + GPS + USB web kamera** — to'liq yo'riqnoma (kerakli narsalar, ulash sxemasi,
o'rnatish, tekshirish, avtomatik ishga tushirish): [hardware/raspberry/README.md](hardware/raspberry/README.md)

```bash
cd hardware/raspberry && bash setup.sh            # bir marta
.venv/bin/python client.py --check --gps auto     # kamera va GPS tekshiruvi
.venv/bin/python client.py --server http://SERVER:8000 --camera-id pi-01 --gps auto --require-gps
```

## AI modelni yaxshilash (hakaton davomida)

1. **Boshlash:** YOLO-World — dataset kerak emas, darhol ishlaydi.
2. **Aniqlikni oshirish:** 200–500 ta mahalliy rasm yig'ing (Toshkent ko'chalari, peshtaxtalar),
   Roboflow / CVAT da `billboard`, `stand`, `banner`, `a_frame` sinflari bilan belgilang, keyin:
   ```bash
   yolo detect train model=yolov8n.pt data=data.yaml epochs=80 imgsz=640
   DETECTOR=yolo YOLO_MODEL=runs/detect/train/weights/best.pt uvicorn app.main:app
   ```
   Tayyor ochiq datasetlar: Roboflow Universe'da "billboard" qidiring.

## API qisqacha

| Metod | Yo'l | Vazifa |
|---|---|---|
| POST | `/api/v1/frames` | multipart: `image`, `camera_id`, `lat`, `lon` (+ `X-API-Key`) |
| POST | `/api/v1/frames/raw?camera_id=&lat=&lon=` | xom JPEG body (ESP32) |
| GET | `/api/violations` | qoidabuzarliklar ro'yxati |
| PATCH | `/api/violations/{id}` | `{"state": "confirmed" \| "dismissed" \| "removed"}` |
| GET/POST/DELETE | `/api/permits` | ruxsatnomalar reyestri |
| GET/POST | `/api/zones` | taqiqlangan hududlar |
| GET/POST | `/api/vehicle-permits` | transport reklamasi pasportlari |
| GET | `/violations/{id}/report` | dalil varaqasi (chop etish / PDF) |
| POST | `/api/cameras` | kamera ro'yxatdan o'tkazish |
| GET | `/api/stats` | statistika |

## Keyingi qadamlar (MVP dan keyin)

- Telegram bot orqali inspektorga xabar yuborish
- PostgreSQL + PostGIS, ko'pburchak (polygon) hududlar
- Reklama matnini OCR qilish (telefon raqami → egasini aniqlash)
- Kamera yo'nalishi + masofa bo'yicha reklamaning aniq koordinatasini hisoblash
