# Raspberry Pi + GPS modul + USB web kamera(lar)

> **Prototip: Pi 4 Model B (1 GB) + 2 ta USB kamera + GY-NEO6MV2 GPS + 12V cooler.**
> Eng tez yo'l — pastdagi "0" bo'limi. Qolgan bo'limlar batafsil ma'lumot.

## 0. Tez yo'riqnoma (UI siz, 2 kamera)

**A. OS yozish (Windows kompyuterda, 10 daqiqa)**
1. Raspberry Pi Imager'ni oching → *Device*: Raspberry Pi 4 → *OS*: Raspberry Pi OS (other) → **Raspberry Pi OS Lite (64-bit)** → SD karta.
2. *Edit settings* (yoki "OS customisation"):
   - hostname: `reklama-pi`
   - username / parol: masalan `pi` / o'zingizniki
   - Wi-Fi: **Victus ulangan tarmoq** (Windows hotspot) nomi va paroli, mamlakat: `UZ`
   - *Services* → **Enable SSH** (parol bilan)
3. Yozing, SD kartani Pi ga qo'ying, quvvat bering. 1–2 daqiqada Wi-Fi ga ulanadi.

**B. Ulanish va dastur o'rnatish**
```powershell
# Windows PowerShell'da, reklama-ai papkasi turgan joydan:
ssh pi@reklama-pi.local                     # ishlamasa: Windows hotspot sozlamasida Pi IP sini ko'ring
scp -r reklama-ai pi@reklama-pi.local:~/    # loyihani Pi ga ko'chirish
```
```bash
# Pi ichida (ssh orqali):
cd ~/reklama-ai/hardware/raspberry
sudo nohup bash setup.sh > setup.log 2>&1 &   # SSH uzilsa ham davom etadi
tail -f setup.log                              # "TAYYOR" chiqquncha kuting
sudo reboot
```

**C. Tekshirish (serverga hech narsa yubormaydi)**
```bash
cd ~/reklama-ai/hardware/raspberry
.venv/bin/python client.py --list-cams                                  # 2 ta kamera ko'rinishi kerak
.venv/bin/python client.py --check --cams old=auto,orqa=auto --gps auto # check_old.jpg, check_orqa.jpg saqlanadi
```
Qaysi kamera "old", qaysi "orqa" ekani **USB port** bo'yicha aniqlanadi (`--list-cams` tartibida 1-chisi = old).
Almashib qolsa kameralarni USB portlarda almashtiring yoki `--cams old=auto,orqa=auto` o'rniga `--cams orqa=auto,old=auto` yozing.

**D. Serverga ulash (Victus, port 8001)**
```bash
.venv/bin/python client.py --server http://192.168.137.82:8001 --camera-id pi-01 \
    --cams old=auto,orqa=auto --gps auto --lat 41.3111 --lon 69.2797
```
Ekranda `pi-01-old ...` va `pi-01-orqa ...` qatorlari chiqadi, dashboardda ikkala kamera alohida ko'rinadi.
`--lat/--lon` — xonada GPS signal bo'lmaganda ishlatiladigan zaxira koordinata. Ko'chada `--require-gps` qo'shing.

**E. Avtomatik ishga tushish:** 6-bo'lim (`setup.sh` service faylidagi foydalanuvchi nomini allaqachon moslagan).

**1 GB RAM uchun nima qilingan:** UI yo'q (Lite OS), kameralar `MJPG` formatda 10 FPS da ochiladi va kadr faqat
yuborish paytida ochiladi (dekodlanadi). AI serverda (Victus) ishlaydi, Pi faqat rasm yuboradi — taxminan 150–250 MB RAM yetadi.

**Quvvat va ulash:**
| Qism | Qayerga | Izoh |
|---|---|---|
| USB kamera 1 (old) | ko'k USB 3.0 port | |
| USB kamera 2 (orqa) | ikkinchi ko'k USB 3.0 port | ikkalasi bir portga hub orqali emas |
| GY-NEO6MV2 | VCC→Pin 1 (3.3V), GND→Pin 6, TX→Pin 10, RX→Pin 8 | 2-bo'limdagi rasm |
| Pi quvvati | USB-C, **5V 3A** (rasmiy adapter) | 2 kamera bilan kuchsiz adapter → kamera uziladi |
| 12V cooler | **12V manbaga** (adapter yoki mashina 12V) | Pi pinlari faqat 5V beradi: 12V cooler 5V da juda sekin aylanadi yoki umuman aylanmaydi |

