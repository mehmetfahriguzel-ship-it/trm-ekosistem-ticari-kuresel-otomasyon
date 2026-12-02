# -*- coding: utf-8 -*-
# TRM GÖREVİMİZ TEHLİKE: GÜVENLİ İMHA PROTOKOLÜ v2.0
# KULLANIM: 
#   python imha_et.py --test    (HİÇBİR ŞEY SİLMEZ, sadece ne sileceğini gösterir)
#   python imha_et.py --gercek  (KALICI İMHA, ÇİFT ONAY İSTER)

import os
import sys
import time
import shutil
from pathlib import Path

def guvenli_sil(dosya_yolu):
    if os.path.isfile(dosya_yolu):
        try:
            boyut = os.path.getsize(dosya_yolu)
            if boyut > 0:
                with open(dosya_yolu, "wb") as f:
                    f.write(b'\0' * boyut)  # İçini sıfırlarla doldur
            os.remove(dosya_yolu)
            return True
        except Exception:
            return False
    return False

def hedefleri_listele(base_dir):
    hedefler = []
    kasa = base_dir / "99_Guvenli_Kasa"
    if kasa.exists():
        hedefler.append(f"KASA KLASORU: {kasa}")
    
    dbler = ["trm_veritabani.db", "trm_veritabani.db-shm", "trm_veritabani.db-wal",
             "trm_dashboard.db", "trm_kuyruk.db", "trm_enterprise_ledger.db",
             "trm_immutable_ledger.db", "database.db", "security_audit_log.db"]
    for db in dbler:
        if (base_dir / db).exists():
            hedefler.append(f"VERITABANI: {db}")
    return hedefler

def main():
    base_dir = Path(__file__).resolve().parent
    mod = sys.argv[1].lower() if len(sys.argv) > 1 else ""

    print("=" * 60)
    print("  GÖREVİMİZ TEHLİKE: İMHA PROTOKOLÜ v2.0")
    print("=" * 60)

    hedefler = hedefleri_listele(base_dir)
    if not hedefler:
        print("\n[INFO] İmha edilecek hedef bulunamadı. Sistem zaten temiz.")
        return

    print(f"\nBulunan {len(hedefler)} hedef:")
    for h in hedefler:
        print(f"  - {h}")

    if mod == "--test":
        print("\n[TEST MODU] HİÇBİR ŞEY SİLİNMEDİ. Sadece önizleme yapıldı.")
        print("Gerçek imha için: python imha_et.py --gercek")
        return

    if mod != "--gercek":
        print("\n[DURDURULDU] Güvenlik kuralı: Bu script artık tek tuşla çalışmıyor.")
        print("Kullanım: python imha_et.py --test   (önizleme)")
        print("Kullanım: python imha_et.py --gercek (kalıcı imha, ÇİFT ONAY ister)")
        return

    print("\n" + "-" * 60)
    print("⚠️  ÇİFT ONAY GEREKLİ")
    onay1 = input("1. onay - Tam olarak 'IMHA' yazın: ").strip()
    if onay1 != "IMHA":
        print("[İPTAL] 1. onay başarısız.")
        return
    
    onay2 = input("2. onay - Tam olarak 'EVET KESINLIKLE' yazın: ").strip()
    if onay2 != "EVET KESINLIKLE":
        print("[İPTAL] 2. onay başarısız.")
        return

    print("\n⏳ 5... 4... 3... 2... 1... 💥")
    time.sleep(1)

    kasa = base_dir / "99_Guvenli_Kasa"
    if kasa.exists():
        shutil.rmtree(kasa, ignore_errors=True)
        print("[1/3] Güvenlik kasası yok edildi.")

    dbler = ["trm_veritabani.db", "trm_veritabani.db-shm", "trm_veritabani.db-wal",
             "trm_dashboard.db", "trm_kuyruk.db", "trm_enterprise_ledger.db",
             "trm_immutable_ledger.db", "database.db", "security_audit_log.db"]
    for db in dbler:
        guvenli_sil(base_dir / db)
    print("[2/3] Veritabanları güvenli şekilde silindi.")

    guvenli_sil(Path(__file__).resolve())
    print("[3/3] İmha scripti kendini yok etti.")
    print("\n✅ İMHA TAMAMLANDI. SİSTEM TEMİZ.")

if __name__ == "__main__":
    main()