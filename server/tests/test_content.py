"""Reklama mazmuni: taqiqlangan/cheklangan tovar reklamasi (alkogol, tamaki, qimor...)."""
import pytest

from app import content
from test_rules import restore, run  # noqa: F401  (umumiy fixture va yordamchi)


@pytest.mark.parametrize("text,code", [
    ("Pivo Sarbast 0.5 L", "content_alcohol"),
    ("Свежее пиво на разлив", "content_alcohol"),
    ("Aroq va konyak do'koni", "content_alcohol"),
    ("HEINEKEN", "content_alcohol"),
    ("Сигареты Marlboro", "content_tobacco"),
    ("Elf Bar vape shop", "content_tobacco"),
    ("Кальянная Lounge", "content_tobacco"),
    ("1xBet stavkalar", "content_gambling"),
    ("Казино Рулетка", "content_gambling"),
    ("Закладки мефедрон", "content_narcotics"),
    ("Интим услуги 24/7", "content_indecent"),
    ("Qurol-yarog' do'koni", "content_weapons"),
    ("Фейерверки и салюты", "content_weapons"),
    ("Без операции! Гарантия излечения", "content_medicine"),
    ("Red Bull", "content_energy_drink"),
    ("iPhone 15 — 899 $", "content_foreign_currency"),
    ("Narxi 1200 USD", "content_foreign_currency"),
])
def test_scan_text_finds(text, code):
    assert code in [h["code"] for h in content.scan_text(text)]


@pytest.mark.parametrize("text", [
    "Oziq-ovqat mahsulotlari", "Dorixona", "Аптека", "Toshkent shahri", "Tikuv sexi", "Kiyim tikish",
    "Uzum Market", "Vinograd sharbati", "Coca-Cola", "Choyxona", "Kafe Milliy taomlar", "Narxi 120 000 so'm",
    "Bolalar kiyimlari", "Betonlar", "Shirinliklar", "Магазин Продукты", "Pivovarov", "Sigma",
])
def test_scan_text_no_false_positive(text):
    assert content.scan_text(text) == []


def test_billboard_with_alcohol_is_illegal():
    d = run([("billboard", (0, 0, 500, 300))], {500: [("Pivo Sarbast — yangi ta'm", 300)]},
            lat=41.33, lon=69.33)[0]
    codes = [f["code"] for f in d["findings"]]
    assert d["status"] == "illegal" and "content_alcohol" in codes
    f = next(f for f in d["findings"] if f["code"] == "content_alcohol")
    assert "38" in f["article"] and "pivo" in f["text"].lower()


def test_own_signboard_selling_tobacco_is_illegal():
    # O'z peshlavhasi pasportdan ozod, lekin tamaki reklamasi baribir taqiqlangan
    d = run([("shop name sign above entrance", (100, 100, 400, 160))],
            {300: [("Vape shop Elf Bar", 500)]})[0]
    assert d["status"] == "illegal" and "content_tobacco" in [f["code"] for f in d["findings"]]


def test_medicine_claim_is_warning_on_signboard():
    d = run([("shop name sign above entrance", (100, 100, 400, 160))],
            {300: [("Klinika — davolash kafolati", 500)]})[0]
    assert d["status"] == "warning" and "content_medicine" in [f["code"] for f in d["findings"]]


def test_image_only_hit_is_warning():
    # Rasm bo'yicha (CLIP) topilsa — faqat "tekshirish kerak"
    def fake(img, prompts):
        p = [0.0] * len(prompts)
        p[prompts.index(content.IMAGE_PROMPTS["alcohol"][0])] = 0.9
        p[-1] = 0.1
        return p

    content.set_image_classifier(fake)
    try:
        hits = content.scan(img=__import__("numpy").zeros((50, 50, 3), "uint8"), text="Yangi ta'm")
        assert [h["code"] for h in hits] == ["content_alcohol_img"] and hits[0]["severity"] == "warning"
        # matnda ham topilsa — takrorlanmaydi
        hits = content.scan(img=__import__("numpy").zeros((50, 50, 3), "uint8"), text="Pivo")
        assert [h["code"] for h in hits] == ["content_alcohol"]
    finally:
        content.set_image_classifier(None)


def test_dashboard_reason_text():
    d = run([("billboard", (0, 0, 500, 300))], {500: [("1xBet", 300)]}, lat=41.34, lon=69.34)[0]
    assert d["status"] == "illegal"
    assert any(f["code"] == "content_gambling" for f in d["findings"])
