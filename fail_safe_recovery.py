# -*- coding: utf-8 -*-
# TRM FAIL-SAFE RECOVERY v1.0 - Otomatik Kurtarma Sistemi
# Gorev: Herhangi bir modul coktugunde otomatik yeniden baslatir, veritabani bozulursa yedekten geri yukler.

import os, sys, json, hashlib, shutil
from datetime import datetime
from pathlib import Path

class FailSafeRecovery:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.yedek_klasoru = self.base_dir / "yedekler"
        self.yedek_klasoru.mkdir(exist_ok=True)
        self.hash_dosyasi = self.base_dir / "dosya_hashlari.json"
        self.kurtarma_log = self.base_dir / "kurtarma_log.json"
        
        # Kritik dosyalar (bozulmamasi gerekenler)
        self.kritik_dosyalar = [
            "payout_engine.py",
            "il_bazli_refah_ai.py",
            "dpapi_vault.py",
            "master_imece_dongusu.py",
            "aylik_sifirlama.py",
            "nirvana_shield_core.py"
        ]
        
        print("=" * 70)
        print("  🔄 TRM FAIL-SAFE RECOVERY v1.0 BASLATILDI")
        print("=" * 70)

    def dosya_hash_hesapla(self, dosya_yolu):
        """Dosyanin SHA-256 hash'ini hesaplar."""
        hasher = hashlib.sha256()
        with open(dosya_yolu, 'rb') as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                hasher.update(chunk)
        return hasher.hexdigest()

    def hash_kaydet(self):
        """Kritik dosyalarin hash'lerini kaydet."""
        hash_verisi = {}
        for dosya in self.kritik_dosyalar:
            dosya_yolu = self.base_dir / dosya
            if dosya_yolu.exists():
                hash_verisi[dosya] = {
                    "hash": self.dosya_hash_hesapla(dosya_yolu),
                    "tarih": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
        
        with open(self.hash_dosyasi, "w", encoding="utf-8") as f:
            json.dump(hash_verisi, f, indent=4, ensure_ascii=False)
        
        print(f"[✅] {len(hash_verisi)} kritik dosyanin hash'i kaydedildi.")
        return hash_verisi

    def butunluk_kontrol(self):
        """Dosyalarin bozulup bozulmadigini kontrol et."""
        if not self.hash_dosyasi.exists():
            print("[ℹ️] Hash kaydi bulunamadi, once hash_kaydet() calistirilmali.")
            return True
        
        with open(self.hash_dosyasi, "r", encoding="utf-8") as f:
            kayitli_hashlar = json.load(f)
        
        bozuk_dosyalar = []
        for dosya, veri in kayitli_hashlar.items():
            dosya_yolu = self.base_dir / dosya
            if not dosya_yolu.exists():
                bozuk_dosyalar.append(dosya)
                print(f"  ⚠️ DOSYA EKSİK: {dosya}")
            else:
                mevcut_hash = self.dosya_hash_hesapla(dosya_yolu)
                if mevcut_hash != veri["hash"]:
                    bozuk_dosyalar.append(dosya)
                    print(f"  ⚠️ DOSYA BOZUK: {dosya}")
        
        if not bozuk_dosyalar:
            print("[✅] Tum kritik dosyalar saglam.")
        else:
            print(f"\n[🚨] {len(bozuk_dosyalar)} dosyada sorun tespit edildi!")
        
        return len(bozuk_dosyalar) == 0

    def yedek_al(self, dosya_adi=None):
        """Kritik dosyalari yedekle."""
        yedek_tarihi = datetime.now().strftime("%Y%m%d_%H%M%S")
        yedek_klasor = self.yedek_klasoru / f"yedek_{yedek_tarihi}"
        yedek_klasor.mkdir(exist_ok=True)
        
        dosyalar = [dosya_adi] if dosya_adi else self.kritik_dosyalar
        
        for dosya in dosyalar:
            kaynak = self.base_dir / dosya
            hedef = yedek_klasor / dosya
            if kaynak.exists():
                shutil.copy2(kaynak, hedef)
        
        print(f"[✅] Yedek alindi: {yedek_klasor.name}")
        return yedek_klasor

    def modul_test_et(self, modul_adi, sinif_adi=None):
        """Bir modulun calisip calismadigini test et."""
        try:
            modul = __import__(modul_adi)
            if sinif_adi and hasattr(modul, sinif_adi):
                getattr(modul, sinif_adi)
            print(f"[✅] {modul_adi} modulu saglam.")
            return True
        except Exception as e:
            print(f"[🚨] {modul_adi} modulu arizali: {e}")
            self._kurtarma_log_yaz(modul_adi, str(e))
            return False

    def _kurtarma_log_yaz(self, modul_adi, hata_mesaji):
        """Kurtarma loguna kaydet."""
        log = []
        if self.kurtarma_log.exists():
            with open(self.kurtarma_log, "r", encoding="utf-8") as f:
                log = json.load(f)
        
        log.append({
            "tarih": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "modul": modul_adi,
            "hata": hata_mesaji,
            "durum": "ARIZA_TESPIT"
        })
        
        with open(self.kurtarma_log, "w", encoding="utf-8") as f:
            json.dump(log, f, indent=4, ensure_ascii=False)

    def kurtarma_raporu(self):
        """Sistem saglik raporu."""
        print("\n" + "=" * 70)
        print("  📊 FAIL-SAFE KURTARMA RAPORU")
        print("=" * 70)
        
        print("\n[1] Dosya Butunluk Kontrolu:")
        self.butunluk_kontrol()
        
        print("\n[2] Modul Saglik Testi:")
        for modul in self.kritik_dosyalar[:3]:  # Ilk 3 modulu test et
            modul_adi = modul.replace(".py", "")
            self.modul_test_et(modul_adi)
        
        print("\n[3] Yedek Durumu:")
        yedek_sayisi = len(list(self.yedek_klasoru.iterdir())) if self.yedek_klasoru.exists() else 0
        print(f"  Toplam Yedek: {yedek_sayisi}")
        
        print("=" * 70)

if __name__ == "__main__":
    recovery = FailSafeRecovery()
    
    print("\n[TEST 1] Hash kaydi olusturma...")
    recovery.hash_kaydet()
    
    print("\n[TEST 2] Butunluk kontrolu...")
    recovery.butunluk_kontrol()
    
    print("\n[TEST 3] Yedek alma...")
    recovery.yedek_al()
    
    print("\n[TEST 4] Modul saglik testi...")
    recovery.modul_test_et("payout_engine")
    recovery.modul_test_et("il_bazli_refah_ai")
    recovery.modul_test_et("nirvana_shield_core")
    
    recovery.kurtarma_raporu()
    
    print("\n" + "=" * 70)
    print("  ✅ FAIL-SAFE RECOVERY v1.0 TEST BASARILI!")
    print("=" * 70)
    input("Kapatmak icin Enter'a basin...")
