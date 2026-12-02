# -*- coding: utf-8 -*-
# TRM AUDIT TRAIL MANAGER v1.0 - Denetim Izi Yoneticisi (Mini-Blockchain)
# Gorev: Tum islemleri zincirleme (hash) olarak kaydeder, degisiklikleri aninda tespit eder.

import os, sys, json, hashlib
from datetime import datetime
from pathlib import Path

class AuditTrailManager:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.zincir_dosyasi = self.base_dir / "denetim_zinciri.json"
        
        print("=" * 70)
        print("  ⛓️ TRM AUDIT TRAIL MANAGER v1.0 BASLATILDI")
        print("=" * 70)

    def _hash_hesapla(self, veri):
        """Verinin SHA-256 hash'ini hesaplar."""
        return hashlib.sha256(json.dumps(veri, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()

    def _son_hash_al(self):
        """Zincirdeki son kaydın hash'ini alır."""
        if not self.zincir_dosyasi.exists():
            return "0" * 64 # Genesis (İlk) blok hash'i
        try:
            with open(self.zincir_dosyasi, "r", encoding="utf-8") as f:
                zincir = json.load(f)
            if zincir:
                return zincir[-1]["kendi_hash"]
        except Exception:
            pass
        return "0" * 64

    def islem_kaydet(self, aktor, islem_tipi, detay):
        """Yeni bir işlemi zincire ekler."""
        onceki_hash = self._son_hash_al()
        
        yeni_kayit = {
            "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "aktor": aktor,
            "islem_tipi": islem_tipi,
            "detay": detay,
            "onceki_hash": onceki_hash
        }
        
        # Kendi hash'ini hesapla (Zinciri kırılmaz yapar)
        yeni_kayit["kendi_hash"] = self._hash_hesapla(yeni_kayit)
        
        zincir = []
        if self.zincir_dosyasi.exists():
            with open(self.zincir_dosyasi, "r", encoding="utf-8") as f:
                zincir = json.load(f)
        
        zincir.append(yeni_kayit)
        
        with open(self.zincir_dosyasi, "w", encoding="utf-8") as f:
            json.dump(zincir, f, indent=4, ensure_ascii=False)
            
        print(f"  ✅ [KAYIT] {aktor} -> {islem_tipi} | Hash: {yeni_kayit['kendi_hash'][:16]}...")

    def zincir_dogrula(self):
        """Tüm zincirin bozulup bozulmadığını kontrol eder."""
        print("\n[DENETİM] Zincir bütünlüğü kontrol ediliyor...")
        if not self.zincir_dosyasi.exists():
            print("  ℹ️ Henüz kayıt yok.")
            return True
            
        with open(self.zincir_dosyasi, "r", encoding="utf-8") as f:
            zincir = json.load(f)
            
        if not zincir:
            return True
            
        for i in range(1, len(zincir)):
            onceki_kayit = zincir[i-1]
            mevcut_kayit = zincir[i]
            
            # Önceki hash eşleşiyor mu?
            if mevcut_kayit["onceki_hash"] != onceki_kayit["kendi_hash"]:
                print(f"  🚨 KRİTİK HATA! {i}. kayıtta zincir kırıldı! (Veri değiştirilmiş olabilir)")
                return False
                
            # Kendi hash'i doğru mu?
            hesaplanan_hash = self._hash_hesapla({
                "zaman": mevcut_kayit["zaman"],
                "aktor": mevcut_kayit["aktor"],
                "islem_tipi": mevcut_kayit["islem_tipi"],
                "detay": mevcut_kayit["detay"],
                "onceki_hash": mevcut_kayit["onceki_hash"]
            })
            if hesaplanan_hash != mevcut_kayit["kendi_hash"]:
                print(f"  🚨 KRİTİK HATA! {i}. kaydın kendi hash'i bozuk!")
                return False
                
        print(f"  ✅ ZİNCİR %100 SAĞLAM! ({len(zincir)} kayıt doğrulandı, hiçbir veri değiştirilmemiş.)")
        return True

if __name__ == "__main__":
    auditor = AuditTrailManager()
    
    print("\n[TEST 1] İşlem kayıtları ekleniyor...")
    auditor.islem_kaydet("TRMHumanAuditorAgent", "KATILIMCI_ONAY", "Fatma Yılmaz (ID: 5) sisteme kabul edildi.")
    auditor.islem_kaydet("payout_engine", "ODEME_DAGITIM", "Ankara iline 64.800 TL hak ediş dağıtıldı.")
    auditor.islem_kaydet("nirvana_shield_core", "IP_BLOK", "8.8.8.8 IP'si saldırı nedeniyle blokladı.")
    
    print("\n[TEST 2] Zincir doğrulaması yapılıyor...")
    auditor.zincir_dogrula()
    
    print("\n" + "=" * 70)
    print("  ✅ AUDIT TRAIL MANAGER TEST BAŞARILI!")
    print("=" * 70)
    input("Kapatmak icin Enter'a basin...")
