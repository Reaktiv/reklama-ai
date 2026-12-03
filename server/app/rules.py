"""Qonunchilik qoidalari: reklama turlari, hudud profillari va buzilgan moddalar.

Manbalar: research/tashqi-reklama-qonunchilik.md va research/manbalar-va-keyslar.md.
Raqamlarni o'zgartirishdan oldin o'sha fayllardagi asl manbaga qarang.
"""
import os

# ----------------------------------------------------------------------------- Reklama turlari
# AI detektor chiqaradigan yorliq (label) -> tizimdagi turkum (category).
# YOLO-World shu matnlar bo'yicha qidiradi; o'zingiz o'qitgan modelda ham shu nomlarni ishlating.
LABEL_CATEGORY = {
    # Fasaddan tashqaridagi alohida konstruksiyalar — o'lchamidan qat'i nazar reklama
    "billboard": "billboard",
    "advertising banner": "banner",
    "banner hanging across the road": "banner_over_road",
    "banner on a tree": "sign_on_tree",
    "advertising sign on a lamp post": "sign_on_pole",
    "rooftop advertising sign": "rooftop",
    "a-frame sidewalk sign": "a_frame",
    "freestanding pole sign": "pole_sign",
    "advertising stand": "pole_sign",
    # Tadbirkorning o'z binosidagi nomi (13.10.2026 dan reklama emas)
    "shop name sign above entrance": "own_signboard",
    "storefront sign with 3d letters": "own_signboard",
    # Transport
    "advertising on a vehicle": "vehicle_ad",
}

# Kontekst obyektlari: o'zi reklama emas, lekin qaror uchun kerak
CONTEXT_LABELS = {
    "car": "vehicle", "bus": "vehicle", "truck": "vehicle", "van": "vehicle",
    "shop entrance": "entrance", "shop window": "entrance",
}

CATEGORY_UZ = {
    "billboard": "Bilbord",
    "banner": "Banner",
    "banner_over_road": "Yo'l ustidagi banner",
    "sign_on_tree": "Daraxtdagi reklama",
    "sign_on_pole": "Ustun/tayanchdagi reklama",
    "rooftop": "Tom ustidagi reklama",
    "a_frame": "Shtender (A-taxta)",
    "pole_sign": "Alohida turgan ustun/stend",
    "own_signboard": "O'z binosidagi peshlavha",
    "vehicle_ad": "Transportdagi reklama",
    "advertising": "Reklama",
}

# ----------------------------------------------------------------------------- Hudud profillari
# 104-son qaror 96(b): masofa va taqiqlarni hokimliklar belgilaydi, shuning uchun profil hududga bog'liq.
PROFILES = {
    "toshkent": {
        "permit_radius_m": 40,
        "forbidden_zone_buffer_m": 50,     # reklamasiz zona chegarasidan >= 50 m (gazeta.uz, 2024)
        # Toshkent dizayn-kodi: shtender, daraxt/yoritish ustunidagi, yo'l ustidagi banner taqiqlangan
        "banned_categories": ["a_frame", "sign_on_tree", "sign_on_pole", "banner_over_road"],
        "max_translation_share": 0.40,     # Reklama qonuni 6-modda: tarjima <= 40%
    },
    "default": {
        "permit_radius_m": 40,
        "forbidden_zone_buffer_m": 50,
        "banned_categories": ["sign_on_tree", "banner_over_road"],
        "max_translation_share": 0.40,
    },
}

REGION = os.getenv("REGION", "toshkent")


def profile() -> dict:
    return PROFILES.get(REGION, PROFILES["default"])


# ----------------------------------------------------------------------------- Qoidabuzarlik kodlari
# severity: illegal = aniq qoidabuzarlik ehtimoli; warning = inspektor ko'rib chiqishi kerak
ART_PLACEMENT = "MJtK 178-1-modda 2-qism (tashqi reklamani joylashtirish tartibini buzish); VMQ 104-son"
ART_LANGUAGE = "\"Reklama to'g'risida\"gi Qonun 6-modda; \"Davlat tili haqida\"gi Qonun 20-modda"
ART_VEHICLE = "VMQ 13.10.2026 qarori (transport reklamasi xabarnomasi/pasporti); MJtK 178-1-modda 2-qism"

FINDINGS = {
    "no_permit":        ("illegal", "Bu joyda ruxsatnoma (pasport) yo'q", ART_PLACEMENT),
    "expired":          ("illegal", "Ruxsatnoma muddati o'tgan", ART_PLACEMENT),
    "forbidden_zone":   ("illegal", "Reklamasiz hudud (+50 m bufer)", ART_PLACEMENT),
    "qr_unknown":       ("illegal", "QR kod reyestrda yo'q (soxta)", ART_PLACEMENT),
    "qr_mismatch":      ("illegal", "QR kod boshqa manzilga tegishli", ART_PLACEMENT),
    "banned_type":      ("illegal", "Bu turdagi konstruksiya hududda taqiqlangan", ART_PLACEMENT),
    "signboard_has_ad": ("warning", "Peshlavhada reklama mazmuni bor (aksiya, narx) — reklama sifatida pasport kerak",
                         "\"Reklama to'g'risida\"gi Qonun 2-modda; " + ART_PLACEMENT),
    "foreign_only":     ("illegal", "Yozuv faqat chet tilida, davlat tilida matn yo'q", ART_LANGUAGE),
    "translation_over": ("warning", "Chet tilidagi matn maydoni 40% dan ko'p", ART_LANGUAGE),
    "vehicle_no_passport": ("illegal", "Transportdagi reklama uchun pasport yo'q", ART_VEHICLE),
    "vehicle_expired":  ("illegal", "Transport reklamasi pasporti muddati o'tgan", ART_VEHICLE),
    "plate_unread":     ("warning", "Davlat raqami o'qilmadi — qo'lda tekshirish kerak", ART_VEHICLE),
    "no_location":      ("warning", "Joylashuv noma'lum", ""),
}

STATUS_UZ = {
    "illegal": "Qoidabuzarlik",
    "warning": "Tekshirish kerak",
    "legal": "Qonuniy",
    "exempt": "Reklama emas (o'z peshlavhasi)",
}
