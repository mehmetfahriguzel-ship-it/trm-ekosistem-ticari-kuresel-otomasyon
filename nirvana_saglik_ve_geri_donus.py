# -*- coding: utf-8 -*-
"""
NIRVANA SAĞLIK VE GERİ DÖNÜŞ v1.0 — Sistem Sağlık İzleme & Güvenli Geri Dönüş
===========================================================================
Sistem sağlığını izler; bozuk/riskli durumda ana sistemi KİLİTLEMEDEN
(güvenli yedek/varsayılan duruma) geri döndürür.

Kontroller:
  - Kritik dosyalar var mı, 0 bayt mı, JSON parse oluyor mu
  - Panel HTML kapanışı düzgün mü
  - Flask portu (5000) dinleniyor mu
  - Disk yazılabilir mi (state dir)
  - worker_status / nirvana_saglik_raporu JSON'ları geçerli mi

TASARIM: Her kontrol bağımsız try/except; asla raise etmez;
hiçbir düzeltme ana akışı durdurmaz. Yedekler data/nirvana_emniyet/yedek/ altına.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import threading
import time
from datetime import datetime
from pathlib import Path

import sys
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


BASE_DIR = Path(__file__).resolve().parent
STATE_DIR = BASE_DIR / "data" / "nirvana_emniyet"
YEDEK_DIR = STATE_DIR / "yedek"
os.makedirs(YEDEK_DIR, exist_ok=True)

KRITIK_DOSYALAR = [
    "kontrol_merkezi.py",
    "SOSYAL_IMECE_PROJESI_BESLI_KONTROL_PANELI.html",
    "worker_status.json",
    "nirvana_saglik_raporu.json",
    "value_preprocessor.py",
]
KRITIK_JSON = ["worker_status.json", "nirvana_saglik_raporu.json", "yedekleme_log.json"]
PANEL_PORT = int(os.getenv("NIRVANA_PANEL_PORT", "5000"))
MAX_YEDEK = int(os.getenv("NIRVANA_MAX_YEDEK", "20"))

_son_rapor: dict = {}
_lock = threading.Lock()


def _kontrol_dosya(yol: Path) -> dict:
    try:
        if not yol.exists():
            return {"dosya": str(yol.name), "durum": "EKSIK", "kritik": True}
        boyut = yol.stat().st_size
        if boyut == 0:
            return {"dosya": str(yol.name), "durum": "SIFIR_BAYT", "kritik": True, "boyut": 0}
        return {"dosya": str(yol.name), "durum": "OK", "boyut": boyut}
    except Exception as exc:
        return {"dosya": str(yol.name), "durum": f"HATA:{exc.__class__.__name__}", "kritik": True}


def _kontrol_json(yol: Path) -> dict:
    try:
        if not yol.exists():
            return {"dosya": str(yol.name), "durum": "EKSIK", "kritik": True}
        with open(yol, "r", encoding="utf-8-sig") as f:
            json.load(f)
        return {"dosya": str(yol.name), "durum": "OK"}
    except Exception as exc:
        return {"dosya": str(yol.name), "durum": f"BOZUK:{exc.__class__.__name__}", "kritik": True}


def _kontrol_port(port: int) -> dict:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            return {"port": port, "durum": "ACIK"}
    except OSError:
        return {"port": port, "durum": "KAPALI"}
    except Exception as exc:
        return {"port": port, "durum": f"HATA:{exc.__class__.__name__}"}


def _kontrol_panel_html() -> dict:
    p = BASE_DIR / "SOSYAL_IMECE_PROJESI_BESLI_KONTROL_PANELI.html"
    try:
        if not p.exists():
            return {"durum": "EKSIK", "kritik": True}
        txt = p.read_text(encoding="utf-8", errors="replace")
        kuyruk = txt.rstrip()[-200:]
        if "</html>" not in kuyruk:
            return {"durum": "KAPANIS_BOZUK", "kritik": True}
        return {"durum": "OK", "boyut": p.stat().st_size}
    except Exception as exc:
        return {"durum": f"HATA:{exc.__class__.__name__}", "kritik": True}


def saglik_kontrolu() -> dict:
    """Tüm sağlık kontrollerini çalıştırır. Asla raise etmez."""
    try:
        rapor = {
            "timestamp": datetime.now().isoformat(),
            "dosyalar": [_kontrol_dosya(BASE_DIR / d) for d in KRITIK_DOSYALAR],
            "jsonlar": [_kontrol_json(BASE_DIR / j) for j in KRITIK_JSON],
            "panel_html": _kontrol_panel_html(),
            "port": _kontrol_port(PANEL_PORT),
        }
        sorunlar = [k for k in rapor["dosyalar"] + rapor["jsonlar"] + [rapor["panel_html"]]
                    if k.get("kritik") and k.get("durum") != "OK"]
        rapor["saglik"] = "SAGLIKLI" if not sorunlar else "RISKLI"
        rapor["sorun_sayisi"] = len(sorunlar)
        with _lock:
            _son_rapor.clear(); _son_rapor.update(rapor)
        return rapor
    except Exception as exc:
        guvenli = {"timestamp": datetime.now().isoformat(), "saglik": "BELIRSIZ",
                   "hata": exc.__class__.__name__}
        return guvenli


def son_rapor() -> dict:
    return dict(_son_rapor) if _son_rapor else saglik_kontrolu()


# ---------- Güvenli yedek / geri dönüş ----------
def guvenli_yedek(dosya_adlari: list[str] | None = None) -> dict:
    """Kritik dosyaların zaman damgalı kopyasını alır. Hata fırlatmaz."""
    try:
        adlar = dosya_adlari or KRITIK_DOSYALAR + KRITIK_JSON
        damga = datetime.now().strftime("%Y%m%d_%H%M%S")
        hedef = YEDEK_DIR / damga
        hedef.mkdir(parents=True, exist_ok=True)
        kopyalanan = []
        for ad in adlar:
            src = BASE_DIR / ad
            if src.exists() and src.is_file() and src.stat().st_size > 0:
                try:
                    shutil.copy2(src, hedef / ad)
                    kopyalanan.append(ad)
                except Exception:
                    pass
        # eski yedekleri buda
        yedekler = sorted([d for d in YEDEK_DIR.iterdir() if d.is_dir()],
                          key=lambda d: d.name, reverse=True)
        for eski in yedekler[MAX_YEDEK:]:
            try:
                shutil.rmtree(eski, ignore_errors=True)
            except Exception:
                pass
        return {"durum": "OK", "klasor": str(hedef), "kopyalanan": kopyalanan}
    except Exception as exc:
        return {"durum": f"HATA:{exc.__class__.__name__}"}


def guvenli_geri_donus(yedek_klasor: str | None = None) -> dict:
    """En son (veya verilen) yedekten kritik dosyaları geri yükler. Geri alınabilir."""
    try:
        if yedek_klasor:
            kaynak = Path(yedek_klasor)
        else:
            yedekler = sorted([d for d in YEDEK_DIR.iterdir() if d.is_dir()],
                              key=lambda d: d.name, reverse=True)
            if not yedekler:
                return {"durum": "YEDEK_YOK"}
            kaynak = yedekler[0]
        geri = []
        for ad in KRITIK_DOSYALAR + KRITIK_JSON:
            src = kaynak / ad
            if src.exists():
                try:
                    shutil.copy2(src, BASE_DIR / ad)
                    geri.append(ad)
                except Exception:
                    pass
        return {"durum": "OK", "kaynak": str(kaynak), "geri_yuklenen": geri}
    except Exception as exc:
        return {"durum": f"HATA:{exc.__class__.__name__}"}


def ardisik_dongu(aralik_sn: float = 60.0, max_tur: int = 0) -> None:
    """Arka plan sağlık döngüsü. max_tur=0 → sonsuza dek (daemon)."""
    tur = 0
    while True:
        try:
            r = saglik_kontrolu()
            if r.get("saglik") == "RISKLI":
                guvenli_yedek()  # risk anında otomatik yedek — ana sistemi durdurmaz
        except Exception:
            pass
        tur += 1
        if max_tur and tur >= max_tur:
            break
        time.sleep(aralik_sn)


if __name__ == "__main__":
    print("[Nirvana Sağlık ve Geri Dönüş] tek tur kontrol")
    rapor = saglik_kontrolu()
    print(json.dumps(rapor, ensure_ascii=False, indent=2))
    print("Yedek:", guvenli_yedek())
