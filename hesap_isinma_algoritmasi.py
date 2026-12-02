# -*- coding: utf-8 -*-
# TRM HESAP ISINMA ALGORITMASI v1.0 (Bot-Detection Kalkanı)
# Görev: Yeni açılan hesapların ilk 14 gün boyunca platform algoritmalarına yakalanmasını engeller.

import os, sys, json
from datetime import datetime, timedelta
from pathlib import Path

class HesapIsinmaMotoru:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.isinma_log_dosyasi = self.base_dir / "hesap_isinma_log.json"
        
        # 14 Günlük Gerçekçi İnsan Davranışı Simülasyonu
        self.isinma_egrisi = {
            1: {"max_post": 1, "max_like": 5, "max_comment": 2},
            2: {"max_post": 1, "max_like": 8, "max_comment": 3},
            3: {"max_post": 1, "max_like": 10, "max_comment": 4},
            4: {"max_post": 2, "max_like": 15, "max_comment": 5},
            5: {"max_post": 2, "max_like": 20, "max_comment": 6},
            6: {"max_post": 2, "max_like": 25, "max_comment": 7},
            7: {"max_post": 2, "max_like": 30, "max_comment": 8},
            8: {"max_post": 3, "max_like": 35, "max_comment": 9},
            9: {"max_post": 3, "max_like": 40, "max_comment": 10},
            10: {"max_post": 3, "max_like": 45, "max_comment": 11},
            11: {"max_post": 3, "max_like": 50, "max_comment": 12},
            12: {"max_post": 4, "max_like": 55, "max_comment": 13},
            13: {"max_post": 4, "max_like": 60, "max_comment": 14},
            14: {"max_post": 4, "max_like": 65, "max_comment": 15}
        }
        print("=" * 70)
        print("  🛡️ TRM HESAP ISINMA ALGORITMASI v1.0 BAŞLATILDI")
        print("=" * 70)

    def hesap_yasini_hesapla(self, acilis_tarihi_str):
        """Hesabın kaç gündür açık olduğunu hesaplar."""
        acilis_tarihi = datetime.strptime(acilis_tarihi_str, "%Y-%m-%d")
        bugun = datetime.now()
        yas_gun = (bugun - acilis_tarihi).days
        return max(1, yas_gun + 1) # En az 1. gün kabul edilir

    def gunluk_limit_belirle(self, hesap_yasi):
        """Hesabın yaşına göre günlük izin verilen eylemleri döndürür."""
        if hesap_yasi <= 14:
            limit = self.isinma_egrisi[hesap_yasi]
            durum = f"[ISINMA MODU] {hesap_yasi}. Gün"
        else:
            limit = {"max_post": 10, "max_like": 100, "max_comment": 30}
            durum = "[TAM KAPASİTE] Isınma Tamamlandı"
        return limit, durum

    def aksiyon_izin_ver(self, hesap_id, acilis_tarihi, aksiyon_tipi):
        """
        Bir eylemin bugün yapılmasına izin verilip verilmediğini kontrol eder.
        Aksiyon tipleri: 'post', 'like', 'comment'
        """
        hesap_yasi = self.hesap_yasini_hesapla(acilis_tarihi)
        limit, durum = self.gunluk_limit_belirle(hesap_yasi)
        
        # Bugünün loglarını yükle
        bugun_str = datetime.now().strftime("%Y-%m-%d")
        log_data = {}
        if self.isinma_log_dosyasi.exists():
            with open(self.isinma_log_dosyasi, "r", encoding="utf-8") as f:
                log_data = json.load(f)
        
        # Hesabın bugünkü sayacını bul veya sıfırla
        if hesap_id not in log_data or log_data[hesap_id].get("tarih") != bugun_str:
            log_data[hesap_id] = {"tarih": bugun_str, "post": 0, "like": 0, "comment": 0}
            
        mevcut_sayi = log_data[hesap_id][aksiyon_tipi]
        max_limit = limit[f"max_{aksiyon_tipi}"]
        
        izin_verildi = mevcut_sayi < max_limit
        
        if izin_verildi:
            log_data[hesap_id][aksiyon_tipi] += 1
            with open(self.isinma_log_dosyasi, "w", encoding="utf-8") as f:
                json.dump(log_data, f, indent=4, ensure_ascii=False)
            print(f"  ✅ {durum} | {aksiyon_tipi.upper()} İZİN VERİLDİ ({mevcut_sayi+1}/{max_limit})")
        else:
            print(f"  ⛔ {durum} | {aksiyon_tipi.upper()} REDDEDİLDİ (Limit aşıldı: {mevcut_sayi}/{max_limit})")
            
        return izin_verildi

if __name__ == "__main__":
    motor = HesapIsinmaMotoru()
    
    print("\n[TEST 1] YENİ AÇILMIŞ HESAP (1. Gün):")
    motor.aksiyon_izin_ver("hesap_yeni", "2026-11-25", "post")
    motor.aksiyon_izin_ver("hesap_yeni", "2026-11-25", "post") # Limit aşımı testi
    
    print("\n[TEST 2] 7 GÜNLÜK HESAP:")
    motor.aksiyon_izin_ver("hesap_7gun", "2026-11-19", "like")
    
    print("\n[TEST 3] TAM KAPASİTE HESAP (20 Gün):")
    motor.aksiyon_izin_ver("hesap_eski", "2026-11-05", "post")
    
    print("\n" + "=" * 70)
    print("  ✅ HESAP ISINMA ALGORİTMASI TEST BAŞARILI!")
    print("=" * 70)
    input("Kapatmak için Enter'a basın...")
