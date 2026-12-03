"""OCR (yozuvni o'qish), tilni aniqlash va davlat raqamini o'qish.

OCR dvigatellari (OCR_ENGINE):
  * tesseract — tavsiya: `apt install tesseract-ocr tesseract-ocr-uzb tesseract-ocr-uzb-cyrl
                tesseract-ocr-rus` va `pip install pytesseract`. Bitta o'tishda o'zbek (lotin/kirill),
                rus va ingliz matnini o'qiydi.
  * easyocr   — `pip install easyocr`, GPU bo'lsa tezroq. Ikki o'quvchi: ['uz','en'] va ['ru','en'].
  * none      — OCR o'chiq (til tekshiruvi ishlamaydi).
  * auto      — mavjud bo'lganini tanlaydi (standart).

Tilni aniqlash kutubxonasiz, qoidalar asosida: so'zlar, harflar va qo'shimchalar bo'yicha.
Qisqa reklama matnlari uchun umumiy til aniqlagichlardan ishonchliroq va tushuntirib beriladi.
"""
import os
import re
import shutil
from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np


@dataclass
class TextItem:
    text: str
    area: float = 1.0       # matn ramkasi maydoni (piksel^2), ulushni hisoblash uchun
    conf: float = 1.0
    lang: str = "unknown"   # uz | foreign | brand | neutral | unknown


@dataclass
class LanguageReport:
    items: List[TextItem] = field(default_factory=list)
    uz_area: float = 0.0
    foreign_area: float = 0.0
    has_ad_content: bool = False

    @property
    def text(self) -> str:
        return " | ".join(i.text for i in self.items)

    @property
    def foreign_share(self) -> float:
        total = self.uz_area + self.foreign_area
        return self.foreign_area / total if total else 0.0

    @property
    def verdict(self) -> str:
        if self.foreign_area == 0 and self.uz_area == 0:
            return "no_text"
        if self.uz_area == 0:
            return "foreign_only"
        return "has_uz"


# ----------------------------------------------------------------------------- Lug'atlar
# Tovar belgilari asl nomida yozilishi mumkin — til buzilishi hisoblanmaydi.
BRANDS = {
    "kfc", "mcdonalds", "coca-cola", "cocacola", "pepsi", "fanta", "sprite", "samsung", "apple",
    "artel", "beeline", "ucell", "mobiuz", "uzmobile", "humans", "click", "payme", "uzum", "korzinka",
    "makro", "havas", "evos", "oqtepa", "bellissimo", "starbucks", "adidas", "nike", "lg", "xiaomi",
    "huawei", "hyundai", "chevrolet", "kia", "byd", "nestle", "loreal", "zara", "lc", "waikiki",
    "texnomart", "mediapark", "idea", "asaxiy", "yandex", "wildberries", "ozon", "visa", "mastercard",
    "humo", "uzcard", "kapitalbank", "ipoteka", "hamkorbank", "anorbank", "tbc", "orient", "uzbekistan",
}

