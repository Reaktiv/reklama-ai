"""Reklama MAZMUNI tekshiruvi: taqiqlangan yoki cheklangan tovar/xizmat reklamasi.

Ikki manba:
  1. OCR matni (asosiy, tushuntirib beriladi): kalit so'zlar va brendlar — o'zbek (lotin/kirill),
     rus va ingliz tillarida.
  2. Rasm (ixtiyoriy, CLIP zero-shot): shisha, sigaret, kazino, qurol, odobsiz tasvir.
     Faqat rasm bo'yicha topilgan holat har doim "warning" (inspektor tekshiradi), chunki CLIP xato qilishi mumkin.

Huquqiy asos: "Reklama to'g'risida"gi Qonun O'RQ-776 (07.06.2022):
  16-modda (reklamaga asosiy talablar: pornografiya, giyohvand vositalar, chet el valyutasidagi narx,
  litsenziyasiz tovar), 17 (voyaga yetmaganlar), 34 (dori vositalari), 37 (energetik ichimliklar),
  38 (alkogol), 39 (pivo, vino), 40 (tamaki va nikotin iste'mol qilish qurilmalari),
  41 (pirotexnika, qurol), 46 (lotereya, tavakkalchilikka asoslangan o'yinlar).
  Moddalarning nomlari lex.uz dagi mundarijadan olingan; har bir moddaning to'liq matnini
  inspektor tekshiradi. Shuning uchun tizim "qoidabuzarlik ehtimoli" deydi, jarimani inson soladi.

Yangi so'z qo'shish: RULES ichidagi tegishli ro'yxatga yozing. Oxiri "*" bilan tugagan so'z —
o'zak (masalan "сигарет*" -> сигарета, сигареты); qolganlari butun so'z sifatida qidiriladi.
"""
import os
import re
from typing import Callable, List, Optional, Sequence

LAW = "\"Reklama to'g'risida\"gi Qonun (O'RQ-776)"

