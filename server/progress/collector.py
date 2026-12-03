"""Victus o'rnatish jarayoni uchun jonli progress sahifa: http://<ip>:8090"""
import glob
import json
import os
import re
import subprocess
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = HERE / "steps.json"
LOG = HERE / "install.log"
PORT = int(os.getenv("PROGRESS_PORT", "8090"))

# Taxminiy wheel hajmlari (MB), torch cu126 to'plami
EXPECTED = {
    "torch": 880, "nvidia_cudnn_cu12": 700, "nvidia_cublas_cu12": 400, "nvidia_cusolver_cu12": 260,
    "nvidia_cusparse_cu12": 215, "nvidia_cufft_cu12": 200, "nvidia_nccl_cu12": 200, "triton": 160,
    "nvidia_cusparselt_cu12": 160, "nvidia_cuda_nvrtc_cu12": 90, "nvidia_curand_cu12": 60,
    "nvidia_nvjitlink_cu12": 40, "nvidia_cuda_cupti_cu12": 10, "torchvision": 8,
}
seen = {}  # nom -> eng katta ko'rilgan hajm
state = {"rx": None, "t": None, "speed": 0.0, "gpu": {}, "server": False}


def wheel_scan():
    for f in glob.glob("/tmp/pip-unpack-*/*.whl"):
        name = re.split(r"-\d", os.path.basename(f), maxsplit=1)[0].lower().replace("-", "_")
        try:
            size = os.path.getsize(f)
        except OSError:
            continue
        seen[name] = max(seen.get(name, 0), size)


def rx_bytes():
    total = 0
    for line in Path("/proc/net/dev").read_text().splitlines()[2:]:
        iface, data = line.split(":", 1)
        if iface.strip().startswith(("wl", "en", "eth")):
            total += int(data.split()[0])
    return total


def loop():
    n = 0
    while True:
        try:
            wheel_scan()
            rx, t = rx_bytes(), time.time()
            if state["rx"] is not None:
                state["speed"] = 0.6 * state["speed"] + 0.4 * (rx - state["rx"]) / max(t - state["t"], 0.1)
            state["rx"], state["t"] = rx, t
            if n % 3 == 0:
                try:
                    out = subprocess.run(
                        ["nvidia-smi", "--query-gpu=name,temperature.gpu,utilization.gpu,memory.used,memory.total",
                         "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5).stdout.strip()
                    name, temp, util, mu, mt = [x.strip() for x in out.split(",")]
                    state["gpu"] = {"name": name, "temp": int(temp), "util": int(util), "mem_used": int(mu), "mem_total": int(mt)}
                except Exception:
                    pass
                for key, port in (("server", 8001), ("zaxira", 8002)):
                    try:
                        urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1)
                        state[key] = True
                    except Exception:
                        state[key] = False
        except Exception:
            pass
        n += 1
        time.sleep(2)


def status():
    try:
        steps = json.loads(STEPS.read_text())
    except Exception:
        steps = []
    pkgs = []
    done_mb = total_mb = 0.0
    for name, exp in EXPECTED.items():
        cur = seen.get(name, 0) / 1e6
        exp_mb = max(exp, cur)
        pkgs.append({"name": name, "mb": round(cur, 1), "expected_mb": exp_mb})
        done_mb += min(cur, exp_mb)
        total_mb += exp_mb
    torch_step = next((s for s in steps if s.get("id") == "torch"), None)
    if torch_step and torch_step.get("state") == "done":
        done_mb = total_mb
    try:
        log = LOG.read_text(errors="replace").splitlines()[-14:]
    except Exception:
        log = []
    return {
        "time": time.strftime("%H:%M:%S"), "steps": steps, "packages": pkgs,
        "download": {"done_mb": round(done_mb), "total_mb": round(total_mb)},
        "speed_mbs": round(state["speed"] / 1e6, 2), "gpu": state["gpu"], "server_up": state["server"], "zaxira_up": state.get("zaxira", False), "log": log,
    }


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith("/status.json"):
            body, ctype = json.dumps(status()).encode(), "application/json"
        elif self.path.startswith("/ai.json"):
            from ai_status import ai_status
            st = ai_status()
            st["gpu"], st["server_up"] = state["gpu"], state["server"]
            body, ctype = json.dumps(st).encode(), "application/json"
        elif self.path.startswith("/install"):
            body, ctype = (HERE / "index.html").read_bytes(), "text/html; charset=utf-8"
        else:   # bosh sahifa endi AI o'qitish jarayoni (o'rnatish sahifasi: /install)
            body, ctype = (HERE / "ai.html").read_bytes(), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    threading.Thread(target=loop, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
