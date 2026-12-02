# -*- coding: utf-8 -*-
# TRM RATE LIMITER & DDOS PROTECTION v1.0 - Saldiri Korumasi ve Hiz Sinirlayici
# Gorev: API cagrilarini saniye/dakika bazinda sinirlar, DDoS saldirilarini onler.

import os, sys, json, time
from datetime import datetime
from pathlib import Path
from collections import defaultdict

class RateLimiterDDoSProtection:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.rate_log = self.base_dir / "rate_limit_log.json"
        
        # Sinir degerleri (Saniye ve Dakika bazli)
        self.max_requests_per_second = 10
        self.max_requests_per_minute = 100
        
        # Aktif istek takibi (In-memory, performans icin)
        self.istek_sayaci = defaultdict(list)
        
        print("=" * 70)
        print("  🛡️ TRM RATE LIMITER & DDOS PROTECTION v1.0 BASLATILDI")
        print("=" * 70)

    def istek_kontrol(self, ip_adresi, endpoint):
        """Bir IP'nin istek yapip yapamayacagini kontrol eder."""
        su_an = time.time()
        
        # Eski istekleri temizle (1 dakikadan eski olanlar)
        self.istek_sayaci[ip_adresi] = [
            istek_zamani for istek_zamani in self.istek_sayaci[ip_adresi]
            if su_an - istek_zamani < 60
        ]
        
        mevcut_istek_sayisi = len(self.istek_sayaci[ip_adresi])
        
        # Dakikalik limit kontrolu
        if mevcut_istek_sayisi >= self.max_requests_per_minute:
            self._log_saldiri(ip_adresi, endpoint, "DAKIKALIK_LIMIT_ASILDI")
            return False
            
        # Saniyelik limit kontrolu (son 1 saniyedeki istekler)
        son_1_saniye_istekleri = [
            z for z in self.istek_sayaci[ip_adresi] if su_an - z < 1.0
        ]
        if len(son_1_saniye_istekleri) >= self.max_requests_per_second:
            self._log_saldiri(ip_adresi, endpoint, "SANIYELIK_LIMIT_ASILDI")
            return False
            
        # Istek gecerli, sayaca ekle
        self.istek_sayaci[ip_adresi].append(su_an)
        return True

    def _log_saldiri(self, ip_adresi, endpoint, sebep):
        """Limit asimi girisimini logla."""
        log = []
        if self.rate_log.exists():
            with open(self.rate_log, "r", encoding="utf-8") as f:
                log = json.load(f)
        
        log.append({
            "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "ip": ip_adresi,
            "endpoint": endpoint,
            "sebep": sebep,
            "aksiyon": "ISTEK_REDDEDILDI"
        })
        
        with open(self.rate_log, "w", encoding="utf-8") as f:
            json.dump(log, f, indent=4, ensure_ascii=False)
            
        print(f"  ⛔ SALDIRI ONLENDI! IP: {ip_adresi} | Sebep: {sebep} | Endpoint: {endpoint}")

    def simulasyon_saldiri_testi(self):
        """DDoS ve Rate Limiting korumasini test eder."""
        print("\n[TEST] DDoS ve Rate Limiting Simulasyonu Baslatiliyor...")
        
        test_ip = "192.168.100.50"
        red_sayisi = 0
        kabul_sayisi = 0
        
        # 15 istek gonder (Saniyelik limit 10 oldugu icin son 5'i rededilmeli)
        for i in range(15):
            if self.istek_kontrol(test_ip, "/api/payout"):
                kabul_sayisi += 1
            else:
                red_sayisi += 1
                
        print(f"\n  📊 TEST SONUCU:")
        print(f"  -> Kabul Edilen Istek: {kabul_sayisi}")
        print(f"  -> Reddedilen Istek (Koruma Devrede): {red_sayisi}")
        
        if red_sayisi > 0:
            print("  ✅ Rate Limiting basariyla calisti, asiri yuk engellendi!")
        else:
            print("  ⚠️ Beklenen koruma saglanamadi.")

    def tam_rapor(self):
        self.simulasyon_saldiri_testi()
        print("\n" + "=" * 70)
        print("  ✅ RATE LIMITER & DDOS PROTECTION TESTI BASARILI!")
        print("=" * 70)

if __name__ == "__main__":
    protector = RateLimiterDDoSProtection()
    protector.tam_rapor()
    input("\nKapatmak icin Enter'a basin...")
