"""Reklama qonuniymi yoki yo'qmi — qoidalar dvigateli.

Bitta reklama bir nechta qoidani buzishi mumkin, shuning uchun har bir buzilish alohida
"finding" sifatida qaytadi (kod, jiddiylik, tushuntirish, modda).

1. Turkum bo'yicha:
   * o'z binosidagi peshlavha (13.10.2026 VMQ qarori) — reklama emas, pasport talab qilinmaydi.
     Lekin unda aksiya/narx kabi reklama mazmuni bo'lsa — "tekshirish kerak".
   * transportdagi reklama — davlat raqami bo'yicha transport reklamasi reyestridan tekshiriladi.
   * qolgan barcha konstruksiyalar (bilbord, banner, fasaddan tashqaridagi ustun, shtender) —
     o'lchamidan qat'i nazar reklama: taqiqlangan tur -> reklamasiz hudud -> QR -> 40 m reyestr.
2. Til (barcha turkumlar uchun, peshlavha ham): faqat chet tilida -> qoidabuzarlik;
   chet tilidagi matn 40% dan ko'p -> tekshirish kerak. Tovar belgilari hisobga olinmaydi.
"""
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional

from . import content
from .geo import haversine_m
from .ocr import normalize_plate
from .rules import FINDINGS, profile

content.register_findings(FINDINGS)


@dataclass
class Verdict:
    status: str                       # illegal | warning | legal | exempt
    findings: List[dict] = field(default_factory=list)
    permit_id: Optional[int] = None
    vehicle_permit_id: Optional[int] = None

    @property
    def reason(self) -> str:
        for sev in ("illegal", "warning"):
            for f in self.findings:
                if f["severity"] == sev:
                    return f["code"]
        return "own_signboard" if self.status == "exempt" else "ok"

    @property
    def articles(self) -> str:
        arts = []
        for f in self.findings:
            if f["article"] and f["article"] not in arts:
                arts.append(f["article"])
        return "; ".join(arts)


def finding(code: str, **extra) -> dict:
    sev, text, article = FINDINGS[code]
    return {"code": code, "severity": sev, "text": text, "article": article, **extra}


def _is_valid(permit, today: str) -> bool:
    if permit["valid_from"] and permit["valid_from"] > today:
        return False
    if permit["valid_until"] and permit["valid_until"] < today:
        return False
    return True


def check_placement(conn, lat, lon, qr_text, today):
    """Joylashtirish tartibi: reklamasiz hudud, QR, reyestr. (finding_code | None, permit_id)."""
    prof = profile()
    if lat is None or lon is None:
        if qr_text:
            p = conn.execute("SELECT * FROM permits WHERE permit_no=?", (qr_text,)).fetchone()
            if p is None:
                return "qr_unknown", None
            return (None if _is_valid(p, today) else "expired"), p["id"]
        return "no_location", None

    for z in conn.execute("SELECT * FROM forbidden_zones"):
        if haversine_m(lat, lon, z["lat"], z["lon"]) <= z["radius_m"] + prof["forbidden_zone_buffer_m"]:
            return "forbidden_zone", None

    radius = prof["permit_radius_m"]
    if qr_text:
        p = conn.execute("SELECT * FROM permits WHERE permit_no=?", (qr_text,)).fetchone()
        if p is None:
            return "qr_unknown", None
        if haversine_m(lat, lon, p["lat"], p["lon"]) > radius * 2:
            return "qr_mismatch", p["id"]
        return (None if _is_valid(p, today) else "expired"), p["id"]

    nearest, nearest_d = None, None
    for p in conn.execute("SELECT * FROM permits"):
        d = haversine_m(lat, lon, p["lat"], p["lon"])
        if d <= radius and (nearest_d is None or d < nearest_d):
            nearest, nearest_d = p, d
    if nearest is not None:
        return (None if _is_valid(nearest, today) else "expired"), nearest["id"]
    return "no_permit", None


def check_language(language) -> List[dict]:
    if language is None:
        return []
    if language.verdict == "foreign_only":
        return [finding("foreign_only", text_read=language.text)]
    if language.verdict == "has_uz" and language.foreign_share > profile()["max_translation_share"]:
        return [finding("translation_over", share=round(language.foreign_share, 2), text_read=language.text)]
    return []


def check_content(language) -> List[dict]:
    """Reklama mazmuni: alkogol, tamaki, qimor va h.k. Detektor rasm natijasini language.content_hits ga qo'yadi."""
    if language is None:
        return []
    hits = getattr(language, "content_hits", None)
    if hits is None:
        hits = content.scan_text(language.text)
    out = []
    for h in hits:
        h = dict(h)
        if h.get("matched"):
            h["text"] = f"{h['text']}: «{', '.join(h['matched'])}»"
        out.append(h)
    return out


def evaluate(conn, category: str, lat: Optional[float], lon: Optional[float],
             qr_text: Optional[str] = None, language=None, plate: Optional[str] = None,
             today: Optional[str] = None) -> Verdict:
    today = today or date.today().isoformat()
    v = Verdict("legal")

    if category == "own_signboard":
        if language is not None and language.has_ad_content:
            v.findings.append(finding("signboard_has_ad"))
    elif category == "vehicle_ad":
        if not plate:
            v.findings.append(finding("plate_unread"))
        else:
            vp = conn.execute("SELECT * FROM vehicle_permits WHERE plate=?", (normalize_plate(plate),)).fetchone()
            if vp is None:
                v.findings.append(finding("vehicle_no_passport", plate=plate))
            else:
                v.vehicle_permit_id = vp["id"]
                if vp["valid_until"] and vp["valid_until"] < today:
                    v.findings.append(finding("vehicle_expired", plate=plate))
    else:
        if category in profile()["banned_categories"]:
            v.findings.append(finding("banned_type", category=category))
        code, v.permit_id = check_placement(conn, lat, lon, qr_text, today)
        if code:
            v.findings.append(finding(code))

    v.findings += check_language(language)
    v.findings += check_content(language)

    sevs = {f["severity"] for f in v.findings}
    if "illegal" in sevs:
        v.status = "illegal"
    elif "warning" in sevs:
        v.status = "warning"
    elif category == "own_signboard":
        v.status = "exempt"
    return v


# Eski API bilan moslik (faqat joylashtirish tekshiruvi)
def judge(conn, lat, lon, qr_text, today=None) -> Verdict:
    return evaluate(conn, "advertising", lat, lon, qr_text, today=today)