# code: (severity, tushuntirish, modda, [kalit so'zlar])
RULES = {
    "alcohol": ("illegal", "Alkogol mahsuloti reklamasi (aroq, vino, pivo va h.k.)", f"{LAW} 38–39-moddalar", [
        "aroq", "araq", "арақ", "ароқ", "водк*", "vodka", "konyak", "коньяк*", "cognac", "brandy", "бренди",
        "viski", "whisky", "whiskey", "виски", "tekila", "tequila", "текил*", "liker", "ликер*", "ликёр*",
        "shampan*", "шампанск*", "champagne", "prosecco", "sharob", "шароб", "vino", "вино", "wine", "wines",
        "pivo", "пиво", "пивн*", "beer", "beers", "alkogol*", "алкогол*", "alcohol*", "spirtli", "спиртн*",
        "ichimlik spirt*", "pub", "пивбар", "craft beer", "draft beer", "lager",
        # brendlar
        "heineken", "baltika", "балтика", "tuborg", "carlsberg", "sarbast", "сарбаст", "budweiser",
        "stella artois", "bavaria", "kozel", "козел", "zatecky", "zlaty bazant", "hoegaarden", "guinness",
        "corona extra", "smirnoff", "absolut vodka", "nemiroff", "немирофф", "хортиця", "хортица",
        "jack daniel*", "jameson", "johnnie walker", "chivas", "jagermeister", "jägermeister", "martini",
        "bacardi", "hennessy", "remy martin", "moet", "moët", "beluga", "russian standard", "русский стандарт",
        "zelenaya marka", "зеленая марка", "зелёная марка", "parliament vodka", "khortytsa",
    ]),
    "tobacco": ("illegal", "Tamaki, sigaret, vape yoki nikotin mahsuloti reklamasi", f"{LAW} 40-modda", [
        "sigaret*", "сигарет*", "cigarette*", "cigar", "cigars", "сигар", "сигары", "sigara", "tamaki", "тамаки",
        "табак*", "tobacco", "кальян*", "kalyan", "qalyon", "қалъён", "hookah", "vape", "vapes", "vaping",
        "вейп*", "vayp", "elektron sigaret*", "электронн* сигарет*", "e-cig*", "nikotin*", "никотин*",
        "nicotine", "snus", "снюс", "nasvoy", "nasvay", "носвой", "насвай", "pod-sistema", "под-систем*",
        "жидкост* для вейп*", 
        # brendlar
        "marlboro", "мальборо", "winston", "винстон", "camel", "кэмел", "kent", "l&m", "davidoff", "chesterfield",
        "lucky strike", "pall mall", "rothmans", "sobranie", "собрание", "esse", "philip morris", "iqos",
        "айкос", "heets", "terea", "glo", "juul", "elf bar", "elfbar", "hqd", "lost mary", "vozol", "geek bar",
        "parliament",
    ]),
    "gambling": ("illegal", "Qimor, kazino yoki bukmeker (stavka) reklamasi", f"{LAW} 46-modda", [
        "qimor*", "қимор*", "азарт*", "kazino", "казино", "casino", "ruletka", "рулетк*", "roulette",
        "poker", "покер", "jackpot", "джекпот", "bukmeker*", "букмекер*", "bookmaker", "stavka", "stavkalar",
        "ставк*", "garov tikish", "slot", "slots", "слот*", "игровые автоматы", "o'yin avtomat*",
        "betting", "sports bet*",
        # brendlar
        "1xbet", "1хбет", "melbet", "мелбет", "mostbet", "мостбет", "pin-up", "pinup", "пин-ап", "betwinner",
        "parimatch", "париматч", "fonbet", "фонбет", "linebet", "22bet", "olimpbet", "1win", "vavada",
        "вавада", "betandreas", "leon bet*", "leonbets",
    ]),
    "narcotics": ("illegal", "Giyohvand yoki psixotrop modda reklamasi", f"{LAW} 16-modda", [
        "narkotik*", "наркот*", "giyohvand*", "гиёҳванд*", "marixuana", "marihuana", "марихуан*", "cannabis",
        "kannabis", "konopl*", "конопл*", "гашиш", "gashish", "spays", "спайс", "mefedron", "мефедрон",
        "кокаин", "kokain", "cocaine", "geroin", "героин", "heroin", "амфетамин", "amfetamin", "lsd", "экстази",
        "ekstazi", "закладк*", "zakladka", "zakladki", "соль скорост*", "наркошоп", "гидра",
    ]),
    "indecent": ("illegal", "Pornografik yoki odobsiz mazmun", f"{LAW} 16-modda", [
        "porno*", "порно*", "porn", "xxx", "sexy", "секс*", "intim", "интим*", "эскорт*", "escort",
        "стриптиз*", "striptiz", "stripclub", "strip club", "erotik*", "эрот*", "erotic*", "fahsh",
    ]),
    "weapons": ("warning", "Qurol, o'q-dori yoki pirotexnika reklamasi (cheklangan)", f"{LAW} 41-modda", [
        "qurol*", "қурол*", "оружи*", "weapon*", "gun", "guns", "gunshop", "pistolet", "пистолет*", "pistol",
        "miltiq", "милтиқ", "ружь*", "винтовк*", "rifle", "травмат*", "patron", "patronlar", "патрон*",
        "ammo", "pirotexnika", "пиротехник*", "pyrotechnic*", "feyerverk", "фейерверк*", "fireworks", "салют*",
        "petarda", "петард*",
    ]),
    "medicine": ("warning", "Dori yoki davolash haqida va'da (retseptli dori, kafolatli davo)", f"{LAW} 34-modda", [
        "100% davo", "davolash kafolat*", "kafolatli davo*", "shifo kafolat*", "davolaydi", "даволайди",
        "лечит", "вылечит", "излеч*", "гарантия излечения", "без операции", "operatsiyasiz",
        "antibiotik*", "антибиотик*", "antibiotic*", "viagra", "виагра", "sialis", "cialis", "сиалис",
        "potentsiya", "потенци*", "дапоксетин", "tramadol", "трамадол", "трамал",
        "ozdiruvchi", "ozish kafolat*", "похуд*", "жиросжигат*", "бад", "биодобавк*", "dietary supplement",
        "retseptsiz", "без рецепта", "no prescription",
    ]),
    "energy_drink": ("warning", "Energetik ichimlik reklamasi (cheklangan)", f"{LAW} 37-modda", [
        "energetik", "энергетик*", "energy drink", "энергетическ* напит*", "red bull", "redbull",
        "adrenaline rush", "monster energy", "flash up", "gorilla energy", "burn energy", "18+ energy",
    ]),
    "foreign_currency": ("warning", "Narx chet el valyutasida ko'rsatilgan", f"{LAW} 16-modda", []),
}