12V cooler variantlari: (a) prototip stolda — Pin 4 (5V) + Pin 6 (GND) ga ulab sinab ko'ring, aylansa yetarli;
(b) mashinada — avtomobil 12V dan to'g'ridan-to'g'ri cooler, Pi ga esa 12V→5V 3A (buck) konverter;
(c) eng oson — 5V 30×30/40×40 mm Pi cooler.

**Kamera muammolari:**
| Muammo | Yechim |
|---|---|
| `--list-cams` da 1 ta kamera | kabel/portni almashtiring, `lsusb` da ikkalasi bormi |
| ikkinchi kamera "ochilmadi" | USB tarmog'i yetmayapti: `--width 640 --height 480` yoki `--fps 5` |
| kamera vaqti-vaqti bilan uziladi | quvvat yetmayapti: 5V 3A adapter, `vcgencmd get_throttled` (0x0 bo'lishi kerak) |


Bu qurilma mashinaga o'rnatiladi: ko'chalarni aylanib, har kadrni o'z GPS koordinatasi bilan serverga yuboradi.
Qotirilgan joyda ishlatsangiz ham bo'ladi (`--lat --lon` bilan, GPS siz).

## 1. Kerakli narsalar

| Narsa | Sizda | Izoh |
|---|---|---|
| Raspberry Pi 4 yoki 5 | ✅ bor | Pi 3B+ ham ishlaydi, sekinroq |
| GPS modul (NEO-6M / 7M / 8M yoki USB GPS) | ✅ bor | antennasini osmonga qaratish kerak |
| USB web kamera | ✅ bor | 720p yoki 1080p yetarli |
| microSD karta 32 GB (Class 10) | kerak | Raspberry Pi OS 64-bit (Bookworm) |
| Quvvat manbai | kerak | uyda: rasmiy adapter. Mashinada: **5V 3A (Pi 4) / 5V 5A (Pi 5) USB-C avto-adapter** yoki powerbank |
| Internet | kerak | telefon hotspot yoki 4G USB modem |
| Korpus + sovutgich (radiator/ventilyator) | tavsiya | yozda mashina ichi juda qiziydi |
| Kamera uchun so'rg'ichli ushlagich | tavsiya | old oynaga, yo'l chetiga qaratib |
| Dupont simlar (ona-ona) 4 ta | GPS UART bo'lsa | USB GPS bo'lsa kerak emas |

Kuchsiz quvvat manbai eng ko'p uchraydigan muammo: Pi o'zi qayta yuklanib qoladi yoki kamera uziladi.

## 2. Ulash

**Web kamera:** Pi ning istalgan USB portiga (Pi 4/5 da ko'k USB 3.0 port yaxshiroq).

**GPS modul — ikki xil bo'ladi:**

*a) USB GPS (yoki USB-TTL adapterli):* shunchaki USB ga ulang. Port `/dev/ttyACM0` yoki `/dev/ttyUSB0` bo'ladi.

*b) NEO-6M plata (4 ta pin: VCC, GND, TX, RX) — GPIO ga:*

```
 NEO-6M        Raspberry Pi (40 pinli tarmoq)
 ──────        ──────────────────────────────
 VCC   ─────▶  Pin 1  (3.3V)   (ko'p platalar 5V ham qabul qiladi: Pin 2)
 GND   ─────▶  Pin 6  (GND)
 TX    ─────▶  Pin 10 (GPIO15, RXD)     ← TX va RX kesishib ulanadi!
 RX    ─────▶  Pin 8  (GPIO14, TXD)
```

Pin raqamlari: Pi ni USB portlari pastga qaragan holda qo'ying, chap ustun toq (1,3,5...), o'ng ustun juft (2,4,6...).
Pin 1 — SD karta tomondagi birinchi pin.

