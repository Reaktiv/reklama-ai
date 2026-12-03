**Nutq, taxminan 5 daqiqa (yarim final).** Sahifani o'ng strelka bilan varaqlaysiz. Qavs ichida: ekranda nima qilasiz.

**1/11 · Kirish (20 s)**
Assalomu alaykum. Biz ikki kishimiz: Itolmasov O'lmasjon, software muhandis, va Axmedov Xojiakbar, hardware va software muhandis. Loyihamiz ko'chadagi noqonuniy reklamani sun'iy intellekt yordamida topadi. Qisqasi: avtobus tomidagi 4 ta kamera shaharni aylanadi, server reklamani topib qonun bilan solishtiradi, inspektor esa tayyor dalil oladi.

**2/11 · Muammo (35 s)**
Muammoni raqamlar ko'rsatadi. 2022-yilda Toshkentdagi 11 000 ta konstruksiyadan faqat 857 tasi talabga mos edi: ekrandagi har bir katak 100 ta konstruksiya. 2023-yilda 9 435 ta tekshiruvning 16 foizida yozuv faqat chet tilida bo'lgan. 2025-yilda tekshirilgan 470 ta reklamali mashinaning 390 tasida pasport yo'q edi. Bularning hammasini butun Toshkentda 4 ta inspektor kuzatadi. Natijada reydlar o'tkaziladi: bir kunda 1 600 dan ortiq obyekt olib tashlangan, qonuniy yozuvlar ham olingan. Muammo shundaki, inspektorlar kam va ularda aniq ro'yxat yo'q.

**3/11 · Yechim (25 s)** (har bir bekatni bosing)
Yechimimiz 4 qadamdan iborat. Birinchi qadam qurilma: transport tomida 4 kamera, GPS va 4G. Ikkinchi qadamda AI kadrdagi reklamani topadi va matnini o'qiydi. Uchinchi qadam qonun: server reklamani ruxsatnomalar reyestri, QR kod va qonun moddalari bilan solishtiradi. To'rtinchi qadamda inspektor xaritada dalil varaqasini ko'radi va oxirgi qarorni o'zi qabul qiladi.

**4/11 · Simulyator (45 s)** (2-rasmni bosing)
Bu do'kon peshlavhasi. AI uni o'z binosidagi peshlavha deb aniqladi, OCR esa yozuvni o'qidi: "Магазин Продукты", rus tilida. 13.10.2026 dagi Vazirlar Mahkamasi qaroriga ko'ra bunday peshlavhaga pasport kerak emas, lekin yozuv davlat tilida bo'lishi shart. Shuning uchun tizim qoidabuzarlik deydi va moddani ko'rsatadi.
(4-rasmni bosing) Yo'lakdagi shtenderda tizim birdaniga 3 ta buzilish topdi: bu tur Toshkentda taqiqlangan, ruxsatnomasi yo'q, yozuvi faqat inglizcha.
(6-rasmni bosing) Bu bilbordning 40 metr ichida amaldagi ruxsatnomasi bor, demak u qonuniy. Ya'ni tizim har qanday reklamani emas, faqat qoidabuzarini belgilaydi.

**5/11 · AI (45 s)**
736 ta haqiqiy Toshkent rasmini o'zimiz belgiladik, ustiga 300 ta sun'iy rasm qo'shdik. Ikki model birga ishlaydi: YOLO-World va o'zimiz o'qitgan YOLOv8. Keyin CLIP har bir topilmani qayta tekshiradi, reklama esa 2 ta kadrda ko'rinsagina hisobga olinadi. Natijani ochiq aytaman: validatsiyada mAP50 0.76. Model hech ko'rmagan 58 ta ko'cha rasmida esa F1 0.46: tizim reklamalarning taxminan 52 foizini topadi, topganlarining 41 foizi to'g'ri chiqadi. Shu sababli tizim jarima solmaydi, har bir topilmani inspektor tasdiqlaydi. Qurilma kamerasidan 100–200 ta rasm qo'shsak, F1 0.55–0.60 ga chiqadi deb kutyapmiz, bu bizning bahomiz. Bitta kadr 0.4 dan 1 soniyagacha tahlil qilinadi.