# Rasm bo'yicha (CLIP) tekshiruv uchun ta'riflar. Neytral ta'riflar soxta signalni kamaytiradi.
IMAGE_PROMPTS = {
    "alcohol": ["an advertisement for beer with a beer bottle or glass",
                "an advertisement for vodka, whisky or wine bottles"],
    "tobacco": ["an advertisement for cigarettes or tobacco", "an advertisement for a vape or electronic cigarette",
                "a person smoking a cigarette"],
    "gambling": ["an advertisement for a casino with roulette or slot machines",
                 "an advertisement for a sports betting company"],
    "weapons": ["an advertisement showing a gun, pistol or rifle"],
    "indecent": ["a sexually explicit image of a naked person", "a woman in lingerie in a provocative pose"],
}
NEUTRAL_PROMPTS = [
    "an advertisement for food or a restaurant", "an advertisement for a soft drink or juice",
    "an advertisement for coffee or tea", "an advertisement for a mobile phone or electronics",
    "an advertisement for clothes or shoes", "an advertisement for a bank or mobile operator",
    "an advertisement for a car", "an advertisement for real estate or apartments",
    "a pharmacy sign", "a shop sign with text", "a supermarket sign", "a building facade",
    "a street with cars", "an advertisement for cosmetics", "an advertisement for an education center",
]
IMAGE_THRESHOLD = float(os.getenv("CONTENT_IMG_THRESHOLD", "0.8"))

_CURRENCY = re.compile(
    r"(\$\s?\d|\d[\d\s.,]*\s?(\$|usd\b|у\.\s?е\.|eur\b|€|доллар|dollar|evro|евро\b))", re.IGNORECASE)


def _norm(text: str) -> str:
    t = text.lower().replace("ʻ", "'").replace("ʼ", "'").replace("`", "'").replace("’", "'").replace("ё", "е")
    return re.sub(r"\s+", " ", t)


def _compile(term: str) -> re.Pattern:
    term = _norm(term)
    parts = []
    for word in term.split(" "):
        stem = word.endswith("*")
        w = re.escape(word.rstrip("*"))
        parts.append(w + (r"[\w'-]*" if stem else ""))
    # so'z chegarasi: oldi va orqasida harf/raqam bo'lmasin
    return re.compile(r"(?<![\w])" + r"\s+".join(parts) + r"(?![\w])")


_PATTERNS = {code: [(t, _compile(t)) for t in terms] for code, (_, _, _, terms) in RULES.items()}


def scan_text(text: Optional[str]) -> List[dict]:
    """OCR matnidan taqiqlangan/cheklangan mazmunni topadi. [{code, severity, text, article, matched}]"""
    if not text:
        return []
    t = _norm(text)
    out = []
    for code, pats in _PATTERNS.items():
        matched = [term for term, p in pats if p.search(t)]
        if code == "foreign_currency" and _CURRENCY.search(t):
            matched = [_CURRENCY.search(t).group(0).strip()]
        if matched:
            sev, uz, art, _ = RULES[code]
            out.append({"code": f"content_{code}", "severity": sev, "text": uz, "article": art,
                        "matched": matched[:5], "source": "matn"})
    return out


# ----------------------------------------------------------------------------- Rasm (CLIP)
# classifier(img_bgr, prompts) -> ehtimollar ro'yxati (softmax, yig'indisi 1)
_classifier: Optional[Callable[[object, Sequence[str]], List[float]]] = None
_classifier_tried = False


def set_image_classifier(fn):
    """Testlar yoki serverdagi mavjud CLIP modelini ulash uchun."""
    global _classifier, _classifier_tried
    _classifier, _classifier_tried = fn, True


