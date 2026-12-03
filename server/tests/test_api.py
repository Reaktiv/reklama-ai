import os
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["DETECTOR"] = "mock"

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import qrcode  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)
KEY = {"X-API-Key": "hakaton-secret"}


def make_scene(qr_text=None):
    """Ko'cha fonida oq to'rtburchak 'reklama stendi' (ixtiyoriy QR bilan)."""
    img = np.full((600, 800, 3), 90, np.uint8)
    cv2.rectangle(img, (200, 120), (600, 460), (240, 240, 240), -1)
    cv2.rectangle(img, (200, 120), (600, 460), (20, 20, 20), 6)
    if qr_text:
        q = np.array(qrcode.make(qr_text).convert("RGB"))[:, :, ::-1]
        q = cv2.resize(q, (200, 200), interpolation=cv2.INTER_NEAREST)
        img[190:390, 300:500] = q
    return cv2.imencode(".jpg", img)[1].tobytes()


def post(jpeg, lat=None, lon=None, cam="t1"):
    data = {"camera_id": cam}
    if lat is not None:
        data |= {"lat": lat, "lon": lon}
    r = client.post("/api/v1/frames", data=data, files={"image": ("f.jpg", jpeg, "image/jpeg")}, headers=KEY)
    assert r.status_code == 200, r.text
    return r.json()


def setup_module():
    client.post("/api/permits", json={"permit_no": "P-1", "lat": 41.30, "lon": 69.20,
                                      "valid_from": "2020-01-01", "valid_until": "2099-01-01"})
    client.post("/api/permits", json={"permit_no": "P-OLD", "lat": 41.40, "lon": 69.40,
                                      "valid_from": "2020-01-01", "valid_until": "2021-01-01"})
    client.post("/api/zones", json={"name": "Z", "lat": 41.50, "lon": 69.50, "radius_m": 100})


def test_auth():
    r = client.post("/api/v1/frames/raw?camera_id=x", content=make_scene())
    assert r.status_code == 401


def test_legal_by_location():
    d = post(make_scene(), 41.30001, 69.20001)["detections"]
    assert d and d[0]["status"] == "legal"


def test_illegal_no_permit_and_dedup():
    a = post(make_scene(), 41.35, 69.35)["detections"][0]
    b = post(make_scene(), 41.35001, 69.35001)["detections"][0]
    assert a["reason"] == "no_permit" and a["violation_id"] == b["violation_id"]


def test_expired_and_zone():
    assert post(make_scene(), 41.40, 69.40)["detections"][0]["reason"] == "expired"
    assert post(make_scene(), 41.50, 69.50)["detections"][0]["reason"] == "forbidden_zone"


def test_qr():
    assert post(make_scene("P-1"), 41.30, 69.20)["detections"][0]["qr"] == "P-1"
    assert post(make_scene("FAKE-9"), 41.30, 69.20)["detections"][0]["reason"] == "qr_unknown"
    assert post(make_scene("P-1"), 41.6, 69.6)["detections"][0]["reason"] == "qr_mismatch"


def test_raw_endpoint_uses_camera_location():
    client.post("/api/cameras", json={"id": "esp", "lat": 41.30, "lon": 69.20})
    r = client.post("/api/v1/frames/raw?camera_id=esp", content=make_scene(), headers=KEY)
    assert r.json()["lat"] == 41.30 and r.json()["detections"][0]["status"] == "legal"


def test_dashboard_endpoints():
    assert client.get("/").status_code == 200
    s = client.get("/api/stats").json()
    assert s["illegal"] >= 3
    v = client.get("/api/violations").json()
    assert client.patch(f"/api/violations/{v[0]['id']}", json={"state": "confirmed"}).json()["ok"]


def test_vote_needs_two_frames():
    """min_hits=2: birinchi kadrda qoidabuzarlik yozilmaydi, ikkinchisida yoziladi."""
    def send():
        return client.post("/api/v1/frames", data={"camera_id": "vote-cam", "lat": 41.30, "lon": 69.30, "min_hits": 2},
                           files={"image": ("f.jpg", make_scene(), "image/jpeg")}, headers=KEY).json()
    first = send()["detections"][0]
    assert first["confirmed"] is False and first["violation_id"] is None and first["hits"] == 1
    second = send()["detections"][0]
    assert second["confirmed"] is True and second["violation_id"] is not None and second["hits"] == 2
