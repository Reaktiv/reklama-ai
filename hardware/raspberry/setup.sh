#!/usr/bin/env bash
# Raspberry Pi OS Lite (64-bit) da bir marta ishga tushiring.
# SSH uzilib qolsa ham davom etishi uchun shunday ishga tushiring:
#   sudo nohup bash setup.sh > setup.log 2>&1 &
#   tail -f setup.log          # jarayonni kuzatish (Ctrl+C faqat kuzatishni to'xtatadi)
# Oxirida "TAYYOR" yozuvi chiqadi.
set -e
cd "$(dirname "$0")"
if [ "$(id -u)" -eq 0 ]; then
  U="${SUDO_USER:-reklama-pi}"; SUDO=""
else
  U="$USER"; SUDO="sudo"
fi
H="$(getent passwd "$U" | cut -d: -f6)"
echo ">>> foydalanuvchi: $U ($H)"

# Avval uzilgan apt bo'lsa, tugatib qo'yamiz
$SUDO dpkg --configure -a || true
$SUDO apt-get update
# Minimal paketlar (opencv-headless uchun grafik kutubxonalar kerak emas)
$SUDO apt-get install -y --no-install-recommends python3-venv v4l-utils

# GPS (UART) va kamera portlariga ruxsat (keyin reboot kerak)
$SUDO usermod -aG dialout,video "$U"
# GY-NEO6MV2 GPIO'ga ulangan: UART yoqiladi, serial konsol o'chiriladi
$SUDO raspi-config nonint do_serial_hw 0 || true
$SUDO raspi-config nonint do_serial_cons 1 || true

# Python kutubxonalari foydalanuvchi nomidan
RUN=""; [ "$(id -u)" -eq 0 ] && RUN="sudo -u $U"
$RUN python3 -m venv .venv
$RUN .venv/bin/pip install --prefer-binary --timeout 120 --retries 10 -r requirements.txt

# service faylidagi "pi" ni joriy foydalanuvchiga moslash
sed -i "s#/home/pi/#$H/#g; s#^User=pi\$#User=$U#" reklama-client.service
chown "$U" reklama-client.service || true
echo
echo "TAYYOR. Endi:  sudo reboot"
echo "Keyin tekshiring:"
echo "  .venv/bin/python client.py --list-cams"
echo "  .venv/bin/python client.py --check --cams old=auto,orqa=auto --gps auto"
