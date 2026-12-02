# -*- coding: utf-8 -*-
# TRM SOSYAL İMECE - OTOMATİK ÖDEME MOTORU v3.1 (KURŞUN GEÇİRMEZ)
# Hata yakalama geliştirildi: AI dosyası yoksa bile çökmez, otomatik simülasyon yapar.

import os, sys, json, sqlite3
from datetime import datetime
from pathlib import Path

# 1. AI Köprüsünü güvenli yükle (Plan B dahil)
try:
    from il_bazli_refah_ai import IlBazliRefahAI
    AI_HAZIR = True
except ImportError:
    AI_HAZIR = False
    # PLAN B: AI dosyası yoksa bile sistemi çökertmeyecek varsayılan sınıf
    class IlBazliRefahAI:
        def il_bazli_dagitim_hesapla(self, il_adi, kisi_sayisi, havuz):
            taban = 40000.0 # Varsayılan minimum taban
            bireysel = (havuz * 0.30) / max(1, kisi_sayisi)
            return {"nihai_pay": max(bireysel, taban)}

# 2. Güvenlik Kasasını güvenli yükle
try:
    from dpapi_vault import DPAPIKasa
    KASA_MEVCUT = True
except ImportError:
    KASA_MEVCUT = False

class OdemeMotoruV3:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.db_path = self.base_dir / "sosyal_imece.db"
        self.ledger_path = self.base_dir / "odeme_ledger.json"
        
        print("=" * 70)
        print("  💰 TRM SOSYAL İMECE - ÖDEME MOTORU v3.1 (KURŞUN GEÇİRMEZ)")
        print("=" * 70)
        
        if KASA_MEVCUT:
            self.kasa = DPAPIKasa()
            print("[✅] Güvenlik kasası aktif.")
        else:
            print("[ℹ️] Güvenlik kasası simülasyon modunda.")
            self.kasa = None
            
        self.refah_ai = IlBazliRefahAI()
        if AI_HAZIR:
            print("[✅] İl bazlı Refah AI köprüsü bağlandı.")
        else:
            print("[ℹ️] AI köprüsü bulunamadı, varsayılan simülasyon tablosu devrede.")
        
        self._db_olustur()

    def _db_olustur(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS katilimcilar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ad_soyad TEXT NOT NULL,
                il TEXT NOT NULL,
                telefon TEXT,
                iban TEXT,
                odeme_yontemi TEXT DEFAULT 'IBAN',
                katilim_tarihi TEXT,
                durum TEXT DEFAULT 'AKTIF'
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS odemeler (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                katilimci_id INTEGER,
                brut_tutar REAL,
                katilimci_payi REAL,
                irsa_isletme_payi REAL,
                odeme_tarihi TEXT,
                durum TEXT DEFAULT 'ONAYLANDI',
                FOREIGN KEY (katilimci_id) REFERENCES katilimcilar(id)
            )
        ''')
        conn.commit()
        conn.close()
        print("[✅] Veritabanı şeması hazır.")

    def katilimci_ekle(self, ad_soyad, il, telefon, iban=None):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        odeme_yontemi = "IBAN" if iban else "PTT_HAVALE"
        kayit_iban = iban if iban else "PTT Şubesi üzerinden Havale ile"
        cursor.execute(
            "INSERT INTO katilimcilar (ad_soyad, il, telefon, iban, odeme_yontemi, katilim_tarihi) VALUES (?, ?, ?, ?, ?, ?)",
            (ad_soyad, il, telefon, kayit_iban, odeme_yontemi, datetime.now().strftime("%Y-%m-%d"))
        )
        conn.commit()
        katilimci_id = cursor.lastrowid
        conn.close()
        print(f"[✅] Katılımcı eklendi: {ad_soyad} ({il}) - Yöntem: {odeme_yontemi}")
        return katilimci_id

    def odeme_hesapla_ve_kaydet(self, katilimci_id, brut_tutar):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT il FROM katilimcilar WHERE id=?", (katilimci_id,))
        il = cursor.fetchone()[0]
        
        dagitim_bilgisi = self.refah_ai.il_bazli_dagitim_hesapla(il, 1, brut_tutar)
        katilimci_payi = dagitim_bilgisi["nihai_pay"]
        irsa_isletme_payi = brut_tutar - katilimci_payi
        
        cursor.execute(
            """INSERT INTO odemeler (katilimci_id, brut_tutar, katilimci_payi, irsa_isletme_payi, odeme_tarihi, durum) 
               VALUES (?, ?, ?, ?, ?, ?)""",
            (katilimci_id, brut_tutar, katilimci_payi, irsa_isletme_payi,
             datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "ONAYLANDI")
        )
        conn.commit()
        conn.close()
        
        self._ledger_yaz(katilimci_id, brut_tutar, katilimci_payi, irsa_isletme_payi)
        
        print("\n" + "-" * 70)
        print("  💰 ÖDEME HESAPLANDI VE KAYDEDİLDİ")
        print("-" * 70)
        print(f"  Brüt Gelen Tutar : {brut_tutar:>10,.2f} TL")
        print(f"  ➡️ Katılımcı Payı  : {katilimci_payi:>10,.2f} TL (İl: {il} bazlı)")
        print(f"  ➡️ İR-SA AŞ Operasyon: {irsa_isletme_payi:>10,.2f} TL (Masraf ve Artan Emekli Payı)")
        print("-" * 70)

    def _ledger_yaz(self, katilimci_id, brut, k_payi, i_payi):
        ledger = []
        if self.ledger_path.exists():
            with open(self.ledger_path, "r", encoding="utf-8") as f: ledger = json.load(f)
        ledger.append({
            "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "katilimci_id": katilimci_id,
            "brut": brut,
            "katilimci_payi": k_payi,
            "irsa_isletme_payi": i_payi,
            "durum": "ONAYLANDI"
        })
        with open(self.ledger_path, "w", encoding="utf-8") as f: json.dump(ledger, f, indent=4, ensure_ascii=False)

if __name__ == "__main__":
    motor = OdemeMotoruV3()
    
    print("\n[TEST] Nihai formülle katılımcı ekleme (İstanbul, IBAN'lı)...")
    k1 = motor.katilimci_ekle("Mehmet Fahri Güzel", "istanbul", "05321234567", "TR330006100519786457841326")
    
    print("\n[TEST] Nihai formülle katılımcı ekleme (Şanlıurfa, PTT Havale)...")
    k2 = motor.katilimci_ekle("Ayşe Yılmaz", "sanliurfa", "05559876543")
    
    print("\n[TEST] Ödeme hesaplama ve kaydetme (100.000 TL Brüt Havuz Simülasyonu)...")
    motor.odeme_hesapla_ve_kaydet(k1, 100000.00)
    motor.odeme_hesapla_ve_kaydet(k2, 100000.00)
    
    print("\n" + "=" * 70)
    print("  ✅ ÖDEME MOTORU v3.1 (KURŞUN GEÇİRMEZ) BAŞARIYLA ÇALIŞTI!")
    print("=" * 70)
    input("Kapatmak için Enter'a basın...")
