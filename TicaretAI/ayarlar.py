# -*- coding: utf-8 -*-
"""
Ayarlar - SMTP ve gonderim parametreleri.
Oncelik: data/ayarlar.json > .env > varsayilan.
"""
import os, json

BASE = os.path.dirname(os.path.abspath(__file__))
DOSYA = os.path.join(BASE, "data", "ayarlar.json")
ENV_DOSYA = os.path.join(BASE, ".env")

VARSAYILAN = {
    "smtp_host": "",
    "smtp_port": "587",
    "smtp_user": "",
    "smtp_pass": "",
    "smtp_ad": "TicaretAI",
    "gonderim_araligi_sn": "3",     # mailler arasi bekleme (sn)
    "gunluk_limit": "200",          # gunluk max gonderim
}

def _env_oku():
    """Basit .env okuyucu (KEY=VALUE satirlari)."""
    sonuc = {}
    try:
        with open(ENV_DOSYA, encoding="utf-8") as f:
            for satir in f:
                satir = satir.strip()
                if not satir or satir.startswith("#") or "=" not in satir:
                    continue
                k, v = satir.split("=", 1)
                sonuc[k.strip()] = v.strip().strip('"').strip("'")
    except Exception:
        pass
    return sonuc

def yukle():
    """Tum ayarlari dondurur (dosya > env > varsayilan)."""
    d = dict(VARSAYILAN)
    env = _env_oku()
    for k in d:
        if env.get(k.upper()) or env.get(k):
            d[k] = env.get(k.upper()) or env.get(k)
    try:
        with open(DOSYA, encoding="utf-8") as f:
            dosya = json.load(f)
        for k, v in dosya.items():
            if k in d:
                d[k] = str(v)
    except Exception:
        pass
    return d

def kaydet(guncelleme):
    """Ayarlari birlestirip kaydeder."""
    mevcut = yukle()
    for k, v in (guncelleme or {}).items():
        if k in VARSAYILAN:
            mevcut[k] = str(v)
    os.makedirs(os.path.dirname(DOSYA), exist_ok=True)
    with open(DOSYA, "w", encoding="utf-8") as f:
        json.dump(mevcut, f, ensure_ascii=False, indent=2)
    return mevcut

def deger(anahtar, varsayilan=""):
    return yukle().get(anahtar, varsayilan)