UZ_LATIN_WORDS = {
    "do'kon", "dokon", "savdo", "markazi", "markaz", "xizmat", "xizmati", "xizmatlari", "oziq", "ovqat",
    "mahsulotlari", "mahsulot", "kiyim", "kiyimlar", "poyabzal", "dorixona", "oshxona", "choyxona",
    "non", "go'sht", "gosht", "sut", "meva", "sabzavot", "uy", "uylar", "jihozlar", "qurilish", "materiallari",
    "avto", "ehtiyot", "qismlar", "ta'mirlash", "tamirlash", "sartaroshxona", "go'zallik", "salon", "saloni",
    "bolalar", "ayollar", "erkaklar", "sotuvda", "chegirma", "chegirmalar", "aksiya", "arzon", "yangi",
    "bepul", "yetkazib", "berish", "biz", "bilan", "va", "uchun", "har", "kuni", "ochiq", "yopiq", "soat",
    "telefon", "manzil", "kafe", "restoran", "milliy", "taomlar", "shirinliklar", "nonvoyxona", "qandolat",
    "o'quv", "markazi", "kurslari", "til", "ingliz", "tili", "maktab", "bog'cha", "klinika", "shifoxona",
    "stomatologiya", "tish", "optika", "ko'zoynak", "telefonlar", "kompyuter", "texnika", "maishiy",
    "mebel", "gilam", "parda", "to'y", "libos", "libosi", "gullar", "sovg'alar", "o'yinchoqlar", "kitob",
    "kitoblar", "bank", "filiali", "bankomat", "to'lov", "kredit", "muddatli", "nasiya", "qulay", "narx",
    "narxlar", "eng", "yaxshi", "sifatli", "toza", "issiq", "sovuq", "lavash", "shashlik", "somsa", "osh",
}
UZ_CYR_WORDS = {
    "дўкон", "савдо", "маркази", "хизмат", "хизмати", "озиқ", "овқат", "маҳсулотлари", "кийим",
    "дорихона", "ошхона", "чойхона", "нон", "гўшт", "сут", "мева", "уй", "қурилиш", "авто", "янги",
    "арзон", "чегирма", "акция", "ва", "учун", "биз", "билан", "очиқ", "соат", "манзил", "кафе",
    "ресторан", "миллий", "таомлар", "бепул", "сотувда", "болалар", "аёллар", "эркаклар", "салони",
}
RU_WORDS = {
    "магазин", "продукты", "продуктовый", "аптека", "одежда", "обувь", "мебель", "ремонт", "услуги",
    "салон", "красоты", "парикмахерская", "кафе", "ресторан", "столовая", "хлеб", "мясо", "молоко",
    "овощи", "фрукты", "скидка", "скидки", "акция", "новинка", "распродажа", "доставка", "бесплатно",
    "для", "детей", "женская", "мужская", "все", "по", "и", "в", "на", "от", "до", "цены", "низкие",
    "лучшие", "товары", "строительные", "материалы", "запчасти", "автозапчасти", "шиномонтаж",
    "автомойка", "цветы", "подарки", "игрушки", "книги", "оптика", "стоматология", "клиника",
    "центр", "учебный", "курсы", "английский", "язык", "банк", "кредит", "рассрочка", "открыто",
    "круглосуточно", "часы", "работы", "телефоны", "техника", "бытовая", "сотовые",
}
EN_WORDS = {
    "shop", "store", "market", "supermarket", "sale", "sales", "discount", "off", "new", "best", "the",
    "and", "for", "of", "coffee", "cafe", "restaurant", "pizza", "burger", "fast", "food", "fashion",
    "beauty", "salon", "barber", "barbershop", "hair", "nails", "spa", "fitness", "gym", "club", "center",
    "centre", "mall", "plaza", "city", "home", "house", "kids", "baby", "women", "men", "clothes",
    "shoes", "store", "open", "closed", "hours", "delivery", "free", "service", "services", "auto",
    "car", "wash", "parts", "mobile", "phone", "phones", "electronics", "pharmacy", "dental", "clinic",
    "school", "english", "academy", "hotel", "hostel", "bar", "lounge", "grill", "kebab", "bakery",
    "sweet", "sweets", "flowers", "gift", "gifts", "toys", "books", "optics", "furniture", "wedding",
    "dress", "boutique", "street", "style", "premium", "luxury", "express", "online", "outlet", "smart",
}
AD_CONTENT = {
    "aksiya", "chegirma", "chegirmalar", "arzon", "bepul", "skidka", "skidki", "sale", "discount",
    "off", "акция", "скидка", "скидки", "распродажа", "бесплатно", "чегирма", "акция", "нархлар",
    "narxlar", "narxi", "цены", "цена", "nasiya", "рассрочка", "kredit", "кредит", "1+1", "free",
}

UZ_CYR_LETTERS = set("ўқғҳЎҚҒҲ")
RU_ONLY_LETTERS = set("ыщЫЩ")
UZ_LAT_SUFFIXES = ("lar", "larimiz", "chi", "lik", "dagi", "xona", "imiz", "ingiz", "dan", "ning", "siz")
RU_SUFFIXES = ("ый", "ий", "ая", "ое", "ые", "ов", "ие", "ия", "ция", "ость", "ться", "ание", "ение")
UZ_CYR_SUFFIXES = ("лар", "чи", "лик", "даги", "хона", "имиз", "нинг", "сиз")

_WORD = re.compile(r"[A-Za-zА-Яа-яЁёЎўҚқҒғҲҳʻʼ'`’\-+0-9]+")
_CYR = re.compile(r"[А-Яа-яЁёЎўҚқҒғҲҳ]")
_LAT = re.compile(r"[A-Za-z]")


def _norm(w: str) -> str:
    return w.lower().replace("ʻ", "'").replace("ʼ", "'").replace("`", "'").replace("’", "'").strip("-'")


def word_lang(word: str) -> str:
    """Bitta so'z tili: uz | foreign | brand | neutral | unknown."""
    w = _norm(word)
    if not w or not re.search(r"[^\d+\-]", w):
        return "neutral"          # raqam, telefon, narx
    if w.replace("'", "") in BRANDS or w in BRANDS:
        return "brand"
    if _CYR.search(w):
        if set(w) & UZ_CYR_LETTERS or w in UZ_CYR_WORDS:
            return "uz"
        if set(w) & RU_ONLY_LETTERS or w in RU_WORDS:
            return "foreign"
        if w.endswith(UZ_CYR_SUFFIXES):
            return "uz"
        if w.endswith(RU_SUFFIXES):
            return "foreign"
        return "unknown"
    if _LAT.search(w):
        if w in UZ_LATIN_WORDS or "o'" in w or "g'" in w:
            return "uz"
        if w in EN_WORDS:
            return "foreign"
        if len(w) > 4 and w.endswith(UZ_LAT_SUFFIXES):
            return "uz"
        # Ingliz tiliga xos harf birikmalari o'zbek lotinida deyarli uchramaydi
        if re.search(r"(th|w|c(?!h)|ee|oo|ou|ck|ph)", w):
            return "foreign"
        return "unknown"
    return "neutral"