def _auto_classifier():
    """open_clip yoki openai-clip o'rnatilgan bo'lsa, ViT-B/32 ni yuklaydi. Bo'lmasa — None."""
    if os.getenv("CONTENT_CLIP", "1") == "0":
        return None
    # 1) Serverda CLIP_REFINE yoqilgan bo'lsa — o'sha modelni qayta ishlatamiz (GPU xotirasi tejaladi)
    try:
        from . import config
        if getattr(config, "CLIP_REFINE", False):
            import clip
            import torch
            from PIL import Image
            from .clip_refine import get_refiner
            r = get_refiner()
            cache = {}

            def classify_shared(img_bgr, prompts):
                key = tuple(prompts)
                with torch.no_grad():
                    if key not in cache:
                        tf = r.model.encode_text(clip.tokenize(list(prompts)).to(r.device)).float()
                        cache[key] = tf / tf.norm(dim=-1, keepdim=True)
                    im = r.preprocess(Image.fromarray(img_bgr[:, :, ::-1].copy())).unsqueeze(0).to(r.device)
                    f = r.model.encode_image(im).float()
                    f = f / f.norm(dim=-1, keepdim=True)
                    return (100.0 * f @ cache[key].T).softmax(dim=-1)[0].tolist()

            print("Kontent tekshiruvi: CLIP_REFINE modeli ulandi")
            return classify_shared
    except Exception as e:
        print("Kontent tekshiruvi: umumiy CLIP ulanmadi:", e)
    # 2) Alohida model — faqat CONTENT_CLIP=separate bo'lsa (zaxira/mock serverda GPU ni band qilmaslik uchun)
    if os.getenv("CONTENT_CLIP", "1") != "separate":
        return None
    try:
        import torch
        from PIL import Image
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        try:
            import open_clip
            model, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="openai", device=dev)
            tok = open_clip.get_tokenizer("ViT-B-32")
        except ImportError:
            import clip
            model, pre = clip.load("ViT-B/32", device=dev)
            tok = clip.tokenize
        model.eval()
        cache = {}

        def classify(img_bgr, prompts):
            key = tuple(prompts)
            with torch.no_grad():
                if key not in cache:
                    tf = model.encode_text(tok(list(prompts)).to(dev)).float()
                    cache[key] = tf / tf.norm(dim=-1, keepdim=True)
                im = pre(Image.fromarray(img_bgr[:, :, ::-1].copy())).unsqueeze(0).to(dev)
                f = model.encode_image(im).float()
                f = f / f.norm(dim=-1, keepdim=True)
                return (100.0 * f @ cache[key].T).softmax(dim=-1)[0].tolist()

        print("Kontent tekshiruvi: CLIP ulandi (", dev, ")")
        return classify
    except Exception as e:  # kutubxona yoki og'irliklar yo'q — faqat matn tekshiruvi ishlaydi
        print("Kontent tekshiruvi: CLIP yo'q, faqat matn bo'yicha:", e)
        return None


def scan_image(img) -> List[dict]:
    global _classifier, _classifier_tried
    if img is None or getattr(img, "size", 0) == 0:
        return []
    if not _classifier_tried:
        _classifier_tried = True
        _classifier = _auto_classifier()
    if _classifier is None:
        return []
    prompts, owner = [], []
    for code, ps in IMAGE_PROMPTS.items():
        prompts += ps
        owner += [code] * len(ps)
    prompts += NEUTRAL_PROMPTS
    owner += [None] * len(NEUTRAL_PROMPTS)
    try:
        probs = _classifier(img, prompts)
    except Exception as e:
        print("Kontent CLIP xatosi:", e)
        return []
    score = {}
    for o, p in zip(owner, probs):
        score[o] = score.get(o, 0.0) + p
    best = max((c for c in score if c), key=lambda c: score[c])
    if score[best] < IMAGE_THRESHOLD:
        return []
    _, uz, art, _ = RULES[best]
    return [{"code": f"content_{best}_img", "severity": "warning",
             "text": f"Rasmda ehtimol: {uz[0].lower() + uz[1:]} — AI taxmini, tekshirish kerak",
             "article": art, "score": round(score[best], 2), "source": "rasm"}]


def scan(img=None, text: Optional[str] = None) -> List[dict]:
    """Matn + rasm. Bir toifa matnda topilsa, rasm natijasi takrorlanmaydi."""
    hits = scan_text(text)
    seen = {h["code"] for h in hits}
    for h in scan_image(img):
        if h["code"].replace("_img", "") not in seen:
            hits.append(h)
    return hits


def register_findings(findings: dict):
    """rules.FINDINGS ga kodlarni qo'shadi (dashboard sabab matnini ko'rsatishi uchun)."""
    for code, (sev, uz, art, _) in RULES.items():
        findings.setdefault(f"content_{code}", (sev, uz, art))
        findings.setdefault(f"content_{code}_img", ("warning", f"Rasmda ehtimol: {uz} (tekshirish kerak)", art))
