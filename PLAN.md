# Loyiha rejasi: noqonuniy tashqi reklamani aniqlovchi AI

*Yangilandi: 2026-12-02 (avtobus va 4 kamerali qurilma qo'shildi). Raqamlar va manbalar: `research/manbalar-va-keyslar.md` (raqamlar o'zgartirilmasdan olingan).*

**Yo'nalish:** hakatonning "04 · AI for Advertising Compliance" yo'nalishi (reklama qonunchiligiga rioya etilishini
monitoring qilish). Rasmiy challenge AI-17 onlayn "aldamchi reklama"ga qaratilgan, bizniki esa ko'chadagi tashqi
reklama. Arizada yo'nalish 04 yoki "Free Track" deb ko'rsatish kerak — tashkilotchilardan so'rab oling.

---

## 1. Muammo (real raqamlar)

| # | Keys | Manba |
|---|---|---|
| P1 | Toshkentni atigi **4 ta inspektor** nazorat qiladi; VMQ 104 har bir konstruksiyani kamida 6 oyda bir tekshirishni talab qiladi | gazeta.uz, 14.11.2024 |
| P2 | Toshkentda 2022-yilda **11 000** konstruksiyadan atigi **857** tasi yangi pasport va dizayn-kodga mos | gazeta.uz, 14.11.2024 |
| P3 | 2023-yil: **9 435** tekshiruv, 35% da buzilish (17% grammatik xato, **16% faqat chet tilida**) | spot.uz, 28.10.2023 |
| P4 | Avtomobil reklamasi: 3 haftada **470** mashina tekshirildi, **390** tasida pasport yo'q | spot.uz, 13.11.2025 |
| P5 | Reydlarda sof axborot yozuvlari ("Dorixona") ham olib tashlangan, bir biznes yopilgan | spot.uz, 13.03.2026 |
| P6 | **13.10.2026** VMQ qarori: o'z binosidagi nom/faoliyat turi yozuvi reklama emas; fasaddan tashqaridagi ustun va shtender — reklama | gazeta.uz, 16.10.2026 |
| P7 | Buxoro: 10 korxonaga **187,0 mln so'm** moliyaviy sanksiya; jarimalar **MJtK 178-1** (3–5 / 5–7 / 7–15 BHM) | gov.uz/buxoro, 14.03.2025 |

## 2. Muammo → funksiya → holat

| Muammo | Funksiya | Kodda | Holat |
|---|---|---|---|
| P1 odam yetishmaydi | Mashina tomidagi kamera + GPS, har 15 m da kadr; inspektor tayyor ro'yxat bilan ishlaydi | `hardware/raspberry/client.py`, dashboard | ✅ tayyor |
| P1 odam yetishmaydi (masshtab) | **4 kamerali qurilma (old, orqa, chap, o'ng = 360°)** mashina va **shahar avtobuslari** tomida; avtobus har kuni marshrutni aylanadi, qo'shimcha yurish xarajati yo'q | `client.py` hozir 1 kamera o'qiydi | ❌ 4 kamerali klient va korpus kerak |
| P2 pasportsiz konstruksiyalar | QR pasport + 40 m reyestr + reklamasiz hudud (+50 m bufer); shaharning "qonuniy / noqonuniy" xaritasi | `legality.check_placement` | ✅ tayyor |
| P3 chet tilidagi yozuv | OCR (Tesseract/EasyOCR) + so'z darajasida til aniqlash (o'zbek lotin/kirill, rus, ingliz), tovar belgilari istisno, "faqat chet tilida" va "> 40%" qoidalari | `ocr.py`, `legality.check_language` | ✅ kod tayyor · ⚠ haqiqiy rasmlarda sinash kerak |
| P4 pasportsiz reklamali mashina | Reklama mashina ichida bo'lsa — davlat raqamini o'qish → transport reyestri; takrorlar raqam bo'yicha | `detector.categorize`, `ocr.find_plate` | ✅ kod tayyor · ⚠ raqam OCR haqiqiy rasmda sinalmagan |
| P5 + P6 bekorga jarima | O'z binosidagi peshlavha → `exempt`; ustun/shtender/fasaddan tashqari → reklama; peshlavhada aksiya/narx → "tekshirish kerak" | `rules.py`, `legality.evaluate` | ✅ tayyor |
| P7 isbot | Dalil varaqasi: rasm, koordinata, vaqt, necha marta ko'rilgan, buzilgan modda; chop etish/PDF | `/violations/{id}/report` | ✅ tayyor |
| Inson nazorati | Har bir ish "Tasdiqlash / Xato / Olib tashlandi"; "Xato" belgilari keyin modelni o'qitishga ketadi | dashboard | ✅ tayyor (o'qitish zanjiri ❌) |

