#!/usr/bin/env python3
"""Raspberry Pi klienti: 1–4 ta USB web kamera (yoki IP kamera) + GPS modul -> server.

Tez boshlash (2 ta USB kamera + GPS, mashinada):
  python3 client.py --server http://SERVER_IP:8001 --camera-id pi-01 --cams old=auto,orqa=auto --gps auto

Kameralarni ro'yxatlash (qaysi USB portda qaysi kamera):
  python3 client.py --list-cams

Avval qurilmalarni tekshirish (serverga hech narsa yubormaydi):
  python3 client.py --check --cams old=auto,orqa=auto --gps auto

Kameralar navbatma-navbat o'qiladi. Har kadr serverga "<camera-id>-<nom>" bilan boradi,
masalan pi-01-old va pi-01-orqa — dashboardda qaysi kamera ko'rganini bilasiz.

Boshqa variantlar:
  --cams old=auto,orqa=auto          auto = USB kameralarni port tartibida o'zi topadi
  --cams old=/dev/v4l/by-path/...    aniq USB port (kamera joyi almashmasligi uchun)
  --source 0 | rtsp://...            eski 1 kamerali rejim (--cams berilmasa)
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

    # Fon oqimi faqat grab() qiladi (JPEG ni ochmaydi) — 1 GB Pi da 2 kamera uchun CPU/RAM tejaladi.
    # Kadr kerak bo'lgandagina retrieve() bilan ochiladi.

    def __init__(self, source, width, height, name="kamera", fps=10):
        self.source = int(source) if str(source).isdigit() else source
        self.width, self.height, self.name, self.fps = width, height, name, fps
        self.cap, self.ok, self.lock = None, False, threading.Lock()
        self.opened_at = 0.0
        threading.Thread(target=self._loop, daemon=True).start()

    @property
    def is_local(self):
        return isinstance(self.source, int) or str(self.source).startswith("/dev/")

    def _open(self):
        if self.is_local:
            cap = cv2.VideoCapture(self.source, cv2.CAP_V4L2)
            # MJPG — USB kameralar yuqori o'lchamni shu formatda tez va kam USB tarmog'i bilan beradi
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            cap.set(cv2.CAP_PROP_FPS, self.fps)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        else:
            cap = cv2.VideoCapture(self.source)
        return cap

    def _loop(self):
        while True:
            cap = self._open()
            with self.lock:
                self.cap = cap
                self.opened_at = time.time()
            while cap.isOpened():
                with self.lock:
                    ok = cap.grab()
                    self.ok = ok
                if not ok:
                    break
                time.sleep(0.005)
            with self.lock:
                self.cap, self.ok = None, False
            cap.release()
            print(f"[{self.name}] kamera ({self.source}) ochilmadi yoki uzildi, 2 soniyadan keyin qayta urinish...")
            time.sleep(2)

    def read(self):
        with self.lock:
            if self.cap is None or not self.ok:
                return None
            ok, f = self.cap.retrieve()
            return f if ok else None


def list_usb_cams():
    """USB kameralarni USB port tartibida topadi. Har kamera 2 ta /dev/video beradi — faqat asosiysini olamiz."""
    # Pi 4 da bitta kamera "usb" va "usbv2" yo'llari bilan ikki marta chiqadi, ichki kodeklar ham bor —
    # faqat USB larni olib, bir xil /dev/video ga ishora qiladiganlarini bittaga qisqartiramiz.
    paths, seen = [], set()
    for p in sorted(glob.glob("/dev/v4l/by-path/*-video-index0")):
        if "-usb" not in p:
            continue
        real = os.path.realpath(p)
        if real not in seen:
            seen.add(real)
            paths.append(p)
    if paths:
        return paths
    return sorted(glob.glob("/dev/video*"), key=lambda p: int(p.replace("/dev/video", "") or 0))[::2]


def parse_cams(spec):
    """'old=auto,orqa=/dev/video2' -> [('old', 'auto'), ('orqa', '/dev/video2')]"""
    out = []
    for i, part in enumerate(x for x in spec.split(",") if x.strip()):
        name, _, src = part.partition("=")
        out.append((name.strip(), src.strip() or "auto") if src else (f"cam{i + 1}", name.strip()))
    free = [p for p in list_usb_cams() if p not in {s for _, s in out}]
    res = []
    for name, src in out:
        if src == "auto":
            if not free:
                print(f"[{name}] uchun USB kamera topilmadi! --list-cams bilan tekshiring.")
                continue
            src = free.pop(0)
        res.append((name, src))
    return res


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
def send(args, jpeg: bytes, lat, lon, camera_id=None) -> bool:
    camera_id = camera_id or args.camera_id
    data = {"camera_id": camera_id}
    if lat is not None:
        data |= {"lat": lat, "lon": lon}
    try:
        r = requests.post(f"{args.server}/api/v1/frames", data=data,
                          files={"image": ("frame.jpg", jpeg, "image/jpeg")},
                          headers={"X-API-Key": args.key}, timeout=30)
        r.raise_for_status()
        res = r.json()
        bad = [d for d in res["detections"] if d["status"] == "illegal"]
        print(f"[{time.strftime('%H:%M:%S')}] {camera_id} {lat},{lon}: {len(res['detections'])} reklama, {len(bad)} noqonuniy")
        return True
    except requests.RequestException as e:
        print("Yuborishda xato:", e)
        return False


def check(args, gps, cams):
    """Qurilmalarni tekshirish rejimi: har kameradan kadr saqlanadi, GPS holati chiqariladi."""
    print("Tekshiruv rejimi. To'xtatish: Ctrl+C")
    saved = set()
    while True:
        for cam in cams:
            if cam.name in saved:
                continue
            frame = cam.read()
            # USB kamera yoqilgach birinchi 2–3 soniya avto-yorug'lik sozlanadi va kadrlar qora chiqadi
            if frame is not None and time.time() - cam.opened_at < 3:
                continue
            if frame is not None:
                fn = f"check_{cam.name}.jpg"
                cv2.imwrite(fn, frame)
                h, w = frame.shape[:2]
                print(f"Kamera [{cam.name}] OK: {w}x{h}, {cam.source} -> {fn} ga saqlandi")
                saved.add(cam.name)
            else:
                print(f"Kamera [{cam.name}]: hali kadr yo'q ({cam.source})...")
        if gps:
            fix = gps.fix
            print(f"GPS {gps.port}: sun'iy yo'ldoshlar={gps.sats} fix={fix} "
                  f"tezlik={gps.speed_kmh:.1f} km/soat | oxirgi qator: {gps.last_line[:40]}")
        time.sleep(2)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cams", help="masalan old=auto,orqa=auto (bir nechta kamera)")
    p.add_argument("--list-cams", action="store_true", help="ulangan USB kameralarni ko'rsatish")
    p.add_argument("--source", default="0", help="bitta kamera (--cams berilmasa)")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720)
    p.add_argument("--fps", type=int, default=10, help="kamera FPS (kam = CPU va USB tejaladi)")
    p.add_argument("--server", default="http://localhost:8001")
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

    if args.list_cams:
        cams = list_usb_cams()
        print("USB kameralar (port tartibida):" if cams else "USB kamera topilmadi. lsusb va v4l2-ctl --list-devices ni ko'ring.")
        for i, c in enumerate(cams):
            print(f"  {i + 1}) {c}  ->  {os.path.realpath(c)}")
        return

    gps = None
    if args.gps:
        port = GPSReader.autodetect() if args.gps == "auto" else args.gps
        if port:
            print("GPS porti:", port)
            gps = GPSReader(port, args.gps_baud)
            gps.start()
        else:
            print("GPS porti topilmadi! README dagi GPS bo'limini ko'ring.")

    if args.cams:
        cams = [Camera(src, args.width, args.height, name, args.fps) for name, src in parse_cams(args.cams)]
        multi = True
    else:
        cams = [Camera(args.source, args.width, args.height, "kamera", args.fps)]
        multi = False
    if not cams:
        return print("Birorta ham kamera yo'q, chiqildi.")
    for c in cams:
        print(f"Kamera [{c.name}]: {c.source}")
    if args.check:
        return check(args, gps, cams)

    queue = Path(args.queue_dir)
    queue.mkdir(exist_ok=True)
    prev_frame = {c.name: None for c in cams}
    prev_pos = {c.name: None for c in cams}
    while True:
        time.sleep(args.interval)
        sent_ok = False
        for cam in cams:  # kameralar navbatma-navbat
            cam_id = f"{args.camera_id}-{cam.name}" if multi else args.camera_id
            frame = cam.read()
            if frame is None:
                continue

            fix = gps.fix if gps else None
            lat, lon = fix if fix else (args.lat, args.lon)
            if args.require_gps and fix is None:
                print("GPS fix yo'q, kadr o'tkazib yuborildi")
                break

            moved = (fix is not None and prev_pos[cam.name] is not None and
                     haversine_m(*prev_pos[cam.name], *fix) >= args.min_move)
            if args.min_change and not moved and not changed(prev_frame[cam.name], frame, args.min_change):
                continue
            if args.blur and is_blurry(frame, args.blur):
                continue
            prev_frame[cam.name], prev_pos[cam.name] = frame, fix or prev_pos[cam.name]

            ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if not ok:
                continue
            if send(args, buf.tobytes(), lat, lon, cam_id):
                sent_ok = True
            else:
                name = f"{int(time.time() * 1000)}_{lat if lat is not None else ''}_{lon if lon is not None else ''}_{cam_id}.jpg"
                (queue / name).write_bytes(buf.tobytes())
        if not sent_ok:
            continue
        # Internet qaytganda navbatdagi eski kadrlarni ham yuboramiz
        for f in sorted(queue.glob("*.jpg"))[:5]:
            parts = f.stem.split("_", 3)
            _, qlat, qlon = parts[:3]
            qcam = parts[3] if len(parts) > 3 else None
            if send(args, f.read_bytes(), float(qlat) if qlat else None, float(qlon) if qlon else None, qcam):
                f.unlink()


if __name__ == "__main__":
    main()