**6/11 · Qonun (20 s)** (bo'limlarni bosing)
Qoidalar 5 guruhga bo'lingan: joylashtirish, davlat tili, transport, peshlavha va taqiqlangan kontent, masalan alkogol, tamaki va qimor reklamasi. Ularni 74 ta avtomatik test tekshiradi. Eng muhimi, tizim o'zi hech qachon jarima solmaydi, u faqat dalil tayyorlaydi.

**7/11 · Qurilma (30 s)** (Avtobusda / Mashinada tugmasi)
Qurilma ichida Raspberry Pi 4, to'rt tomonga qaragan 4 ta USB kamera, NEO-6M GPS va 4G modem bor. Internet uzilsa, kadrlar navbatda saqlanib turadi. Korpus foamiksdan qilingan, u GPS va 4G signalini to'smaydi. Avtobusda 24 voltdan, mashinada 12 voltdan ishlaydi. Bugungi holat: Pi o'rnatilgan, 2 ta kamera kadr beryapti, GPS va serverga yuborish sinovdan o'tkazilyapti.

**8/11 · 3D simulyatsiya (30 s)** ("Faqat old kamera" ni bosing, keyin "4 kamera" ga qaytaring)
Buni 3D simulyatsiyada ko'rsatamiz. Avtobus ko'chadan o'tadi va har 15 metrda 4 ta kamera bir vaqtda suratga oladi. Kadr GPS bilan serverga ketadi, server esa reklamani yashil yoki qizil belgi bilan belgilaydi. Endi faqat old kamerani qoldiramiz: teskari qaragan bilbordlar va yondagi peshlavhalar o'tkazib yuborila boshlaydi. Shuning uchun bizda 4 ta kamera bor. Avtobus har kuni shu marshrutdan o'tadi, alohida mashina va haydovchi kerak emas.

**9/11 · Analoglar (15 s)** (vaqt qisqa bo'lsa, o'tkazib yuboring)
Bu g'oya dunyoda sinalgan: Gonkongda, Koreyaning Pusan shahrida, Hindistonning Varanasi shahrida va Rossiyada NtechLab'da. Lekin ularning hech biri O'zbekiston qonunini bilmaydi. Bizning tizim har bir qarorni modda bilan tushuntiradi.

**10/11 · Biznes (35 s)** (slayderni suring)
Bitta qurilma 175 dollar turadi: Raspberry Pi 100, kameralar 50, 4G modem 15, GPS 5, korpus 5 dollar. Butun tahlil bitta GPU serverda bajariladi. Byudjetga foydasi: anhor.uz ma'lumotiga ko'ra 3 082 ta ruxsatsiz obyekt bor. Ularning 20 foizi legallashsa, har biri uchun 370 800 so'mdan pasport yig'imi to'lanadi, jami 228 412 800 so'm. Bu bizning hisobimiz. Mijozlarimiz hokimlik va Raqobat qo'mitasi bo'lib, ular oylik obuna asosida ishlaydi. Avtobus parklari esa hamkorimiz bo'ladi.

**11/11 · So'rov (20 s)**
So'rovimiz: 1 tuman, 1 avtobus marshruti va 1 oylik pilot. Bizga tuman hokimligi bilan hamkorlik, reklama pasportlari reyestri va bitta avtobus kerak. Evaziga tumanning to'liq reklama xaritasini va har bir holat uchun dalil varaqasini beramiz. E'tiboringiz uchun rahmat, savollaringizga javob beramiz.

---

**Savol-javobga tayyorgarlik (3 daqiqa)**
- *"41 foiz aniqlik kam emasmi?"* Tizim jarima solmaydi, faqat ro'yxat tayyorlaydi va har bir topilmani inspektor tasdiqlaydi. Hozir inspektorda umuman ro'yxat yo'q. Qurilma kamerasidan rasmlar yig'ilgani sari model yaxshilanadi.
- *"Reyestrni qayerdan olasiz?"* Pilotda hokimlikdan reklama pasportlarini koordinatasi bilan so'raymiz. Hozircha demo reyestr bilan ishlayapmiz. Bundan tashqari reklamadagi QR kod ham tekshiriladi.
- *"GPS xato ko'rsatsa-chi?"* Ruxsatnoma 40 metr radiusda qidiriladi, reklamasiz hududlar esa 50 metr bufer bilan tekshiriladi.
- *"Nega aynan avtobus?"* Avtobus har kuni bir xil marshrutda yuradi, shuning uchun qo'shimcha haydovchi va yoqilg'i kerak emas, xarita esa har kuni yangilanib boradi.
- *"Obuna qancha turadi?"* Narxni pilotdan keyin belgilaymiz. Qurilma tannarxi 175 dollar.

---

**Software bo'yicha qo'shimcha savollar**
- *"Nega ikki model, bittasi yetmaydimi?"* YOLO-World matn bo'yicha istalgan turdagi obyektni topa oladi, lekin Toshkent ko'chalarini bilmaydi. YOLOv8 esa aynan Toshkent rasmlarida o'qitilgan. Ikkalasini birga ishlatganda natija har biridan alohida yaxshiroq chiqdi, jonli tizim shunday ishlayapti.
- *"CLIP nima qiladi?"* Har bir topilgan ramkani kesib olib, "bu haqiqatan reklamami" deb qayta tekshiradi. Bu yolg'on topilmalarni kamaytiradi. Har bir tur uchun alohida ishonch chegarasi qo'yilgan.
- *"2 kadr tasdig'i nima?"* Reklama ketma-ket 2 ta kadrda ko'ringandagina hisobga olinadi. Soya yoki o'tib ketayotgan mashina kabi bir martalik xatolar shu bilan chiqib ketadi.
- *"Tilni qanday aniqlaysiz?"* EasyOCR matnni GPU'da o'qiydi. Har bir so'z o'zbek (lotin yoki kirill), rus yoki ingliz tiliga ajratiladi. Agar o'zbekcha matn umuman bo'lmasa, davlat tili talabi buzilgan hisoblanadi.
- *"Mashina raqamini qanday o'qiysiz?"* OCR natijasidan O'zbekiston raqami shakli bo'yicha ajratib olinadi ("01 A 123 BC" yoki "01 123 ABC"). Keyin bu raqam transport reklamasi reyestridan qidiriladi.
- *"Bitta reklama har kuni qayta yozilmaydimi?"* Yo'q. 25 metr ichida 24 soat davomida topilgan bir xil qoidabuzarlik bitta yozuvga birlashtiriladi, faqat "necha marta ko'rildi" soni oshadi. Mashinadagi reklama esa davlat raqami bo'yicha birlashtiriladi.
- *"Inspektor nima qiladi?"* Har bir holat dashboardda to'rt holatdan birida turadi: yangi, tasdiqlangan, rad etilgan, olib tashlangan. Dalil varaqasida rasm, koordinata, vaqt va modda bor, unda "inspektor joyida tekshirishi shart" degan eslatma ham yozilgan.
- *"Qonun o'zgarsa-chi?"* Qoidalar koddan alohida faylda saqlanadi, har bir raqamning yonida manbasi yozilgan. Qoidalarni 74 ta avtomatik test tekshiradi. 13.10.2026 dagi qaror ham tizimga shu yo'l bilan qo'shilgan.
- *"Alkogol yoki qimor reklamasini qanday topasiz?"* OCR matni o'zbek, rus va ingliz tilidagi kalit so'zlar va brendlar ro'yxati bilan solishtiriladi. Rasm bo'yicha CLIP ham tekshiradi, lekin faqat rasmga asoslangan topilma "ogohlantirish" sifatida chiqadi, qoidabuzarlik deb belgilanmaydi.
- *"Soxta kadr yuborib bo'lmaydimi?"* Har bir kadr API kalit bilan qabul qilinadi. Hakatonda hamma qurilmada bitta kalit. Pilotda har qurilmaga alohida kalit va HTTPS qo'yamiz (reja).
- *"Kadrga tushgan odamlarning yuzlari-chi?"* Ochig'ini aytsak, yuzlarni xiralashtirish hali qilinmagan. Pilotdan oldin serverda yuz va raqamlarni xiralashtirishni qo'shamiz, faqat transport reklamasini tekshirish uchun kerak bo'lgan raqam qoladi (reja).

**Hardware va software bog'liqligi bo'yicha savollar**
- *"Nega AI qurilmaning o'zida emas?"* Pi 4 (1 GB) da YOLO, OCR va CLIP birga juda sekin ishlaydi. Shuning uchun Pi faqat kadr oladi, saralaydi va yuboradi, og'ir hisob-kitob esa GPU serverda bajariladi (bir kadrga 0.4–1 s). Kelajakda kichik modelni qurilmaga o'tkazish mumkin (reja).
- *"Qurilma qaysi kadrlarni yuboradi?"* 1280×720 o'lchamli JPEG yuboriladi. Xira kadrlar tashlab yuboriladi, sahna o'zgarmasa kadr yuborilmaydi. 15 metr yurilganda kadr albatta yuboriladi, ikki kadr orasida kamida 2 soniya bo'ladi.
- *"Internet uzilsa-chi?"* Kadr GPS koordinatasi va kamera nomi bilan qurilmadagi navbatga yoziladi. Aloqa tiklanganda navbatdagi kadrlar 5 tadan yuboriladi. Dastur qurilma yoqilishi bilan o'zi ishga tushadi va xato bo'lsa o'zi qayta ishga tushadi.
- *"4G trafik qimmat emasmi?"* Bizning hisobimizcha, to'liq kun 4–8 GB kadr beradi. Real vaqt shart emas, chunki inspektorga kunlik xarita yetadi. Shuning uchun kadrlar kun davomida qurilmada yig'iladi va kechqurun depoda Wi-Fi orqali yuklanadi. 4G esa zaxira bo'lib qoladi (reja, navbat mexanizmi buni hozir ham qo'llaydi).
- *"GPS koordinatasi reklamaniki emas-ku?"* To'g'ri, bu avtobusning koordinatasi. Shuning uchun ruxsatnoma 40 metr radiusda qidiriladi va takrorlar 25 metr ichida birlashtiriladi. GPS 10 soniya davomida yangi koordinata bermasa, "fix yo'q" deb hisoblanadi. Mashina rejimida bunday kadr umuman yuborilmaydi.
- *"4 kamera qanday farqlanadi?"* Har bir kamera USB porti bo'yicha nomlanadi (old, orqa, chap, o'ng). Server kamera nomini ham oladi, shuning uchun qaysi kamera topgani ma'lum bo'ladi.
- *"Pi 1 GB 4 kameraga yetadimi?"* Prototipda 2 ta kamera ishlayapti. Kadr faqat kerak bo'lganda olinadi, shuning uchun protsessor kam yuklanadi. 4 kamera quvvatli USB hub orqali ulanadi. Ochig'ini aytsak, 1 GB da 4 kamerani hali sinamaganmiz.
- *"Quvvat qayerdan olinadi?"* Avtobusda 24 V, mashinada 12 V. Ichkaridagi 8–36 V dan 5 V 5 A ga pasaytirgich ikkala holatda ham ishlaydi. Qurilma o't oldirish kalitidan keyin 3 A saqlagich orqali ulanadi.
- *"Avtobus silkinsa-chi?"* Xira kadrlar avtomatik tashlab yuboriladi. Kameralar korpus ichidagi tokchalarga mahkamlangan.
- *"Nega Raspberry Pi, ESP32 emas?"* ESP32-CAM faqat bitta kamera bilan ishlaydi va sekin. Pi esa 4 ta USB kamera, GPS, 4G va oflayn navbatni bir vaqtda ko'taradi. Server ESP32 uchun ham alohida kirish nuqtasiga ega.