def classify_item(item: TextItem) -> TextItem:
    votes = {"uz": 0, "foreign": 0}
    words = _WORD.findall(item.text)
    langs = [word_lang(w) for w in words]
    for l in langs:
        if l in votes:
            votes[l] += 1
    if votes["uz"] == 0 and votes["foreign"] == 0:
        item.lang = "brand" if "brand" in langs else ("neutral" if langs and all(l == "neutral" for l in langs) else "unknown")
    else:
        item.lang = "uz" if votes["uz"] >= votes["foreign"] else "foreign"
    return item


def analyze_language(items: List[TextItem]) -> LanguageReport:
    rep = LanguageReport()
    for it in items:
        classify_item(it)
        rep.items.append(it)
        if it.lang == "uz":
            rep.uz_area += it.area
        elif it.lang == "foreign":
            rep.foreign_area += it.area
        words = {_norm(w) for w in _WORD.findall(it.text)}
        if words & AD_CONTENT or "%" in it.text or "$" in it.text:
            rep.has_ad_content = True
    return rep


# ----------------------------------------------------------------------------- Davlat raqami
# O'zbekiston raqamlari: jismoniy shaxs "01 A 123 BC", yuridik shaxs "01 123 ABC"
_PLATE_PATTERNS = [
    re.compile(r"(\d{2})\s*([A-Z])\s*(\d{3})\s*([A-Z]{2})"),
    re.compile(r"(\d{2})\s*(\d{3})\s*([A-Z]{3})"),
]


def find_plate(texts: List[str]) -> Optional[str]:
    joined = " ".join(texts).upper().replace("|", " ")
    joined = re.sub(r"[^A-Z0-9 ]", " ", joined)
    for p in _PLATE_PATTERNS:
        m = p.search(joined)
        if m:
            return "".join(m.groups())
    return None


def normalize_plate(plate: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", plate.upper())


# ----------------------------------------------------------------------------- OCR dvigatellari
class BaseOCR:
    name = "none"

    def read(self, img: np.ndarray) -> List[TextItem]:
        return []


class TesseractOCR(BaseOCR):
    name = "tesseract"

    def __init__(self):
        import pytesseract
        self.pt = pytesseract
        have = set(pytesseract.get_languages(config=""))
        want = [l for l in ("uzb", "uzb_cyrl", "rus", "eng") if l in have]
        self.lang = "+".join(want) or "eng"

    def read(self, img):
        d = self.pt.image_to_data(img, lang=self.lang, output_type=self.pt.Output.DICT)
        lines = {}
        for i, txt in enumerate(d["text"]):
            if not txt.strip() or float(d["conf"][i]) < 40:
                continue
            key = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
            ln = lines.setdefault(key, [[], 0.0])
            ln[0].append(txt)
            ln[1] += d["width"][i] * d["height"][i]
        return [TextItem(" ".join(ws), area) for ws, area in lines.values()]


class EasyOCR(BaseOCR):
    name = "easyocr"

    def __init__(self):
        import easyocr
        gpu = os.getenv("OCR_GPU", "0") == "1"
        self.readers = [easyocr.Reader(["uz", "en"], gpu=gpu), easyocr.Reader(["ru", "en"], gpu=gpu)]

    def read(self, img):
        best = {}
        for r in self.readers:
            for box, txt, conf in r.readtext(img):
                xs, ys = [p[0] for p in box], [p[1] for p in box]
                key = (round(min(xs) / 20), round(min(ys) / 20))  # bir joydagi natijalardan eng ishonchlisi
                area = (max(xs) - min(xs)) * (max(ys) - min(ys))
                if conf > 0.3 and (key not in best or conf > best[key].conf):
                    best[key] = TextItem(txt, float(area), float(conf))
        return list(best.values())


_engine: Optional[BaseOCR] = None


def get_ocr() -> BaseOCR:
    global _engine
    if _engine is None:
        choice = os.getenv("OCR_ENGINE", "auto")
        candidates = [choice] if choice != "auto" else ["tesseract", "easyocr"]
        for c in candidates:
            try:
                if c == "tesseract" and shutil.which("tesseract"):
                    _engine = TesseractOCR()
                elif c == "easyocr":
                    _engine = EasyOCR()
            except Exception as e:  # kutubxona yo'q
                print(f"OCR '{c}' ishga tushmadi: {e}")
            if _engine:
                break
        _engine = _engine or BaseOCR()
        print("OCR dvigateli:", _engine.name)
    return _engine


def set_ocr(engine: BaseOCR):
    """Testlar va tajriba uchun OCR ni almashtirish."""
    global _engine
    _engine = engine
