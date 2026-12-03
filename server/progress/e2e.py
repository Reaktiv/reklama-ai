"""Jonli serverga haqiqiy foto yuborib tekshirish: python progress/e2e.py [rasm.jpg]"""
import json, sys, time, urllib.request, uuid
img = sys.argv[1] if len(sys.argv) > 1 else "/tmp/bus.jpg"
b = uuid.uuid4().hex
parts = []
for k, v in {"camera_id": "e2e-sinov", "lat": "41.3111", "lon": "69.2797", "min_hits": "1"}.items():
    parts.append(f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
parts.append(f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"t.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n".encode() + open(img, "rb").read() + b"\r\n")
body = b"".join(parts) + f"--{b}--\r\n".encode()
req = urllib.request.Request("http://127.0.0.1:8001/api/v1/frames", body, {"X-API-Key": "hakaton-secret", "Content-Type": f"multipart/form-data; boundary={b}"})
t = time.time(); r = json.load(urllib.request.urlopen(req, timeout=300))
print(f"{time.time()-t:.1f}s frame={r["frame_id"]}")
for d in r["detections"]:
    print(" ", d["label"], d["confidence"], d["status_uz"], repr(d["ocr_text"]), d.get("violation_id"))
