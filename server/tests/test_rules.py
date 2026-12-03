"""Real keyslar asosidagi qoidalar testi: peshlavha istisnosi, til, transport, taqiqlangan turlar."""
import os
import tempfile

os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.environ["DETECTOR"] = "mock"
os.environ["REGION"] = "toshkent"

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import detector, ocr  # noqa: E402
from app.detector import Detection  # noqa: E402
from app.main import app  # noqa: E402
from app.ocr import TextItem, analyze_language, find_plate, word_lang  # noqa: E402

client = TestClient(app)
KEY = {"X-API-Key": "hakaton-secret"}
IMG = cv2.imencode(".jpg", np.full((600, 800, 3), 120, np.uint8))[1].tobytes()


class FakeDetector(detector.BaseDetector):
    def __init__(self, dets):
        self.dets = dets

    def detect(self, img):
        return [Detection(l, 0.9, b) for l, b in self.dets]


class FakeOCR(ocr.BaseOCR):
    """Kadrdagi ramka o'lchamiga qarab oldindan berilgan matnni qaytaradi."""

    def __init__(self, by_width):
        self.by_width = by_width

    def read(self, img):
        return [TextItem(t, a) for t, a in self.by_width.get(img.shape[1], [])]


@pytest.fixture(autouse=True)
def restore():
    yield
    detector.set_detector(detector.MockDetector())
    ocr.set_ocr(ocr.BaseOCR())


def run(dets, texts=None, lat=41.36, lon=69.36):
    detector.set_detector(FakeDetector(dets))
    ocr.set_ocr(FakeOCR(texts or {}))
    r = client.post("/api/v1/frames", data={"camera_id": "car-1", "lat": lat, "lon": lon},
                    files={"image": ("f.jpg", IMG, "image/jpeg")}, headers=KEY)
    assert r.status_code == 200, r.text
    return r.json()["detections"]


# ----------------------------------------------------------------------------- til aniqlash
@pytest.mark.parametrize("word,lang", [
    ("Do'kon", "uz"), ("savdo", "uz"), ("дўкон", "uz"), ("Қурилиш", "uz"), ("mahsulotlari", "uz"),
    ("Магазин", "foreign"), ("Продукты", "foreign"), ("скидки", "foreign"), ("Coffee", "foreign"),
    ("shop", "foreign"), ("KFC", "brand"), ("Korzinka", "brand"), ("+998901234567", "neutral"),
])
def test_word_lang(word, lang):
    assert word_lang(word) == lang


def test_language_report():
    rep = analyze_language([TextItem("Магазин Продукты", 100)])
    assert rep.verdict == "foreign_only"
    rep = analyze_language([TextItem("Oziq-ovqat mahsulotlari", 100), TextItem("Продукты", 20)])
    assert rep.verdict == "has_uz" and rep.foreign_share < 0.4
    rep = analyze_language([TextItem("KFC", 100)])
    assert rep.verdict == "no_text"          # faqat tovar belgisi — buzilish emas
    assert analyze_language([TextItem("Aksiya -50%", 10)]).has_ad_content


def test_plate():
    assert find_plate(["01 A 123 BC"]) == "01A123BC"
    assert find_plate(["UZ 10 777 ABA"]) == "10777ABA"
    assert find_plate(["hech narsa"]) is None


# ----------------------------------------------------------------------------- 13.10.2026 qoidasi
def test_own_signboard_is_exempt():
    d = run([("shop name sign above entrance", (100, 100, 400, 160))],
            {300: [("Oziq-ovqat do'koni", 500)]})[0]
    assert d["category"] == "own_signboard" and d["status"] == "exempt" and d["violation_id"] is None


def test_generic_sign_above_entrance_is_own_signboard():
    d = run([("advertising banner", (100, 50, 400, 110)), ("shop entrance", (150, 110, 350, 400))])
    assert len(d) == 1 and d[0]["category"] == "own_signboard" and d[0]["status"] == "exempt"


def test_own_signboard_in_foreign_language():
    d = run([("shop name sign above entrance", (100, 100, 400, 160))], {300: [("Магазин Продукты", 500)]})[0]
    assert d["status"] == "illegal" and d["reason"] == "foreign_only"
    assert "6-modda" in d["articles"]


def test_own_signboard_with_promo_needs_check():
    d = run([("shop name sign above entrance", (100, 100, 400, 160))],
            {300: [("Kiyim do'koni", 500), ("Aksiya 50%", 100)]})[0]
    assert d["status"] == "warning" and d["reason"] == "signboard_has_ad"


def test_pole_sign_off_facade_is_advertising_regardless_of_size():
    # Kichkina ustun ham reklama: pasport talab qilinadi
    d = run([("freestanding pole sign", (10, 10, 40, 60))], {30: [("Dorixona", 50)]})[0]
    assert d["category"] == "pole_sign" and d["status"] == "illegal" and d["reason"] == "no_permit"


def test_a_frame_banned_in_tashkent():
    d = run([("a-frame sidewalk sign", (10, 10, 90, 160))], {80: [("Kafe", 50)]})[0]
    codes = [f["code"] for f in d["findings"]]
    assert d["status"] == "illegal" and "banned_type" in codes


def test_billboard_translation_over_40():
    d = run([("billboard", (0, 0, 500, 300))], {500: [("Yangi kolleksiya", 100), ("New collection sale", 300)]},
            lat=41.30, lon=69.20)[0]
    codes = [f["code"] for f in d["findings"]]
    assert "translation_over" in codes


# ----------------------------------------------------------------------------- transport
def test_vehicle_ad_without_passport_and_dedup_by_plate():
    dets = [("car", (100, 100, 600, 450)), ("advertising banner", (200, 150, 450, 300))]
    texts = {520: [("01 A 777 AA", 40)]}  # mashina kadri (pad=10 bilan 520 piksel)
    a = run(dets, texts, lat=41.31, lon=69.25)[0]
    b = run(dets, texts, lat=41.40, lon=69.30)[0]   # mashina boshqa joyda
    assert a["category"] == "vehicle_ad" and a["plate"] == "01A777AA"
    assert a["reason"] == "vehicle_no_passport" and a["violation_id"] == b["violation_id"]


def test_vehicle_ad_with_passport():
    client.post("/api/vehicle-permits", json={"plate": "01 B 555 BB", "valid_until": "2099-01-01"})
    d = run([("bus", (100, 100, 600, 450)), ("advertising on a vehicle", (200, 150, 450, 300))],
            {520: [("01 B 555 BB", 40)]})[0]
    assert d["status"] == "legal"


def test_vehicle_plate_unread_is_warning():
    d = run([("car", (100, 100, 600, 450)), ("advertising banner", (200, 150, 450, 300))])[0]
    assert d["status"] == "warning" and d["reason"] == "plate_unread"


def test_report_page():
    d = run([("billboard", (0, 0, 300, 200))], {300: [("Магазин", 50)]}, lat=41.45, lon=69.45)[0]
    r = client.get(f"/violations/{d['violation_id']}/report")
    assert r.status_code == 200 and "MJtK 178-1" in r.text and "6-modda" in r.text
