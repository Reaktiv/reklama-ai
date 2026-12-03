#!/usr/bin/env python3
"""Raspberry Pi klienti: USB web kamera (yoki IP kamera) + GPS modul -> server.

Tez boshlash (web kamera + GPS, mashinada):
  python3 client.py --server http://SERVER_IP:8000 --camera-id pi-01 --gps auto

Avval qurilmalarni tekshirish (serverga hech narsa yubormaydi):
  python3 client.py --check --gps auto

Boshqa variantlar:
  --source 0 | 1                     USB kamera raqami (standart 0)
  --source rtsp://user:pass@IP/...   IP kamera
  --gps /dev/ttyACM0                 GPS portini qo'lda berish (auto = o'zi topadi)
  --lat 41.31 --lon 69.27            GPS siz, qotirilgan kamera
  --require-gps                      GPS fix bo'lmasa kadr yubormaslik (mashina uchun tavsiya)

Kadr qachon yuboriladi: sahna o'zgarganda YOKI mashina --min-move metrdan ko'p yurganda.
Server ishlamay qolsa kadrlar diskdagi navbatga yoziladi va keyin yuboriladi.
"""
import argparse
import glob
import math
import os
import threading
import time
from pathlib import Path

import cv2
import requests

GPS_PORT_CANDIDATES = ["/dev/ttyACM0", "/dev/ttyUSB0", "/dev/serial0", "/dev/ttyAMA0", "/dev/ttyS0"]


def haversine_m(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2 +
         math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * 6371000 * math.asin(math.sqrt(a))


# ----------------------------------------------------------------------------- GPS
class GPSReader(threading.Thread):
    """NMEA GPS (NEO-6M/7M/8M, USB GPS) ni o'qiydi. Uzilib qolsa qayta ulanadi."""

    STALE_SEC = 10  # shuncha soniya yangi koordinata kelmasa — fix yo'q deb hisoblanadi

    def __init__(self, port, baud):
        super().__init__(daemon=True)
        self.port, self.baud = port, baud
        self.lat = self.lon = None
        self.sats = 0
        self.speed_kmh = 0.0
        self.updated = 0.0
        self.last_line = ""

    @staticmethod
    def autodetect():
        ports = GPS_PORT_CANDIDATES + sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))
        for p in dict.fromkeys(ports):
            if os.path.exists(p):
                return p
        return None

    @property
    def fix(self):
        if self.lat is None or time.time() - self.updated > self.STALE_SEC:
            return None
        return self.lat, self.lon

    def run(self):
        import pynmea2
        import serial
        while True:
            try:
                with serial.Serial(self.port, self.baud, timeout=1) as s:
                    while True:
                        line = s.readline().decode("ascii", errors="ignore").strip()
                        if not line.startswith("$"):
                            continue
                        self.last_line = line
                        try:
                            msg = pynmea2.parse(line)
                        except pynmea2.ParseError:
                            continue
                        t = msg.sentence_type
                        if t == "GGA":
                            self.sats = int(msg.num_sats or 0)
                            if int(msg.gps_qual or 0) > 0 and msg.latitude:
                                self.lat, self.lon, self.updated = msg.latitude, msg.longitude, time.time()
                        elif t == "RMC" and msg.status == "A" and msg.latitude:
                            self.lat, self.lon, self.updated = msg.latitude, msg.longitude, time.time()
                            self.speed_kmh = float(msg.spd_over_grnd or 0) * 1.852
            except Exception as e:  # port yo'qoldi, ruxsat yo'q va h.k.
                print(f"GPS xato ({self.port}): {e}. 3 soniyadan keyin qayta urinish")
                time.sleep(3)


# ----------------------------------------------------------------------------- Kamera
class Camera:
    """Kameradan doim eng so'nggi kadrni ushlab turadi (bufer kechikmasligi uchun)."""

    def __init__(self, source, width, height):
        self.source = int(source) if str(source).isdigit() else source
        self.width, self.height = width, height
        self.frame, self.lock = None, threading.Lock()
        threading.Thread(target=self._loop, daemon=True).start()

    def _open(self):
        if isinstance(self.source, int):
            cap = cv2.VideoCapture(self.source, cv2.CAP_V4L2)
            # MJPG — USB kameralar yuqori o'lchamni shu formatda tez beradi
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        else:
            cap = cv2.VideoCapture(self.source)
        return cap

    def _loop(self):
        while True:
            cap = self._open()
            while cap.isOpened():
                ok, f = cap.read()
                if not ok:
                    break
                with self.lock:
                    self.frame = f
            cap.release()
            print("Kamera ochilmadi yoki uzildi, 2 soniyadan keyin qayta urinish...")
            time.sleep(2)

    def read(self):
        with self.lock:
            return None if self.frame is None else self.frame.copy()


def changed(prev, cur, threshold):
    if prev is None:
        return True
    a = cv2.resize(cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY), (64, 48))
    b = cv2.resize(cv2.cvtColor(cur, cv2.COLOR_BGR2GRAY), (64, 48))
    return float(cv2.absdiff(a, b).mean()) > threshold


