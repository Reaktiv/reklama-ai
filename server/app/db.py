"""SQLite ma'lumotlar bazasi (MVP uchun yetarli; keyin PostgreSQL+PostGIS ga o'tish oson)."""
import sqlite3
from contextlib import contextmanager

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS cameras (
    id TEXT PRIMARY KEY,
    name TEXT,
    lat REAL, lon REAL,            -- statsionar kamera joylashuvi
    heading REAL,                  -- qaysi tomonga qaragan (gradus), ixtiyoriy
    last_seen TEXT
);

-- Ruxsat berilgan reklamalar reyestri (hokimiyat / reklama bo'limi ma'lumoti)
CREATE TABLE IF NOT EXISTS permits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    permit_no TEXT UNIQUE NOT NULL,   -- ruxsatnoma raqami, QR kod ichida ham shu
    owner TEXT,
    address TEXT,
    lat REAL NOT NULL, lon REAL NOT NULL,
    ad_type TEXT,                     -- billboard, stand, banner...
    valid_from TEXT, valid_until TEXT
);

-- Reklama qo'yish taqiqlangan hududlar (doira ko'rinishida, soddalik uchun)
CREATE TABLE IF NOT EXISTS forbidden_zones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT, lat REAL NOT NULL, lon REAL NOT NULL, radius_m REAL NOT NULL
);

-- Transportdagi reklama pasportlari (13.10.2026 dan xabarnoma orqali, avtomatik va bepul)
CREATE TABLE IF NOT EXISTS vehicle_permits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plate TEXT UNIQUE NOT NULL,       -- davlat raqami, bo'sh joysiz: 01A123BC
    owner TEXT, valid_from TEXT, valid_until TEXT
);

CREATE TABLE IF NOT EXISTS frames (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    camera_id TEXT, lat REAL, lon REAL,
    image_path TEXT, created_at TEXT, n_detections INTEGER
);

CREATE TABLE IF NOT EXISTS detections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    frame_id INTEGER REFERENCES frames(id),
    label TEXT, confidence REAL,
    x1 REAL, y1 REAL, x2 REAL, y2 REAL,
    crop_path TEXT,
    qr_text TEXT,
    status TEXT,           -- legal | illegal
    reason TEXT,           -- no_permit | expired | forbidden_zone | qr_mismatch | ok
    permit_id INTEGER,
    violation_id INTEGER
);

-- Qoidabuzarlik = bir joydagi noqonuniy reklama (bir nechta kadrlar birlashtiriladi)
CREATE TABLE IF NOT EXISTS violations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lat REAL, lon REAL, reason TEXT, label TEXT,
    first_seen TEXT, last_seen TEXT, hits INTEGER DEFAULT 1,
    best_crop TEXT, camera_id TEXT,
    state TEXT DEFAULT 'new'   -- new | confirmed | dismissed | removed
);
"""


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_conn():
    conn = connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


# Eski bazaga yangi ustunlarni qo'shish (ma'lumot yo'qolmaydi)
MIGRATIONS = {
    "detections": {"category": "TEXT", "ocr_text": "TEXT", "plate": "TEXT", "findings": "TEXT"},
    "violations": {"category": "TEXT", "findings": "TEXT", "articles": "TEXT", "plate": "TEXT",
                   "severity": "TEXT DEFAULT 'illegal'", "frame_image": "TEXT"},
}


def init_db():
    with get_conn() as c:
        c.executescript(SCHEMA)
        for table, cols in MIGRATIONS.items():
            have = {r["name"] for r in c.execute(f"PRAGMA table_info({table})")}
            for col, typ in cols.items():
                if col not in have:
                    c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typ}")
