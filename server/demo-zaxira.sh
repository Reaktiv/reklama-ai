#!/usr/bin/env bash
# Taqdimot uchun ZAXIRA demo server: jonli serverga tegmaydi.
# Alohida ma'lumotlar papkasi (data-demo) va 8002-port ishlatiladi.
# Ishlatish:  cd server && bash demo-zaxira.sh     (keyin http://localhost:8002)
set -e
cd "$(dirname "$0")"
export DATA_DIR="$PWD/data-demo" DETECTOR=mock OCR_ENGINE=none
rm -rf "$DATA_DIR"
python3 seed.py
python3 demo.py
exec python3 -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8002}"
