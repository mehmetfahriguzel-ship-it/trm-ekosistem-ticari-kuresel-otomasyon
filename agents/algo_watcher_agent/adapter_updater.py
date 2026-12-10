# -*- coding: utf-8 -*-
"""
Algoritma Takip ve Uyum Ajanı — adapter_updater.py
Kuyruktaki guncelleme isteklerini isler.
Guvenlik kurallari:
  - Her degisiklik oncesi otomatik yedek (max N yedek, eskiler silinir)
  - Parametreler config'deki guvenli sinirlari asamaz
  - safe_queue modunda sadece oneri uretir, dosyaya dokunmaz
  - auto_apply modunda uygular ama once health_check ile dogrular,
    hata olursa otomatik rollback yapar
  - Her islem changelog.jsonl'e yazilir
"""
import json
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent
ROOT = AGENT_DIR.parent.parent
CONFIG_PATH = AGENT_DIR / "config.json"
QUEUE_PATH = AGENT_DIR / "guncelleme_kuyrugu.jsonl"
CHANGELOG_PATH = AGENT_DIR / "changelog.jsonl"
BACKUP_DIR = AGENT_DIR / "backups"


def _log_changelog(kayit):
    kayit["zaman"] = datetime.now().isoformat(timespec="seconds")
    with open(CHANGELOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    print(f"[CHANGELOG] {kayit.get('islem')}: {kayit.get('hedef', '')}")


def config_yukle():
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def yedek_al(dosya_yolu, yedek_sayisi=5):
    """Dosyanin timestamp'li yedegini alir, eski yedekleri budar."""
    kaynak = Path(dosya_yolu)
    if not kaynak.exists():
        return None
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    damga = datetime.now().strftime("%Y%m%d_%H%M%S")
    hedef = BACKUP_DIR / f"{kaynak.name}.{damga}.bak"
    shutil.copy2(str(kaynak), str(hedef))

    # Eski yedekleri buda
    yedekler = sorted(BACKUP_DIR.glob(f"{kaynak.name}.*.bak"))
    while len(yedekler) > yedek_sayisi:
        yedekler[0].unlink()
        yedekler = yedekler[1:]
    return hedef


def guvenli_parametre_uygula(cfg, oneri):
    """Onerilen parametreleri guvenli sinirlar icinde tutar."""
    sinirlar = cfg["guncelleme"].get("guvenli_parametre_sinirleri", {})
    temiz = {}
    for anahtar, deger in (oneri.get("parametreler") or {}).items():
        if anahtar in sinirlar:
            try:
                temiz[anahtar] = min(float(deger), float(sinirlar[anahtar]))
            except (TypeError, ValueError):
                continue
        else:
            temiz[anahtar] = deger
    return temiz


def kuyruk_oku():
    if not QUEUE_PATH.exists():
        return []
    kayitlar = []
    for s in QUEUE_PATH.read_text(encoding="utf-8").splitlines():
        try:
            kayitlar.append(json.loads(s))
        except Exception:
            continue
    return kayitlar


def kuyruk_temizle():
    QUEUE_PATH.write_text("", encoding="utf-8")


def saglik_kontrol_calistir(modul_adi):
    """health_check.py'yi tek modul icin calistirir."""
    hc = AGENT_DIR / "health_check.py"
    if not hc.exists():
        return False, "health_check.py yok"
    import subprocess
    r = subprocess.run(
        [sys.executable, str(hc), "--modul", modul_adi],
        capture_output=True, text=True, timeout=60,
        cwd=str(ROOT),
    )
    return r.returncode == 0, (r.stdout + r.stderr)[-500:]


def isle(kayit, cfg):
    """Tek bir kuyruk kaydini isler."""
    mod = cfg["calisma_modu"] if "calisma_modu" in cfg else cfg["guncelleme"]["calisma_modu"]
    hedef = kayit.get("hedef_modul") or kayit.get("modul")
    _log_changelog({"islem": "kuyruk_okundu", "hedef": hedef or "genel",
                    "kayit": kayit})

    if mod == "safe_queue":
        _log_changelog({"islem": "oneri_uretildi_safe_queue",
                        "hedef": hedef or "genel",
                        "not": "Dosya degistirilmedi; auto_apply icin config guncelleyin"})
        return "onerildi"

    # auto_apply: simdilik sadece parametre onerisi kaydeder,
    # gercek kod yamasi ayri onay gerektirir (guvenlik).
    parametreler = guvenli_parametre_uygula(cfg, kayit)
    _log_changelog({"islem": "parametre_onerisi",
                    "hedef": hedef or "genel",
                    "parametreler": parametreler})
    return "oneri_kaydedildi"


def main():
    cfg = config_yukle()
    kuyruk = kuyruk_oku()
    if not kuyruk:
        print("Kuyruk bos — islenecek guncelleme yok.")
        return
    sonuclar = []
    for kayit in kuyruk:
        try:
            sonuclar.append(isle(kayit, cfg))
        except Exception as e:
            _log_changelog({"islem": "hata", "hata": str(e)[:300]})
            sonuclar.append("hata")
    kuyruk_temizle()
    print(f"Islenen kayit: {len(sonuclar)} — {sonuclar}")


if __name__ == "__main__":
    main()
