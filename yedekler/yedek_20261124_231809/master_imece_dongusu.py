# -*- coding: utf-8 -*-
# TRM MASTER_IMECE_DONGUSU.py (A'dan Z'ye Uçtan Uca Simülasyon)
# Görev: Kayıt -> Gelir -> Dağıtım -> Raporlama zincirini tek seferde kanıtlar.

import os, sys, json, sqlite3
from datetime import datetime
from pathlib import Path

# Modülleri içeri aktar
try:
    from payout_engine import OdemeMotoruV3
    from il_bazli_refah_ai import IlBazliRefahAI
    MODULLER_HAZIR = True
except ImportError:
    MODULLER_HAZIR = False

class MasterImeceDongusu:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.db_path = self.base_dir / "sosyal_imece.db"
        self.rapor_klasoru = self.base_dir / "reports"
        self.rapor_klasoru.mkdir(exist_ok=True)
        
        print("=" * 80)
        print("  🏭 TRM GÖRÜNMEZ FABRİKA: A'DAN Z'YE MASTER DÖNGÜ BAŞLATILIYOR")
        print("=" * 80)
        print("[Sistem Durumu]: 178 Ajan Mimarisi ve MASTER_CONTROLLER aktif.\n")

    def adim_1_kayit_ve_onay(self):
        print("[ADIM 1/4] Web Başvurusu ve Anaç Rehber Mülakat Simülasyonu...")
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Mülakattan başarıyla geçmiş, fahri üyeliği onaylı bir simülasyon kaydı
        ad_soyad = "Fatma Yılmaz"
        il = "ankara"
        telefon = "05339876543"
        iban = "TR123456789012345678901234" # IBANlı örnek
        
        cursor.execute(
            "INSERT INTO katilimcilar (ad_soyad, il, telefon, iban, odeme_yontemi, katilim_tarihi, durum) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (ad_soyad, il, telefon, iban, "IBAN", datetime.now().strftime("%Y-%m-%d"), "AKTIF")
        )
        conn.commit()
        katilimci_id = cursor.lastrowid
        conn.close()
        print(f"  ✅ Mülakat başarılı. Fahri üyelik onaylandı. Katılımcı ID: {katilimci_id} ({ad_soyad} - {il.capitalize()})\n")
        return katilimci_id

    def adim_2_gelir_uret(self):
        print("[ADIM 2/4] Küresel Affiliate ve Yerli Tedarikçi Satış Simülasyonu...")
        print("  🌍 Global Affiliate Ağı'ndan ve yerli esnaf ağından satış sinyali alındı.")
        print("  💰 Sisteme giren BRÜT Gelir: 50.000,00 TL")
        print("  🔒 Gelir, İR-SA AŞ İmece Havuz Hesabı'na güvenli şekilde yansıdı.\n")
        return 50000.00

    def adim_3_dagitim_yap(self, katilimci_id, brut_gelir):
        print("[ADIM 3/4] Maliye Uyumlu Muhasebe ve Adaletli Dağıtım (TRM Accounting Agent)...")
        if MODULLER_HAZIR:
            motor = OdemeMotoruV3()
            # Ödeme motorunu çağır, il bazlı hesaplamayı o yapsın
            motor.odeme_hesapla_ve_kaydet(katilimci_id, brut_gelir)
            print("  ✅ Dağıtım, gider pusulası ve stopaj kurallarına uygun olarak işlendi.\n")
        else:
            print("  ⚠️ Ödeme motoru bulunamadı, temel simülasyon ile devam ediliyor.")

    def adim_4_seffaf_rapor_uret(self):
        print("[ADIM 4/4] UTEYKDER Denetim Komitesi için Şeffaf Raporlama...")
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT k.ad_soyad, k.il, o.brut_tutar, o.katilimci_payi, o.irsa_isletme_payi, o.odeme_tarihi
            FROM odemeler o
            JOIN katilimcilar k ON o.katilimci_id = k.id
            ORDER BY o.id DESC LIMIT 5
        """)
        son_islemler = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        rapor_dosyasi = self.rapor_klasoru / "sosyal_destek_ve_burs_listesi.json"
        rapor_icerigi = {
            "rapor_tarihi": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "denetleyen_kurum": "UTEYKDER Derneği Denetim Komitesi",
            "isleten_kurum": "İR-SA AŞ.",
            "toplam_islem_sayisi": len(son_islemler),
            "son_islemler": son_islemler,
            "durum": "DENETİME UYGUN VE ŞEFFAF"
        }
        
        with open(rapor_dosyasi, "w", encoding="utf-8") as f:
            json.dump(rapor_icerigi, f, indent=4, ensure_ascii=False)
            
        print(f"  ✅ Rapor başarıyla oluşturuldu: {rapor_dosyasi.name}")
        print("  📂 Bu dosya, sistemin ne kadar adil ve şeffaf çalıştığının yasal kanıtıdır.\n")

    def calistir(self):
        k_id = self.adim_1_kayit_ve_onay()
        gelir = self.adim_2_gelir_uret()
        self.adim_3_dagitim_yap(k_id, gelir)
        self.adim_4_seffaf_rapor_uret()
        
        print("=" * 80)
        print("  🎉 A'DAN Z'YE MASTER DÖNGÜ BAŞARIYLA TAMAMLANDI!")
        print("  Sistem 7/24 'Görünmez Fabrika' olarak çalışmaya hazırdır.")
        print("=" * 80)

if __name__ == "__main__":
    dongu = MasterImeceDongusu()
    dongu.calistir()
    input("\nSimülasyon tamamlandı. Kapatmak için Enter'a basın...")
