# -*- coding: utf-8 -*-
"""
Sosyal İmece Panel Watchdog — 7/24 otomatik yeniden başlatma.
Port 5003 kapalıysa kontrol_merkezi.py'yi sessizce başlatır,
çökerse veya kapanırsa otomatik yeniden kaldırır.
pythonw.exe ile çalışır (konsol penceresi açmaz).
"""
import os, sys, time, socket, subprocess, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("SI_PORT", "5003"))
LOG = os.path.join(BASE, "panel_watchdog.log")
PY = sys.executable  # pythonw icinde calisirsa da dogru exe'yi verir

def log(msg):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}  {msg}\n")
        # log 1 MB'i asarsa basa sar
        if os.path.getsize(LOG) > 1_000_000:
            with open(LOG, "r", encoding="utf-8", errors="replace") as f:
                tail = f.readlines()[-500:]
            with open(LOG, "w", encoding="utf-8") as f:
                f.writelines(tail)
    except Exception:
        pass

def port_acik(port, host="127.0.0.1", timeout=2):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False

def sunucu_baslat():
    env = dict(os.environ)
    env["SI_PORT"] = str(PORT)
    env["PYTHONIOENCODING"] = "utf-8"
    flags = 0
    if os.name == "nt":
        flags = subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS
    try:
        subprocess.Popen(
            [PY, "-X", "utf8", "kontrol_merkezi.py"],
            cwd=BASE, env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            creationflags=flags,
            close_fds=True,
        )
        log(f"Sunucu baslatildi (port {PORT})")
        return True
    except Exception as e:
        log(f"Baslatma hatasi: {e}")
        return False

def main():
    log("Watchdog basladi.")
    bekleme = 0
    while True:
        if port_acik(PORT):
            bekleme = 0
        else:
            if bekleme == 0:
                log(f"Port {PORT} kapali — sunucu kaldiriliyor.")
            sunucu_baslat()
            bekleme += 1
            if bekleme > 20:  # ~5 dk basarisizsa yine de denemeye devam (log yagmasin)
                bekleme = 20
        time.sleep(15)

if __name__ == "__main__":
    main()
