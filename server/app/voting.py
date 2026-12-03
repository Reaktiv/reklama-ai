"""Bir necha kadr bo'yicha ovoz berish: reklama bir kameraning ketma-ket kadrlarida
VOTE_MIN_HITS marta ko'rinsagina qoidabuzarlik yoziladi. Bitta kadrdagi tasodifiy xato
(soya, deraza, o'tib ketgan mashina) shu bilan bazaga tushmaydi.

Moslik: bir xil turkum va (ramkalar ustma-ust tushadi YOKI GPS bo'yicha VOTE_RADIUS_M ichida).
Birinchisi statsionar kamera uchun, ikkinchisi mashinaga o'rnatilgan kamera uchun.
Xotira jarayon ichida (server qayta ishga tushsa nolga tushadi) — MVP uchun yetarli.
"""
import time
from collections import defaultdict, deque
from threading import Lock

from . import config
from .geo import haversine_m

_hist = defaultdict(lambda: deque(maxlen=config.VOTE_WINDOW))   # camera_id -> [(t, [obs...])]
_lock = Lock()


def _iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0.0


def _match(o, p) -> bool:
    if o["cat"] != p["cat"]:
        return False
    if _iou(o["box"], p["box"]) >= config.VOTE_IOU:
        return True
    if None not in (o["lat"], o["lon"], p["lat"], p["lon"]):
        return haversine_m(o["lat"], o["lon"], p["lat"], p["lon"]) <= config.VOTE_RADIUS_M
    return False


def vote(camera_id: str, dets, img_shape, lat, lon, min_hits: int):
    """Har bir detection uchun shu kadr bilan birga necha kadrda ko'ringanini qaytaradi
    va (hits >= min_hits) — tasdiqlanganmi."""
    h, w = img_shape[:2]
    now = time.time()
    obs = [{"cat": d.category, "lat": lat, "lon": lon,
            "box": (d.box[0] / w, d.box[1] / h, d.box[2] / w, d.box[3] / h)} for d in dets]
    with _lock:
        hist = _hist[camera_id]
        while hist and now - hist[0][0] > config.VOTE_SECONDS:
            hist.popleft()
        out = []
        for o in obs:
            hits = 1 + sum(any(_match(o, p) for p in frame) for _, frame in hist)
            out.append((hits, hits >= min_hits))
        hist.append((now, obs))
    return out


def reset():
    with _lock:
        _hist.clear()
