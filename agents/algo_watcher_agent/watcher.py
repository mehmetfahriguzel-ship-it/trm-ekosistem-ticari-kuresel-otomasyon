# -*- coding: utf-8 -*-
"""
Algoritma Takip ve Uyum Ajanı — watcher.py
Modul hata/engel kayitlarini ve tanimli kaynaklari izler,
anlik durum raporu uretir. Hicbir modul dosyasini degistirmez;
tespit edilen degisiklikleri adapter_updater'a kuyruklar.
"""
import json
import os
import time
from datetime import datetime
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent
ROOT = AGENT_DIR.parent.parent
CONFIG_PATH = AGENT_DIR / "config.json"
QUEUE_PATH = AGENT_DIR / "guncelleme_kuyrugu.jsonl"
DURUM_PATH = AGENT_DIR / "durum.json"
LOG_PATH = AGENT_DIR / "watcher.log"

HATA_KAYNAKLARI = [
    ROOT / "logs" / "ajan_hatalari.jsonl",
    ROOT / "logs" / "platform_engelleri.jsonl",
]


def _log(msg):
    satir = f"[{datetime.now().isoformat(timespec='seconds')}] {msg}"
    print(satir)
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(satir + "\n")
    except Exception:
        pass


def config_yukle():
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def hata_kayitlarini_tara(cfg):
    """Tanımlı hata kayıt dosyalarını tarar, son N engeli döndürür."""
    izlenen = set(cfg["izleme"]["izlenen_hata_turleri"])
    bulgular = []
    for kaynak in HATA_KAYNAKLARI:
        if not kaynak.exists():
            continue
        try:
            satirlar = kaynak.read_text(encoding="utf-8", errors="ignore").splitlines()[-500:]
        except Exception:
            continue
        for s in satirlar:
            try:
                kayit = json.loads(s)
            except Exception:
                continue
            tur = str(kayit.get("tip") or kayit.get("hata_turu") or kayit.get("type") or "").lower()
            if tur in izlenen:
                bulgular.append({
                    "kaynak": kaynak.name,
                    "zaman": kayit.get("zaman") or kayit.get("timestamp"),
                    "tip": tur,
                    "detay": str(kayit)[:300],
                })
    return bulgular[-50:]


def modul_saglik_kontrolu(cfg):
    """Hedef modüllerin var olup olmadığını ve syntax'ını kontrol eder."""
    import py_compile
    sonuclar = {}
    for modul in cfg["hedef_moduller"]:
        yol = ROOT / modul
        kayit = {"var": yol.exists(), "syntax_ok": False}
        if yol.exists():
            try:
                py_compile.compile(str(yol), doraise=True)
                kayit["syntax_ok"] = True
            except Exception as e:
                kayit["syntax_hata"] = str(e)[:200]
        sonuclar[modul] = kayit
    return sonuclar


def durum_raporu_uret(cfg):
    return {
        "zaman": datetime.now().isoformat(timespec="seconds"),
        "moduller": modul_saglik_kontrolu(cfg),
        "son_engeller": hata_kayitlarini_tara(cfg),
        "engel_sayisi": len(hata_kayitlarini_tara(cfg)),
    }


def kuyruga_ekle(olay):
    olay["kuyruk_zamani"] = datetime.now().isoformat(timespec="seconds")
    with open(QUEUE_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(olay, ensure_ascii=False) + "\n")


def tek_tarama():
    cfg = config_yukle()
    rapor = durum_raporu_uret(cfg)
    DURUM_PATH.write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")

    # Engel esigi asildiysa guncelleme onerisi kuyruga
    esik = cfg["davranis_sinirlari"]["max_ardisik_hata"]
    if rapor["engel_sayisi"] >= esik:
        kuyruga_ekle({
            "tip": "platform_degisikligi_suphesi",
            "engel_sayisi": rapor["engel_sayisi"],
            "oneri": "adapter_updater calistir",
        })
        _log(f"UYARI: {rapor['engel_sayisi']} engel — guncelleme kuyruga eklendi")
    else:
        _log(f"Tarama OK — engel: {rapor['engel_sayisi']}, moduller: {len(rapor['moduller'])}")
    return rapor


def dongu():
    cfg = config_yukle()
    aralik = cfg["izleme"]["aralik_saniye"]
    _log(f"Watcher basladi — aralik {aralik}s, mod {cfg['guncelleme']['calisma_modu']}")
    while True:
        try:
            tek_tarama()
        except Exception as e:
            _log(f"HATA: {e}")
        time.sleep(aralik)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--tek":
        r = tek_tarama()
        print(json.dumps({"engel": r["engel_sayisi"],
                          "modul_sayisi": len(r["moduller"])}, ensure_ascii=False))
    else:
        dongu()
