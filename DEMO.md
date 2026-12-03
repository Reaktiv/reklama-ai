# Taqdimot demosi: ssenariy va zaxira reja

Slaydlar: https://claude.ai/artifact/HUDP5F4vqnQHiX1cAbWfEa (oxirgi slayd: ssenariyning qisqa varianti).

Ikki server: **jonli** (Victus, 8001-port, haqiqiy AI) va **zaxira** (8002-port, alohida `server/data-demo` papka,
kamera va AI siz, 6 holat oldindan tayyor). Zaxira jonli serverning ma'lumotlariga tegmaydi.

Jonli server: http://10.239.28.10:8001 (Victus'dagi 8000-port boshqa loyihaning Docker konteyneriga band, uni to'xtatmaymiz).
Jonli serverga demo.py ma'lumotlari ham yuklangan.

## Taqdimotdan 1 kun oldin

1. Victus'da jonli server ishlayotganini tekshiring: `http://10.239.28.10:8001` ochiladi, `/api/stats` javob beradi.
2. Zaxira serverni sinab ko'ring (jonli serverga tegmaydi):
   ```bash
   cd server && source .venv/bin/activate
   bash demo-zaxira.sh          # http://localhost:8002 — 6 kadr, 4 qoidabuzarlik
   ```
3. **Haqiqiy rasmlar tayyorlang.** YOLO-World chizilgan rasmlarni emas, haqiqiy fotolarni taniydi.
   Yaqin atrofdan 4–5 ta foto oling: o'zbekcha peshlavha, faqat ruscha/inglizcha peshlavha,
   yo'lakdagi shtender, ustundagi reklama, reklamali mashina. Har birini 8001-portdagi
   "Sinov: rasm yuklash" orqali bir marta sinang va **qaysi biri yaxshi ishlaganini** yozib qo'ying.
   Ishlagan rasmlarni `demo-rasmlar/haqiqiy/` papkasiga saqlang.
4. Slaydlarni PDF qilib yuklab oling (Share › Export) — internet bo'lmasa ham ochiladi.
5. Dashboard xaritasi internetdan yuklanadi (Leaflet). Internet bo'lmasa xarita o'rniga
   "Xarita yuklanmadi" yozuvi chiqadi, ro'yxat ishlayveradi — bu normal.

## Sahnada (2 daqiqa)

| Vaqt | Nima qilamiz | Nima deymiz |
|---|---|---|
| 0:00 | Qurilmani (yoki 3D modelni) ko'rsatamiz | "Magnit bilan istalgan mashina tomiga qo'yiladi" |
| 0:20 | Telefonda/noutbukda `:8001` dashboard | "Bu jonli server, Victus'da GPU bilan ishlayapti" |
| 0:30 | "Sinov: rasm yuklash" → oldindan sinalgan haqiqiy foto → "Tahlil qilish" | "AI obyektni topdi, yozuvni o'qidi, qonun bilan solishtirdi" |
| 0:50 | Natijadagi ramka, turkum, sabab va modda | "Faqat ruscha yozuv — Davlat tili haqidagi qonun 20-modda" |
| 1:10 | `:8002` zaxira dashboard: 6 holat | "Bitta zanjir 6 xil holatni ajratadi, o'zbekcha peshlavha esa reklama emas" |
| 1:40 | Qoidabuzarlikdagi "Dalil varaqasi" → "Tasdiqlash" | "Inspektor joyga borib tasdiqlaydi, jarimani tizim emas, inson soladi" |

Kamera jonli ulangan bo'lsa (Raspberry Pi): 0:30 qadamida mashina modelini yoki chop etilgan
peshlavha rasmini kamera oldiga qo'ying. Zalda GPS signal bo'lmaydi, shuning uchun klientni
qo'lda koordinata bilan ishga tushiring (`--require-gps` siz):
```bash
.venv/bin/python client.py --server http://10.239.28.10:8001 --camera-id pi-01 --lat 41.2990 --lon 69.2400
```

## Nima buzilsa, nima qilamiz

| Muammo | Zaxira |
|---|---|
| Kamera yoki Raspberry Pi ishlamadi | 0:30 qadamini oldindan sinalgan foto bilan qiling (yuqorida) |
| AI haqiqiy fotoda hech narsa topmadi | Darhol `:8002` zaxira demoga o'ting (6 holat oldindan tayyor) |
| Victus tarmog'i / Wi-Fi yo'q | Zaxira serverni taqdimot noutbukining o'zida ishga tushiring: `bash demo-zaxira.sh`, `http://localhost:8002` |
| Server umuman ishlamadi | Slaydlardagi "Jonli demo" va "Inspektor uchun" slaydlari — ular serverning haqiqiy natijasi |
| Internet yo'q, slaydlar ochilmadi | Oldindan yuklab olingan PDF |

## Fayllar

- `server/demo-zaxira.sh` — zaxira server (8002-port, `data-demo` papka, kamera va AI siz)
- `server/demo.py` — 6 ta holat: o'zbekcha peshlavha, faqat ruscha peshlavha, pasportsiz ustun,
  yo'lakdagi shtender, pasportsiz reklamali mashina, ruxsatnomali bilbord
- `demo-rasmlar/` — demo.py chizgan va server belgilagan 6 ta kadr (slaydlardagi rasm shulardan)
