# O'z modelimizni o'qitish: rasm yig'ish va belgilash

## 1. Rasmlar: ikki xil papka

| Papka (Documents\Hakaton\) | Nima uchun | Nechta |
|---|---|---|
| `test-rasmlar\` | Faqat tekshirish uchun. O'qitishga **qo'shilmaydi** | 30–50 |
| `oqitish-rasmlar\` | Model shulardan o'rganadi | 200–300 |

Bir rasm ikkala papkada bo'lmasin, aks holda natija yolg'on yaxshi chiqadi.
`oqitish-rasmlar` ichida papkalarga bo'lish shart emas. Suratga olish qoidalari qo'llanma sahifasida.
Har turdan taxminan teng sonda bo'lsin (har biridan 40–50 ta), yana 20–30 ta **reklamasiz** ko'cha rasmi qo'shing
(yo'l belgilari, deraza, oddiy mashina). Model ulardan "bu reklama emas" deyishni o'rganadi.

## 2. Avto-belgilash (men qilaman)

Rasmlar tayyor bo'lgach, men ularni serverdagi hozirgi AI dan o'tkazaman. U har rasmga ramkalarni o'zi chizadi.
Natija: `Documents\Hakaton\oqitish-belgilangan.zip`. Sizga faqat xatolarni tuzatish qoladi.

## 3. Roboflow'da tuzatish (siz)

1. roboflow.com da bepul akkaunt oching, **New Project → Object Detection**, nomi `reklama`.
2. **Upload** ga zip ichidagi papkani (images, labels, data.yaml) to'liq tashlang. Ramkalar bilan birga yuklanadi.
3. Har bir rasmni ochib tekshiring (bir rasmga taxminan 1 daqiqa):
   - noto'g'ri ramkani o'chiring;
   - turini noto'g'ri yozganini to'g'rilang;
   - topilmagan reklamani o'zingiz chizing.
4. **Generate → New Version**: Train/Valid/Test = 80/10/10, Resize 640, Augmentation qo'shmang (o'qitishda o'zim qo'shaman).
5. **Export → Format: YOLOv8 → Download zip**. Zipni `Documents\Hakaton\` ga saqlang va menga yozing.

Bir necha kishi bo'lsangiz, Roboflow'da jamoadoshlarni qo'shib, rasmlarni bo'lib olsangiz bo'ladi.

## 4. Sinflar va ramka chizish qoidalari

Sinf nomlarini aynan shunday qoldiring, server ularni shu nom bilan taniydi.

| Sinf | Nima | Ramka qayergacha |
|---|---|---|
| `own_signboard` | Do'kon nomi, kirish ustidagi peshlavha | Faqat yozuvli taxta |
| `a_frame` | Yo'lakdagi shtender (A-taxta) | Butun stend, oyoqlari bilan |
| `sign_on_pole` | Ustun yoki daraxtga osilgan banner/plakat | Faqat banner, ustunsiz |
| `billboard` | Oyoqdagi katta shit, LED ekran, tom ustidagi reklama | Faqat shit, oyog'isiz |
| `vehicle_ad` | Reklamasi bor mashina, avtobus, furgon | **Butun mashina** (raqamni o'qish uchun) |
| `banner` | Devordagi mato yoki plakat reklama, yo'l ustidagi banner | Faqat banner |

Umumiy qoidalar:
- Ramka obyektga zich tegsin, ortiqcha bo'sh joy qoldirmang.
- Yarmidan ko'pi to'silgan yoki juda kichik (kadrning 1/50 qismidan kichik) reklamani belgilamang.
- Bir xil peshlavhalar qatori bo'lsa, har birini alohida belgilang.
- Reklamasiz mashinani belgilamang.

## 5. O'qitish va jonliga qo'yish (men qilaman)

Victus GPU sida 1–2 soat o'qitiladi (`tools/train.py`), so'ng `test-rasmlar` da hozirgi AI bilan solishtiriladi.
Yaxshiroq chiqsa, jonli serverga qo'yaman. Yomonroq chiqsa, hozirgisi qoladi.