Keyin UART ni yoqing:

```bash
sudo raspi-config
#  Interface Options → Serial Port
#  "login shell over serial?"  → No
#  "serial port hardware enabled?" → Yes
sudo reboot
```

Port `/dev/serial0` bo'ladi.

**GPS antenna:** binoni ichida GPS ko'pincha signal topmaydi. Birinchi marta deraza oldida yoki ochiq havoda 1–5 daqiqa kuting
(NEO-6M dagi kichik LED miltillay boshlasa — fix topildi). Mashinada antennani old oyna ostiga yoki tomga qo'ying.

## 3. Dasturni o'rnatish

```bash
# Kompyuteringizdan loyihani Pi ga ko'chiring (yoki git clone):
scp -r reklama-ai pi@raspberrypi.local:~/

# Pi da:
cd ~/reklama-ai/hardware/raspberry
bash setup.sh
sudo reboot
```

## 4. Tekshirish (serverga hech narsa yubormaydi)

```bash
cd ~/reklama-ai/hardware/raspberry
.venv/bin/python client.py --check --gps auto
```

Kutiladigan natija:

```
GPS porti: /dev/serial0
Kamera OK: 1280x720, kadr check_frame.jpg ga saqlandi
GPS /dev/serial0: sun'iy yo'ldoshlar=7 fix=(41.3111, 69.2797) tezlik=0.0 km/soat | oxirgi qator: $GPGGA,...
```

| Muammo | Sabab / yechim |
|---|---|
| `GPS porti topilmadi` | UART yoqilmagan (2-qadam) yoki USB GPS ulanmagan. `ls /dev/tty*` ni ko'ring |
| `oxirgi qator` bo'sh | TX/RX almashib qolgan yoki baud boshqa: `--gps-baud 38400` (ba'zi 8M modullar) |
| `oxirgi qator` bor, `fix=None` | signal yo'q — tashqariga chiqing, kuting |
| `Permission denied` | `setup.sh` dan keyin reboot qilinmagan (dialout guruhi) |
| Kamera ochilmadi | `v4l2-ctl --list-devices` — boshqa raqam bo'lsa `--source 1` |
| `check_frame.jpg` qorong'i/xira | kamera fokusini va yorug'likni sozlang |

## 5. Ishga tushirish

Server ishlayotgan kompyuterning IP manzilini bilib oling (Pi va server bitta tarmoqda yoki server internetda bo'lishi kerak):

```bash
.venv/bin/python client.py --server http://SERVER_IP:8001 --camera-id pi-01 --gps auto --require-gps
```

Ekranda `[14:05:09] 41.3111,69.2797: 1 reklama, 1 noqonuniy` kabi qatorlar chiqadi, dashboardda esa xaritada nuqtalar paydo bo'ladi.

Asosiy parametrlar:

| Parametr | Standart | Ma'nosi |
|---|---|---|
| `--interval` | 2 | kadrlar orasidagi minimal soniya |
| `--min-move` | 15 | mashina shuncha metr yursa kadr albatta yuboriladi |
| `--min-change` | 6 | to'xtab turganda faqat sahna o'zgarsa yuboriladi (0 = har doim) |
| `--blur` | 60 | silkinishdan xira chiqqan kadrlar tashlanadi (0 = o'chiq) |
| `--require-gps` | o'chiq | GPS fix yo'q bo'lsa yubormaslik (mashina uchun yoqing) |
| `--width/--height` | 1280×720 | kamera o'lchami |

## 6. Pi yoqilishi bilan avtomatik ishlashi

`reklama-client.service` faylida `SERVER_IP`, `pi-01` va foydalanuvchi nomini (`pi`) o'zingiznikiga almashtiring, keyin:

```bash
sudo cp reklama-client.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now reklama-client
journalctl -u reklama-client -f     # loglarni kuzatish
```

Endi mashinada Pi ni quvvatga ulasangiz bas: o'zi internetga ulanadi va ishlay boshlaydi.
Internet uzilsa kadrlar `queue/` papkasiga yig'iladi va aloqa tiklanganda yuboriladi.