## 2a. Avtobus va 4 kamera (2026-12-02 g'oya)

- **Qurilma:** Raspberry Pi 4 + 4 ta USB kamera (old/orqa/chap/o'ng) + GPS + 4G. Pi 4 da 4 ta USB port bor, GPS va modem ham USB, shuning uchun **quvvatli USB hub** kerak.
  Kamera nomi kadr bilan yuboriladi (`camera_id` = `pi-01-old`, `pi-01-chap` ...), server o'zgarmaydi.
- **Klient:** `client.py` ni bir nechta `--source` qabul qiladigan qilish (har kameraga alohida sahna-o'zgarish va xiralik filtri, bitta GPS). Pi 4 da 4 ta oqim: 640–1280 px, kadrni faqat o'zgarganda yuborish.
- **Avtobusda o'rnatish:** tom yoki old/orqa oyna ichida; quvvat avtobusning 24 V tarmog'idan (24→5 V DC-DC, kamida 5 A). Avtobus parki bilan kelishuv kerak.
- **Korpus:** 4 tomonga oyna, alohida thread'da (3D model).
- **Server tomoni:** kamera yo'nalishi (`heading`) bo'yicha reklama koordinatasini aniqroq hisoblash (chap/o'ng ko'cha tomoni).

### Analoglar (taqdimotdagi "Analoglar" slaydi)

| Kim | Kamera | Nima qiladi | Manba |
|---|---|---|---|
| Gonkong, EMSD / Qurilish departamenti | patrul mashinasida | peshlavhalarni topish va xavflilarini aniqlash, 8 oylik sinov | inno.emsd.gov.hk/en/it-wish-list/index_id_672.html (2024) |
| Pusan, Koreya (NIA) | mashinada 4 kanalli CCTV | noqonuniy bannerlarni topish, dashboard | apolitical.co case study, 2024 |
| Varanasi, Hindiston | elektromobilda 360° kamera + dron | ruxsatsiz reklama shitlari, avtomatik ogohlantirish | thelogicalindian.com, 06.09.2025 |
| NtechLab, Rossiya | jamoat transporti + shahar kameralari | noqonuniy reklama va graffiti, pilot | tech.az, 26.03.2026; www1.ru, 25.03.2026 |

**Bizning farq:** davlat tili OCR (o'zbek/rus/ingliz), QR pasport + reyestr, O'zbekiston qoidalari (13.10.2026 qarori, MJtK 178-1), arzon qurilma.

## 3. Eng katta xavflar

1. **AI aniqligi.** YOLO-World datasetsiz ishlaydi, lekin "o'z peshlavhasi" va "alohida ustun"ni adashtirishi mumkin.
   Yechim: 300–500 ta Toshkent rasmini belgilab, YOLO ni o'qitish (4-bosqich). Bu loyihaning eng muhim ishi.
2. **OCR.** Harakatdagi mashinadan, kechasi, qiya burchakdan yozuv yomon o'qiladi. Yechim: 1080p kamera,
   faqat tiniq kadrlar (`--blur`), bitta joydan bir nechta kadr — eng ishonchlisi.
3. **Reyestr.** Hokimiyat pasportlar ro'yxatini koordinatasi bilan bermasa, demo sun'iy reyestr bilan bo'ladi.
   Hakamlarga buni ochiq aytamiz va "Tashqi reklama" elektron tizimi bilan integratsiyani keyingi qadam deb ko'rsatamiz.
4. **Huquqiy ehtiyotkorlik.** Tizim "noqonuniy" emas, "qoidabuzarlik ehtimoli" deydi; jarimani inspektor rasmiylashtiradi.
   Yuz va davlat raqamlari faqat transport reklamasi uchun saqlanadi.

## 4. Hakaton kunlari bo'yicha reja (rasmiy dastur asosida)

Joy: Inha universiteti, Toshkent. Dastur: 2–4 dekabr 2026 (Raqobat qo'mitasi, "AI Competition & Consumer Protection Challenge").

### 2-dekabr, chorshanba (1-kun, bugun)

| Vaqt | Dastur | Bizning ish |
|---|---|---|
| 13:00–14:00 | Tushlik | Qurilmani tekshirish: `client.py --check --gps auto` |
| 14:00–17:00 | Mentorlik sessiyasi № 1 | Mentorga 1 daqiqada g'oya + savol: "reyestr ma'lumotini qayerdan olish mumkin?", "13.10.2026 qarori bo'yicha peshlavhani to'g'ri talqin qildikmi?" |
| 17:00–20:00 | Ishlab chiqish | Universitet atrofidan 15–20 ta haqiqiy foto (peshlavha, ruscha yozuv, shtender, reklamali mashina) → jonli serverda sinash, ishlaganlarini `demo-rasmlar/haqiqiy/` ga saqlash. Til tekshiruvi va raqam o'qishning natijasini yozib olish (aniqlik jadvali) |
| kechqurun | — | Slaydlarni 5 daqiqaga qisqartirish, demo videosini yozib olish (zaxira) |

### 3-dekabr, payshanba (2-kun, asosiy kun)

| Vaqt | Dastur | Bizning ish |
|---|---|---|
| 08:00–09:00 | Ro'yxatdan o'tish | Server (8001) va zaxira (8002) ishga tushiriladi, qurilma quvvatga ulanadi |
| 09:00–11:00 | Ishlab chiqish + **oraliq nazorat (3 daqiqa)** | Kuratorga 3 daqiqalik holat: muammo raqamlari → qurilma → jonli dashboard. Qolgan vaqt: faqat xatolarni tuzatish, yangi funksiya yo'q |
| 11:00–13:00 | Mentorlik sessiyasi № 2 | Taqdimotni mentor oldida bir marta to'liq o'tkazish (5 daqiqa + savollar), izohlarni kiritish |
| 13:00–14:00 | Tushlik | Taqdimotni PDF qilib eksport qilish |
| **14:00–15:00** | **Kodni muzlatish: taqdimot yuklanadi, tartib raqami olinadi** | Shu vaqtdan keyin kodga tegmaymiz. PDF + zaxira video fleshkada |
| 15:00–18:00 | **Yarim final: 5 daqiqa taqdimot + 3 daqiqa savol-javob** | Ssenariy: `DEMO.md`. Jonli demo 2 daqiqadan oshmasin |
| 19:00–20:00 | Hakamlar 8 finalchini e'lon qiladi | — |

### 4-dekabr, juma (finalga chiqsak)

| Vaqt | Dastur | Bizning ish |
|---|---|---|
| 09:00–11:00 | Final (Demo Day): **7 daqiqa taqdimot + 5 daqiqa savol-javob** | 5 daqiqalik versiyaga 2 daqiqa qo'shiladi: avtobusdagi 4 kamera va analoglar, iqtisodiy samara |
| 14:00–16:00 | Taqdirlash | — |

**Asosiy qoida:** 3-dekabr 11:00 dan keyin yangi funksiya qo'shilmaydi. Hammasi ishlamasa — `demo-zaxira.sh` (8002) va video.

## 5. Taqdimotda ko'rsatiladigan o'lchovlar

- Bitta mashina bir kunda nechta ko'chani qamraydi (km va konstruksiyalar soni) — 4 inspektor bilan solishtirish.
- Turkumlar bo'yicha aniqlik: o'z peshlavhasini qanchalik to'g'ri ajratadi (P5 — biznesni himoya qilish).
- Til: o'qilgan yozuvlardan nechtasi "faqat chet tilida" (2023-yildagi 16% bilan solishtirish).

## 6. Keyingi qadamlar (hakatondan keyin)

- "Tashqi reklama" elektron reyestri va my.gov.uz bilan integratsiya (QR → pasport avtomatik).
- Toshkent dizayn-kodi masofalari (chorraha, svetofor) — OpenStreetMap bilan.
- Telegram orqali inspektor va tadbirkorga ogohlantirish.
- Yuz va begona raqamlarni xiralashtirish (shaxsiy ma'lumotlar).
