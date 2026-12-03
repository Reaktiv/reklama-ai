#!/usr/bin/env bash
# Qolgan o'rnatish bosqichlari; holatni progress/steps.json ga yozadi.
cd "$(dirname "$0")/.." || exit 1
P=progress
LOG=$P/install.log
TORCH_PID=${1:-}

set_step() { # id state detail
  python3 - "$@" <<'EOF'
import json, sys
from pathlib import Path
f = Path("progress/steps.json"); s = json.loads(f.read_text())
for x in s:
    if x["id"] == sys.argv[1]:
        x["state"] = sys.argv[2]
        if len(sys.argv) > 3: x["detail"] = sys.argv[3]
f.write_text(json.dumps(s, ensure_ascii=False))
EOF
}
fail() { set_step "$1" error "$2"; echo "XATO: $2" >>"$LOG"; exit 1; }

# 1. torch: oldingi pip jarayoni tugashini kutish
set_step torch running "download.pytorch.org/whl/cu126 dan yuklanmoqda"
if [ -n "$TORCH_PID" ]; then while kill -0 "$TORCH_PID" 2>/dev/null; do sleep 3; done; fi
. .venv/bin/activate
if ! python -c "import torch" 2>>"$LOG"; then
  echo "torch qayta o'rnatilmoqda" >>"$LOG"
  pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126 >>"$LOG" 2>&1 || fail torch "torch o'rnatilmadi"
fi
set_step torch done "$(python -c 'import torch;print("torch", torch.__version__)')"

# 2. qolgan kutubxonalar
set_step deps running "ultralytics, fastapi, opencv, CLIP ..."
pip install -r requirements.txt httpx >>"$LOG" 2>&1 || fail deps "requirements.txt o'rnatilmadi (logga qarang)"
set_step deps done "requirements.txt o'rnatildi"

# 3. CUDA tekshiruvi
set_step cuda running
OUT=$(python -c "import torch;print(torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')" 2>>"$LOG")
echo "cuda: $OUT" >>"$LOG"
case "$OUT" in True*) set_step cuda done "torch.cuda.is_available() = $OUT";; *) fail cuda "CUDA ko'rinmadi: $OUT";; esac

# 4. YOLO-World modelini oldindan yuklash va GPU da sinash
set_step model running "yolov8s-worldv2.pt + CLIP og'irliklari"
python - >>"$LOG" 2>&1 <<'EOF' || fail model "YOLO-World yuklanmadi"
import numpy as np
from ultralytics import YOLOWorld
m = YOLOWorld("yolov8s-worldv2.pt")
m.set_classes(["billboard", "shop sign"])
r = m.predict(np.zeros((640, 640, 3), np.uint8), device=0, verbose=False)
print("YOLO-World GPU da ishladi, device:", r[0].boxes.data.device if r else "?")
EOF
set_step model done "YOLO-World GPU da ishladi"

# 5. seed
set_step seed running
python seed.py >>"$LOG" 2>&1 || fail seed "seed.py xato berdi"
set_step seed done "Demo ruxsatnomalar va hududlar qo'shildi"

# 6. server
set_step server running "uvicorn app.main:app --host 0.0.0.0 --port 8000"
pkill -f "uvicorn app.main:app" 2>/dev/null
nohup .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 >"$P/server.log" 2>&1 &
for i in $(seq 1 90); do curl -fs -o /dev/null http://127.0.0.1:8000/ && break; sleep 2; done
curl -fs -o /dev/null http://127.0.0.1:8000/ || fail server "server ishga tushmadi (progress/server.log)"
IP=$(hostname -I | awk '{print $1}')
set_step server done "http://$IP:8000 da ishlayapti"

# 7. demo
set_step demo running
python demo.py >"$P/demo.log" 2>&1 || { cat "$P/demo.log" >>"$LOG"; fail demo "demo.py xato berdi"; }
cat "$P/demo.log" >>"$LOG"
set_step demo done "$(grep -c -- '->' $P/demo.log) ta sahna dashboardga yozildi"
set_step done done "Dashboard: http://$IP:8000"
