"""Server: qurilmalardan kadr qabul qiladi, AI bilan tahlil qiladi, natijani saqlaydi."""
import html
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import cv2
import numpy as np
from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import config, detector, voting
from .db import get_conn, init_db
from .geo import haversine_m
from .legality import evaluate
from .ocr import normalize_plate
from .rules import CATEGORY_UZ, FINDINGS, STATUS_UZ

app = FastAPI(title="Noqonuniy reklama aniqlovchi AI", version="0.1.0")
init_db()

STATIC_DIR = config.BASE_DIR / "static"
app.mount("/media", StaticFiles(directory=config.MEDIA_DIR), name="media")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _check_key(key: Optional[str]):
    if key != config.DEVICE_API_KEY:
        raise HTTPException(401, "API kalit noto'g'ri")


# ----------------------------------------------------------------- kadr qabul qilish
def process_frame(jpeg: bytes, camera_id: str, lat: Optional[float], lon: Optional[float],
                  min_hits: Optional[int] = None):
    img = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(400, "Rasm o'qilmadi (JPEG/PNG yuboring)")

    with get_conn() as conn:
        cam = conn.execute("SELECT * FROM cameras WHERE id=?", (camera_id,)).fetchone()
        if cam is None:
            conn.execute("INSERT INTO cameras(id, name, lat, lon, last_seen) VALUES(?,?,?,?,?)",
                         (camera_id, camera_id, lat, lon, _now()))
        else:
            conn.execute("UPDATE cameras SET last_seen=? WHERE id=?", (_now(), camera_id))
            # Statsionar kamera GPS yubormasa — ro'yxatdagi joylashuvi ishlatiladi
            if lat is None or lon is None:
                lat, lon = cam["lat"], cam["lon"]

        dets = detector.analyze(img)
        votes = voting.vote(camera_id, dets, img.shape, lat, lon,
                            config.VOTE_MIN_HITS if min_hits is None else max(1, min_hits))

        day = datetime.now().strftime("%Y%m%d")
        (config.MEDIA_DIR / day).mkdir(exist_ok=True)
        stem = f"{day}/{camera_id}_{uuid.uuid4().hex[:8]}"
        frame_rel = f"{stem}.jpg"
        annotated = img.copy()

        cur = conn.execute(
            "INSERT INTO frames(camera_id, lat, lon, image_path, created_at, n_detections) VALUES(?,?,?,?,?,?)",
            (camera_id, lat, lon, frame_rel, _now(), len(dets)))
        frame_id = cur.lastrowid

        results = []
        for i, d in enumerate(dets):
            v = evaluate(conn, d.category, lat, lon, d.qr_text, d.language, d.plate)
            x1, y1, x2, y2 = [int(t) for t in d.box]
            crop_rel = f"{stem}_d{i}.jpg"
            crop = img[max(0, y1):y2, max(0, x1):x2]
            if crop.size:
                cv2.imwrite(str(config.MEDIA_DIR / crop_rel), crop)

            color = STATUS_COLOR.get(v.status, (200, 200, 200))
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 3)
            cv2.putText(annotated, f"{d.category} {d.confidence:.2f} {v.reason}", (x1, max(20, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            ocr_text = d.language.text if d.language else None
            violation_id = None
            hits, confirmed = votes[i]
            if v.status in ("illegal", "warning") and confirmed:
                violation_id = _upsert_violation(conn, lat, lon, v, d, crop_rel, frame_rel, camera_id)

            conn.execute(
                """INSERT INTO detections(frame_id,label,confidence,x1,y1,x2,y2,crop_path,qr_text,
                   status,reason,permit_id,violation_id,category,ocr_text,plate,findings)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (frame_id, d.label, d.confidence, x1, y1, x2, y2, crop_rel, d.qr_text,
                 v.status, v.reason, v.permit_id, violation_id, d.category, ocr_text, d.plate,
                 json.dumps(v.findings, ensure_ascii=False)))
            results.append({"label": d.label, "category": d.category,
                            "category_uz": CATEGORY_UZ.get(d.category, d.category),
                            "confidence": round(d.confidence, 3), "box": [x1, y1, x2, y2],
                            "qr": d.qr_text, "ocr_text": ocr_text, "plate": d.plate,
                            "status": v.status, "status_uz": STATUS_UZ.get(v.status, v.status),
                            "reason": v.reason, "reason_uz": _reason_uz(v.reason),
                            "findings": v.findings, "articles": v.articles,
                            "permit_id": v.permit_id, "violation_id": violation_id,
                            "hits": hits, "confirmed": confirmed})

        cv2.imwrite(str(config.MEDIA_DIR / frame_rel), annotated)

    return {"frame_id": frame_id, "camera_id": camera_id, "lat": lat, "lon": lon,
            "image": f"/media/{frame_rel}", "detections": results}


STATUS_COLOR = {"illegal": (0, 0, 255), "warning": (0, 165, 255), "legal": (0, 180, 0), "exempt": (200, 160, 0)}


def _reason_uz(code: str) -> str:
    if code == "ok":
        return "Ruxsatnoma bor"
    if code == "own_signboard":
        return "O'z binosidagi peshlavha — reklama emas (13.10.2026)"
    return FINDINGS.get(code, (None, code))[1]


def _upsert_violation(conn, lat, lon, v, d, crop, frame_image, camera_id) -> int:
    """Bir joydagi (yoki bir mashinadagi) bir xil qoidabuzarlik har kadrda yangidan yaratilmasin."""
    since = (datetime.now(timezone.utc) - timedelta(hours=config.DEDUP_HOURS)).isoformat()
    rows = conn.execute("SELECT * FROM violations WHERE last_seen>=? AND state IN ('new','confirmed')", (since,))
    for row in rows:
        same = False
        if d.category == "vehicle_ad":
            same = bool(d.plate) and row["plate"] == d.plate      # mashina harakatlanadi — raqam bo'yicha
        elif lat is not None and row["lat"] is not None and row["category"] != "vehicle_ad":
            same = haversine_m(lat, lon, row["lat"], row["lon"]) <= config.DEDUP_RADIUS_M
        if same:
            conn.execute("UPDATE violations SET last_seen=?, hits=hits+1, lat=COALESCE(?,lat), lon=COALESCE(?,lon) "
                         "WHERE id=?", (_now(), lat, lon, row["id"]))
            return row["id"]
    cur = conn.execute(
        """INSERT INTO violations(lat,lon,reason,label,first_seen,last_seen,best_crop,camera_id,
           category,findings,articles,plate,severity,frame_image) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (lat, lon, v.reason, d.label, _now(), _now(), crop, camera_id, d.category,
         json.dumps(v.findings, ensure_ascii=False), v.articles, d.plate, v.status, frame_image))
    return cur.lastrowid


@app.post("/api/v1/frames", summary="Kadr yuborish (multipart) — Raspberry Pi uchun")
async def upload_frame(image: UploadFile = File(...), camera_id: str = Form(...),
                       lat: Optional[float] = Form(None), lon: Optional[float] = Form(None),
                       min_hits: Optional[int] = Form(None, description="Necha kadrda ko'rinsa yoziladi (1 = darhol)"),
                       x_api_key: Optional[str] = Header(None)):
    _check_key(x_api_key)
    return process_frame(await image.read(), camera_id, lat, lon, min_hits)


@app.post("/api/v1/frames/raw", summary="Kadr yuborish (xom JPEG body) — ESP32-CAM uchun")
async def upload_raw(request: Request, camera_id: str, lat: Optional[float] = None,
                     lon: Optional[float] = None, min_hits: Optional[int] = None,
                     x_api_key: Optional[str] = Header(None)):
    _check_key(x_api_key)
    return process_frame(await request.body(), camera_id, lat, lon, min_hits)


# ----------------------------------------------------------------- dashboard API
@app.get("/api/violations")
def list_violations(state: Optional[str] = None, limit: int = 200):
    q, args = "SELECT * FROM violations", []
    if state:
        q += " WHERE state=?"
        args.append(state)
    q += " ORDER BY last_seen DESC LIMIT ?"
    args.append(limit)
    with get_conn() as c:
        rows = [dict(r) for r in c.execute(q, args)]
    return [_violation_out(r) for r in rows]


def _violation_out(r: dict) -> dict:
    r["reason_uz"] = _reason_uz(r["reason"])
    r["category_uz"] = CATEGORY_UZ.get(r.get("category") or "", r.get("category"))
    r["findings"] = json.loads(r["findings"]) if r.get("findings") else []
    r["crop_url"] = f"/media/{r['best_crop']}" if r["best_crop"] else None
    r["frame_url"] = f"/media/{r['frame_image']}" if r.get("frame_image") else None
    r["report_url"] = f"/violations/{r['id']}/report"
    return r


class StateIn(BaseModel):
    state: str


@app.patch("/api/violations/{vid}")
def set_violation_state(vid: int, body: StateIn):
    if body.state not in ("new", "confirmed", "dismissed", "removed"):
        raise HTTPException(400, "state: new|confirmed|dismissed|removed")
    with get_conn() as c:
        c.execute("UPDATE violations SET state=? WHERE id=?", (body.state, vid))
    return {"ok": True}


@app.get("/api/frames/recent")
def recent_frames(limit: int = 20):
    with get_conn() as c:
        return [dict(r) | {"url": f"/media/{r['image_path']}"} for r in
                c.execute("SELECT * FROM frames ORDER BY id DESC LIMIT ?", (limit,))]


@app.get("/api/stats")
def stats():
    with get_conn() as c:
        one = lambda q: c.execute(q).fetchone()[0]
        return {
            "frames": one("SELECT COUNT(*) FROM frames"),
            "detections": one("SELECT COUNT(*) FROM detections"),
            "legal": one("SELECT COUNT(*) FROM detections WHERE status='legal'"),
            "exempt": one("SELECT COUNT(*) FROM detections WHERE status='exempt'"),
            "warning": one("SELECT COUNT(*) FROM detections WHERE status='warning'"),
            "illegal": one("SELECT COUNT(*) FROM detections WHERE status='illegal'"),
            "language": one("SELECT COUNT(*) FROM detections WHERE findings LIKE '%foreign_only%' "
                            "OR findings LIKE '%translation_over%'"),
            "vehicles": one("SELECT COUNT(*) FROM detections WHERE category='vehicle_ad'"),
            "by_category": {r[0]: r[1] for r in c.execute(
                "SELECT category, COUNT(*) FROM detections GROUP BY category")},
            "open_violations": one("SELECT COUNT(*) FROM violations WHERE state IN ('new','confirmed')"),
            "cameras": [dict(r) for r in c.execute("SELECT * FROM cameras")],
        }


class PermitIn(BaseModel):
    permit_no: str
    owner: Optional[str] = None
    address: Optional[str] = None
    lat: float
    lon: float
    ad_type: Optional[str] = None
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None


@app.get("/api/permits")
def list_permits():
    with get_conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM permits ORDER BY id DESC")]


@app.post("/api/permits")
def add_permit(p: PermitIn):
    with get_conn() as c:
        cur = c.execute(
            """INSERT INTO permits(permit_no,owner,address,lat,lon,ad_type,valid_from,valid_until)
               VALUES(?,?,?,?,?,?,?,?)""",
            (p.permit_no, p.owner, p.address, p.lat, p.lon, p.ad_type, p.valid_from, p.valid_until))
        return {"id": cur.lastrowid}


@app.delete("/api/permits/{pid}")
def delete_permit(pid: int):
    with get_conn() as c:
        c.execute("DELETE FROM permits WHERE id=?", (pid,))
    return {"ok": True}


class ZoneIn(BaseModel):
    name: str
    lat: float
    lon: float
    radius_m: float


@app.get("/api/zones")
def list_zones():
    with get_conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM forbidden_zones")]


@app.post("/api/zones")
def add_zone(z: ZoneIn):
    with get_conn() as c:
        cur = c.execute("INSERT INTO forbidden_zones(name,lat,lon,radius_m) VALUES(?,?,?,?)",
                        (z.name, z.lat, z.lon, z.radius_m))
        return {"id": cur.lastrowid}


class CameraIn(BaseModel):
    id: str
    name: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    heading: Optional[float] = None


@app.post("/api/cameras")
def upsert_camera(cam: CameraIn):
    with get_conn() as c:
        c.execute("""INSERT INTO cameras(id,name,lat,lon,heading) VALUES(?,?,?,?,?)
                     ON CONFLICT(id) DO UPDATE SET name=excluded.name, lat=excluded.lat,
                     lon=excluded.lon, heading=excluded.heading""",
                  (cam.id, cam.name or cam.id, cam.lat, cam.lon, cam.heading))
    return {"ok": True}


class VehiclePermitIn(BaseModel):
    plate: str
    owner: Optional[str] = None
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None


@app.get("/api/vehicle-permits")
def list_vehicle_permits():
    with get_conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM vehicle_permits ORDER BY id DESC")]


@app.post("/api/vehicle-permits")
def add_vehicle_permit(p: VehiclePermitIn):
    with get_conn() as c:
        cur = c.execute("INSERT INTO vehicle_permits(plate,owner,valid_from,valid_until) VALUES(?,?,?,?)",
                        (normalize_plate(p.plate), p.owner, p.valid_from, p.valid_until))
        return {"id": cur.lastrowid}


@app.get("/violations/{vid}/report", response_class=HTMLResponse, summary="Dalil varaqasi (chop etish uchun)")
def violation_report(vid: int, request: Request):
    with get_conn() as c:
        row = c.execute("SELECT * FROM violations WHERE id=?", (vid,)).fetchone()
    if row is None:
        raise HTTPException(404, "Topilmadi")
    v = _violation_out(dict(row))
    e = html.escape
    items = "".join(f"<li><b>{e(f['text'])}</b><br><small>{e(f['article'])}</small></li>" for f in v["findings"])
    coords = f"{v['lat']:.6f}, {v['lon']:.6f}" if v["lat"] is not None else "noma'lum"
    maplink = (f"<a href='https://www.openstreetmap.org/?mlat={v['lat']}&mlon={v['lon']}#map=18/{v['lat']}/{v['lon']}'>"
               f"xaritada ochish</a>") if v["lat"] is not None else ""
    img = f"<img src='{e(v['frame_url'] or v['crop_url'] or '')}'>" if (v["frame_url"] or v["crop_url"]) else ""
    crop = f"<img class='crop' src='{e(v['crop_url'])}'>" if v["crop_url"] else ""
    return f"""<!doctype html><html lang="uz"><head><meta charset="utf-8"><title>Dalil varaqasi #{vid}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:820px;margin:24px auto;padding:0 16px;color:#111}}
h1{{font-size:20px}} table{{border-collapse:collapse;width:100%}} td{{border:1px solid #ccc;padding:6px 8px;vertical-align:top}}
td:first-child{{width:34%;color:#555}} img{{max-width:100%;border:1px solid #ccc;margin-top:10px}} img.crop{{max-height:220px}}
.note{{background:#fff7e6;border:1px solid #f0c36d;padding:8px 10px;margin:14px 0;font-size:13px}}
@media print{{button{{display:none}}}}</style></head><body>
<button onclick="print()">Chop etish / PDF</button>
<h1>Tashqi reklama bo'yicha qoidabuzarlik ehtimoli — dalil varaqasi #{vid}</h1>
<table>
<tr><td>Holat</td><td>{e(STATUS_UZ.get(v['severity'] or 'illegal', ''))} · ish holati: {e(v['state'])}</td></tr>
<tr><td>Konstruksiya turi</td><td>{e(v['category_uz'] or v['label'] or '')}</td></tr>
<tr><td>Koordinata</td><td>{coords} {maplink}</td></tr>
<tr><td>Birinchi / oxirgi aniqlangan</td><td>{e(v['first_seen'])} / {e(v['last_seen'])} ({v['hits']} marta)</td></tr>
<tr><td>Kamera</td><td>{e(v['camera_id'] or '')}</td></tr>
{f"<tr><td>Davlat raqami</td><td>{e(v['plate'])}</td></tr>" if v.get('plate') else ''}
<tr><td>Aniqlangan buzilishlar</td><td><ul>{items}</ul></td></tr>
</table>
<div class="note">Bu varaqa AI tizim tomonidan avtomatik tayyorlandi. Ogohlantirish xati yoki sanksiya
rasmiylashtirilishidan oldin inspektor joyida tekshirishi va tasdiqlashi shart.</div>
{crop}{img}
</body></html>"""


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(STATIC_DIR / "index.html")
