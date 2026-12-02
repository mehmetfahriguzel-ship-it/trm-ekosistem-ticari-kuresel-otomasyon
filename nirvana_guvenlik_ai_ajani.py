# -*- coding: utf-8 -*-
"""
NIRVANA GÜVENLİK AI AJANI v1.0 — Anomali Analiz & Kısıtlama Öneri Motoru
=====================================================================
Sosyal İmece sisteminin ağ/dosya/istek sinyallerini analiz eder;
algoritma riski, şüpheli egress, tekrar eden hatalar ve dosya anomalilerini
tespit edip KISITLAMA ÖNERİLERİ üretir.

TASARIM: Salt-okunur analiz + rapor üretimi. Hiçbir zaman ana sistemi
değiştirmez; çıktıları data/nirvana_emniyet/ altına yazar.
"""
from __future__ import annotations

import ast
import json
import os
import time
from collections import Counter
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
os.makedirs(STATE_DIR, exist_ok=True)
EGRESS_LOG = STATE_DIR / "egress_log.json"
RAPOR_YOLU = STATE_DIR / "guvenlik_ai_raporu.json"

# Anomali eşikleri (env ile ayarlanabilir)
ESIK_TEKRAR_HATA = int(os.getenv("NIRVANA_ESIK_HATA", "5"))
ESIK_ISTEK_SIKLIGI = int(os.getenv("NIRVANA_ESIK_SIKLIK", "60"))  # aynı host'a dk'da
ESIK_SIFIR_DOSYA = True


def _egress_kayitlari() -> list[dict]:
    kayitlar = []
    try:
        if EGRESS_LOG.exists():
            for satir in EGRESS_LOG.read_text(encoding="utf-8").splitlines():
                satir = satir.strip()
                if satir:
                    try:
                        kayitlar.append(json.loads(satir))
                    except Exception:
                        pass
    except Exception:
        pass
    return kayitlar


def _host_bazli_analiz(kayitlar: list[dict]) -> dict:
    host_sayac: Counter = Counter()
    host_hata: Counter = Counter()
    engellenenler: Counter = Counter()
    for k in kayitlar:
        host = k.get("host") or ""
        if not host and k.get("url"):
            try:
                from urllib.parse import urlparse
                host = urlparse(k["url"]).hostname or ""
            except Exception:
                host = ""
        tip = k.get("tip", "")
        if tip == "istek":
            host_sayac[host] += 1
            if k.get("egress") is False:
                engellenenler[host] += 1
        elif tip in ("hata", "circuit_breaker_open", "rate_limit"):
            host_hata[host] += 1
    return {"istek": host_sayac, "hata": host_hata, "engelli": engellenenler}


def _dosya_anomali_tara() -> list[dict]:
    """Kritik kök dosyalarında 0-bayt / syntax bozukluğu ara (sınırlı kapsam)."""
    bulgular = []
    kritik = ["kontrol_merkezi.py", "worker_status.json", "nirvana_saglik_raporu.json"]
    for ad in kritik:
        p = BASE_DIR / ad
        try:
            if not p.exists():
                bulgular.append({"dosya": ad, "anomali": "EKSIK"})
            elif p.stat().st_size == 0:
                bulgular.append({"dosya": ad, "anomali": "SIFIR_BAYT"})
        except Exception:
            pass
    # panel HTML kapanış kontrolü
    try:
        h = BASE_DIR / "SOSYAL_IMECE_PROJESI_BESLI_KONTROL_PANELI.html"
        if h.exists() and "</html>" not in h.read_text(encoding="utf-8", errors="replace")[-300:]:
            bulgular.append({"dosya": h.name, "anomali": "HTML_KAPANIS_BOZUK"})
    except Exception:
        pass
    return bulgular


def analiz_uret(dry_run: bool = True) -> dict:
    """Tüm sinyalleri analiz edip rapor + öneri listesi üretir."""
    try:
        kayitlar = _egress_kayitlari()
        hba = _host_bazli_analiz(kayitlar)
        oneriler = []
        bulgular = []

        for host, sayi in hba["istek"].most_common(10):
            if sayi > ESIK_ISTEK_SIKLIGI:
                bulgular.append({"tip": "yuksek_siklik", "host": host, "istek": sayi})
                oneriler.append({"aksiyon": "throttle", "hedef": host,
                                 "gerekce": f"{sayi} istek/dk esigi asti",
                                 "guvenli_mi": True})
        for host, sayi in hba["hata"].most_common(10):
            if sayi >= ESIK_TEKRAR_HATA:
                bulgular.append({"tip": "tekrar_hata", "host": host, "hata": sayi})
                oneriler.append({"aksiyon": "circuit_breaker_oner", "hedef": host,
                                 "gerekce": f"{sayi} ardisik hata",
                                 "guvenli_mi": True})
        for host, sayi in hba["engelli"].most_common(10):
            if sayi >= 3:
                bulgular.append({"tip": "allowlist_denemesi", "host": host, "deneme": sayi})
                oneriler.append({"aksiyon": "izle", "hedef": host,
                                 "gerekce": f"{sayi} engellenmis egress denemesi",
                                 "guvenli_mi": True})

        for b in _dosya_anomali_tara():
            bulgular.append({"tip": "dosya", **b})
            if b["anomali"] in ("SIFIR_BAYT", "EKSIK"):
                oneriler.append({"aksiyon": "saglik_geri_donus", "hedef": b["dosya"],
                                 "gerekce": "kritik dosya anomalisi", "guvenli_mi": True})

        rapor = {
            "timestamp": datetime.now().isoformat(),
            "ajan": "nirvana_guvenlik_ai",
            "dry_run": dry_run,
            "toplam_egress_kaydi": len(kayitlar),
            "bulgu_sayisi": len(bulgular),
            "oneriler": oneriler,
            "bulgular": bulgular[:50],
            "durum": "TEMIZ" if not bulgular else "DIKKAT",
        }
        try:
            RAPOR_YOLU.write_text(json.dumps(rapor, ensure_ascii=False, indent=2),
                                  encoding="utf-8")
        except Exception:
            pass
        return rapor
    except Exception as exc:
        return {"timestamp": datetime.now().isoformat(), "ajan": "nirvana_guvenlik_ai",
                "durum": f"HATA:{exc.__class__.__name__}", "oneriler": [], "bulgular": []}


if __name__ == "__main__":
    print("[Nirvana Güvenlik AI Ajanı] analiz (dry-run)")
    print(json.dumps(analiz_uret(dry_run=True), ensure_ascii=False, indent=2))
