# -*- coding: utf-8 -*-
"""
YEDEK SİSTEMİ v2.0 — Sosyal İmece güvenli yedekleme
- Doğru dosya yolları: kök *.py, data/*.db, secrets.env, core/, kritik JSON'lar
- Boş/eksik zip koruması: en az 1 dosya ve >1KB zorunlu
- yedekleme_log.json ile backup_disaster_recovery.py ile aynı şema
- Her adım try/except ile izole; asla raise etmez
"""
import os
import json
import zipfile
import hashlib
import glob
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
log = logging.getLogger("yedek_sistemi")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
YEDEK_KLASOR = os.path.join(BASE_DIR, "yedekler")
YEDEK_LOG = os.path.join(BASE_DIR, "yedekleme_log.json")
MAX_DOSYA_BOYUT = 50 * 1024 * 1024  # 50MB üstü atlanır


def _aday_dosyalar():
    """Yedeklenecek dosya listesini gerçek yollarla üretir."""
    adaylar = []
    # 1) Kök .py dosyaları (proje kodu)
    adaylar += glob.glob(os.path.join(BASE_DIR, "*.py"))
    # 2) Kritik veri dosyaları — hem kök hem data/ altında ara
    kritik_isimler = [
        "secrets.env", "yedekleme_log.json", "worker_status.json",
        "nirvana_saglik_raporu.json", "config.json",
        "sales.db", "team_list.csv",  # eski isimler — varsa dahil et
    ]
    for ad in kritik_isimler:
        for kok in (BASE_DIR, os.path.join(BASE_DIR, "data")):
            p = os.path.join(kok, ad)
            if os.path.isfile(p):
                adaylar.append(p)
    # 3) SQLite veritabanları (data/*.db)
    adaylar += glob.glob(os.path.join(BASE_DIR, "data", "*.db"))
    # 4) core/ klasörü
    core_dir = os.path.join(BASE_DIR, "core")
    if os.path.isdir(core_dir):
        for root, _dirs, files in os.walk(core_dir):
            for fn in files:
                if "__pycache__" not in root:
                    adaylar.append(os.path.join(root, fn))
    # 5) Başlatıcılar ve dokümanlar (küçük olanlar)
    for pattern in ("*.bat", "*.ahk"):
        adaylar += glob.glob(os.path.join(BASE_DIR, pattern))
    return sorted(set(adaylar))


def _log_yaz(zaman_damgasi, dosya_adi, boyut_mb, yedek_hash, durum, ek=""):
    """yedekleme_log.json'a backup_disaster_recovery ile aynı şemada kayıt."""
    try:
        log_list = []
        if os.path.exists(YEDEK_LOG):
            try:
                with open(YEDEK_LOG, "r", encoding="utf-8-sig") as f:
                    log_list = json.load(f)
                if not isinstance(log_list, list):
                    log_list = []
            except Exception:
                log_list = []
        kayit = {
            "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "zaman_damgasi": zaman_damgasi,
            "dosya_adi": dosya_adi,
            "boyut_mb": round(boyut_mb, 2),
            "hash": yedek_hash,
            "durum": durum,
        }
        if ek:
            kayit["not"] = ek
        log_list.append(kayit)
        with open(YEDEK_LOG, "w", encoding="utf-8") as f:
            json.dump(log_list, f, indent=4, ensure_ascii=False)
    except Exception as exc:
        log.warning("Yedek logu yazılamadı: %s", exc)


class BackupSystem:
    def __init__(self):
        self.yedek_klasor = YEDEK_KLASOR
        os.makedirs(self.yedek_klasor, exist_ok=True)

    def tam_yedek_al(self):
        """Tam yedek alır. Başarısızsa None döner, asla raise etmez."""
        tarih = datetime.now().strftime("%Y%m%d_%H%M%S")
        yedek_yolu = os.path.join(self.yedek_klasor, f"tam_yedek_{tarih}.zip")
        eklenen = []
        atlanan = 0
        try:
            with zipfile.ZipFile(yedek_yolu, "w", zipfile.ZIP_DEFLATED) as zipf:
                for dosya in _aday_dosyalar():
                    try:
                        if not os.path.isfile(dosya):
                            continue
                        boyut = os.path.getsize(dosya)
                        if boyut == 0 or boyut > MAX_DOSYA_BOYUT:
                            atlanan += 1
                            continue
                        arc = os.path.relpath(dosya, BASE_DIR)
                        zipf.write(dosya, arcname=arc)
                        eklenen.append(arc)
                    except Exception:
                        atlanan += 1
        except Exception as exc:
            log.error("Zip oluşturma hatası: %s", exc)
            _log_yaz(tarih, os.path.basename(yedek_yolu), 0.0, "", "HATA", str(exc)[:120])
            return None

        # --- Boş/eksik zip koruması ---
        try:
            if not eklenen:
                os.remove(yedek_yolu)
                _log_yaz(tarih, os.path.basename(yedek_yolu), 0.0, "", "HATA", "Eklenecek dosya yoktu")
                log.error("Yedek iptal: eklenecek dosya yok")
                return None
            with zipfile.ZipFile(yedek_yolu) as z:
                icerik = z.namelist()
            if len(icerik) != len(eklenen):
                log.warning("Zip bütünlük uyuşmazlığı: %d/%d", len(icerik), len(eklenen))
            boyut = os.path.getsize(yedek_yolu)
            if boyut < 1024:
                os.remove(yedek_yolu)
                _log_yaz(tarih, os.path.basename(yedek_yolu), 0.0, "", "HATA", "Zip çok küçük/boş")
                return None
        except Exception as exc:
            log.error("Zip doğrulama hatası: %s", exc)
            _log_yaz(tarih, os.path.basename(yedek_yolu), 0.0, "", "HATA", "dogrulama:" + exc.__class__.__name__)
            return None

        # Hash + log
        try:
            with open(yedek_yolu, "rb") as f:
                yedek_hash = hashlib.sha256(f.read()).hexdigest()
        except Exception:
            yedek_hash = ""
        boyut_mb = os.path.getsize(yedek_yolu) / (1024 * 1024)
        _log_yaz(tarih, os.path.basename(yedek_yolu), boyut_mb, yedek_hash, "BASARILI",
                 f"{len(eklenen)} dosya, {atlanan} atlandı")
        log.info("Tam yedek oluşturuldu: %s (%.2f MB, %d dosya)", yedek_yolu, boyut_mb, len(eklenen))
        return yedek_yolu


if __name__ == "__main__":
    sonuc = BackupSystem().tam_yedek_al()
    print("YEDEK:", sonuc if sonuc else "BASARISIZ")
