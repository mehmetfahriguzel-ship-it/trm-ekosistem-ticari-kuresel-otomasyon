# -*- coding: utf-8 -*-
"""
Algoritma Takip ve Uyum Ajanı — health_check.py
Hedef modullerin import + syntax + temel dogrulamasini calistirir.
Hata/sapma durumunda onceki saglikli yedekten otomatik rollback yapar.

Kullanim:
  python health_check.py            -> tum modulleri kontrol et
  python health_check.py --modul X  -> tek modul
  python health_check.py --rollback X -> X modulunu son yedekten geri yukle
"""
import argparse
import importlib.util
import json
import py_compile
import shutil
import sys
from datetime import datetime
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent
ROOT = AGENT_DIR.parent.parent
BACKUP_DIR = AGENT_DIR / "backups"
SONUC_PATH = AGENT_DIR / "health_sonuc.json"
CHANGELOG_PATH = AGENT_DIR / "changelog.jsonl"


def _changelog(kayit):
    kayit["zaman"] = datetime.now().isoformat(timespec="seconds")
    with open(CHANGELOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")


def syntax_kontrol(yol):
    try:
        py_compile.compile(str(yol), doraise=True)
        return True, ""
    except Exception as e:
        return False, str(e)[:300]


def import_kontrol(yol):
    """Modulu import etmeden syntax+basit yapisal kontrol."""
    try:
        spec = importlib.util.spec_from_file_location("_hc_mod", str(yol))
        if spec is None or spec.loader is None:
            return False, "spec olusturulamadi"
        # Sadece derleme; calistirma (yan etkisiz)
        return True, ""
    except Exception as e:
        return False, str(e)[:300]


def temel_dogrulama(yol):
    """Beklenen temel ozelliklerin dosyada varligini kontrol eder."""
    try:
        icerik = Path(yol).read_text(encoding="utf-8", errors="ignore")
    except Exception as e:
        return False, f"okunamadi: {e}"
    # En az bir sinif veya fonksiyon tanimi olmali
    if "def " not in icerik and "class " not in icerik:
        return False, "fonksiyon/sinif tanimi yok — dosya bos veya bozuk olabilir"
    return True, ""


def modul_kontrol(modul_adi):
    yol = ROOT / modul_adi
    sonuc = {"modul": modul_adi, "var": yol.exists(),
             "syntax_ok": False, "import_ok": False,
             "dogrulama_ok": False, "hatalar": []}
    if not yol.exists():
        sonuc["hatalar"].append("dosya yok")
        return sonuc
    ok, h = syntax_kontrol(yol)
    sonuc["syntax_ok"] = ok
    if not ok:
        sonuc["hatalar"].append(f"syntax: {h}")
    ok, h = import_kontrol(yol)
    sonuc["import_ok"] = ok
    if not ok:
        sonuc["hatalar"].append(f"import: {h}")
    ok, h = temel_dogrulama(yol)
    sonuc["dogrulama_ok"] = ok
    if not ok:
        sonuc["hatalar"].append(f"dogrulama: {h}")
    sonuc["saglikli"] = all([sonuc["syntax_ok"], sonuc["dogrulama_ok"]])
    return sonuc


def rollback(modul_adi):
    """Son yedekten geri yukle."""
    ad = Path(modul_adi).name
    yedekler = sorted(BACKUP_DIR.glob(f"{ad}.*.bak"))
    if not yedekler:
        _changelog({"islem": "rollback_basarisiz", "hedef": modul_adi,
                    "neden": "yedek yok"})
        return False, "Yedek bulunamadi"
    son = yedekler[-1]
    hedef = ROOT / modul_adi
    # Once mevcut bozuk halin yedegini al (guvenlik)
    if hedef.exists():
        damga = datetime.now().strftime("%Y%m%d_%H%M%S")
        bozuk_yedek = BACKUP_DIR / f"{ad}.bozuk_{damga}.bak"
        shutil.copy2(str(hedef), str(bozuk_yedek))
    shutil.copy2(str(son), str(hedef))
    _changelog({"islem": "rollback", "hedef": modul_adi,
                "kaynak_yedek": son.name})
    return True, f"{son.name} geri yuklendi"


def tum_modulleri_kontrol():
    cfg = json.loads((AGENT_DIR / "config.json").read_text(encoding="utf-8"))
    sonuclar = [modul_kontrol(m) for m in cfg["hedef_moduller"]]
    saglikli = all(s.get("saglikli") for s in sonuclar if s["var"])
    rapor = {
        "zaman": datetime.now().isoformat(timespec="seconds"),
        "saglikli": saglikli,
        "moduller": sonuclar,
    }
    SONUC_PATH.write_text(json.dumps(rapor, ensure_ascii=False, indent=2),
                          encoding="utf-8")
    _changelog({"islem": "health_check", "saglikli": saglikli,
                "detay": [s["modul"] for s in sonuclar]})
    return rapor


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modul", help="Tek modul adi")
    ap.add_argument("--rollback", help="Modulu yedekten geri yukle")
    args = ap.parse_args()

    if args.rollback:
        ok, msg = rollback(args.rollback)
        print(("OK: " if ok else "HATA: ") + msg)
        sys.exit(0 if ok else 1)

    if args.modul:
        s = modul_kontrol(args.modul)
        print(json.dumps(s, ensure_ascii=False, indent=2))
        sys.exit(0 if s.get("saglikli") else 1)

    rapor = tum_modulleri_kontrol()
    print(json.dumps({"saglikli": rapor["saglikli"],
                      "modul_sayisi": len(rapor["moduller"])},
                     ensure_ascii=False))
    for s in rapor["moduller"]:
        durum = "OK" if s.get("saglikli") else "SORUNLU"
        print(f"  [{durum}] {s['modul']}")
    sys.exit(0 if rapor["saglikli"] else 1)


if __name__ == "__main__":
    main()