def is_blurry(frame, threshold):
    """Mashina silkinganda xira chiqqan kadrlarni tashlab yuborish."""
    return cv2.Laplacian(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var() < threshold


# ----------------------------------------------------------------------------- Yuborish
def send(args, jpeg: bytes, lat, lon) -> bool:
    data = {"camera_id": args.camera_id}
    if lat is not None:
        data |= {"lat": lat, "lon": lon}
    try:
        r = requests.post(f"{args.server}/api/v1/frames", data=data,
                          files={"image": ("frame.jpg", jpeg, "image/jpeg")},
                          headers={"X-API-Key": args.key}, timeout=30)
        r.raise_for_status()
        res = r.json()
        bad = [d for d in res["detections"] if d["status"] == "illegal"]
        print(f"[{time.strftime('%H:%M:%S')}] {lat},{lon}: {len(res['detections'])} reklama, {len(bad)} noqonuniy")
        return True
    except requests.RequestException as e:
        print("Yuborishda xato:", e)
        return False


def check(args, gps, cam):
    """Qurilmalarni tekshirish rejimi: kamera kadri saqlanadi, GPS holati chiqariladi."""
    print("Tekshiruv rejimi. To'xtatish: Ctrl+C")
    saved = False
    while True:
        frame = cam.read()
        if frame is not None and not saved:
            cv2.imwrite("check_frame.jpg", frame)
            h, w = frame.shape[:2]
            print(f"Kamera OK: {w}x{h}, kadr check_frame.jpg ga saqlandi")
            saved = True
        elif frame is None:
            print("Kamera: hali kadr yo'q...")
        if gps:
            fix = gps.fix
            print(f"GPS {gps.port}: sun'iy yo'ldoshlar={gps.sats} fix={fix} "
                  f"tezlik={gps.speed_kmh:.1f} km/soat | oxirgi qator: {gps.last_line[:40]}")
        time.sleep(2)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", default="0")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720)
    p.add_argument("--server", default="http://localhost:8000")
    p.add_argument("--camera-id", default="pi-cam-01")
    p.add_argument("--key", default=os.getenv("DEVICE_API_KEY", "hakaton-secret"))
    p.add_argument("--interval", type=float, default=2, help="kadrlar orasidagi minimal vaqt (s)")
    p.add_argument("--min-change", type=float, default=6.0, help="sahna o'zgarish chegarasi, 0 = o'chiq")
    p.add_argument("--min-move", type=float, default=15, help="shuncha metr yurilsa albatta yuboriladi")
    p.add_argument("--blur", type=float, default=60, help="xiralik chegarasi, 0 = o'chiq")
    p.add_argument("--lat", type=float)
    p.add_argument("--lon", type=float)
    p.add_argument("--gps", help="'auto' yoki port, masalan /dev/ttyACM0")
    p.add_argument("--gps-baud", type=int, default=9600)
    p.add_argument("--require-gps", action="store_true")
    p.add_argument("--queue-dir", default="queue")
    p.add_argument("--check", action="store_true", help="faqat kamera va GPS ni tekshirish")
    args = p.parse_args()

    gps = None
    if args.gps:
        port = GPSReader.autodetect() if args.gps == "auto" else args.gps
        if port:
            print("GPS porti:", port)
            gps = GPSReader(port, args.gps_baud)
            gps.start()
        else:
            print("GPS porti topilmadi! README dagi GPS bo'limini ko'ring.")

    cam = Camera(args.source, args.width, args.height)
    if args.check:
        return check(args, gps, cam)

    queue = Path(args.queue_dir)
    queue.mkdir(exist_ok=True)
    prev_frame, prev_pos = None, None
    while True:
        time.sleep(args.interval)
        frame = cam.read()
        if frame is None:
            continue

        fix = gps.fix if gps else None
        lat, lon = fix if fix else (args.lat, args.lon)
        if args.require_gps and fix is None:
            print("GPS fix yo'q, kadr o'tkazib yuborildi")
            continue

        moved = (fix is not None and prev_pos is not None and
                 haversine_m(*prev_pos, *fix) >= args.min_move)
        if args.min_change and not moved and not changed(prev_frame, frame, args.min_change):
            continue
        if args.blur and is_blurry(frame, args.blur):
            continue
        prev_frame, prev_pos = frame, fix or prev_pos

        ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not ok:
            continue
        if not send(args, buf.tobytes(), lat, lon):
            name = f"{int(time.time() * 1000)}_{lat if lat is not None else ''}_{lon if lon is not None else ''}.jpg"
            (queue / name).write_bytes(buf.tobytes())
            continue
        # Internet qaytganda navbatdagi eski kadrlarni ham yuboramiz
        for f in sorted(queue.glob("*.jpg"))[:5]:
            _, qlat, qlon = f.stem.split("_")
            if send(args, f.read_bytes(), float(qlat) if qlat else None, float(qlon) if qlon else None):
                f.unlink()


if __name__ == "__main__":
    main()
