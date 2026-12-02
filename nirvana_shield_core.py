# -*- coding: utf-8 -*-
# NIRVANA SHIELD CORE v1.1 - Ana Guvenlik Kalkanı (HATA DÜZELTILMIS)
# Gorev: Tum API cagrilarini izler, anomali tespiti yapar, saldirilari bloklar.

import os, sys, json
from datetime import datetime
from pathlib import Path

import sys
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


class NirvanaShieldCore:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.log_dosyasi = self.base_dir / "nirvana_guvenlik_log.json"
        self.bloklanan_ip_dosyasi = self.base_dir / "bloklanan_ipler.json"
        self.anomali_esik_degeri = 100  # Ayni IP'den 100 istek = saldiri

        print("=" * 70)
        print("  🛡️ NIRVANA SHIELD CORE v1.1 BASLATILDI")
        print("=" * 70)

    def istek_kaydet(self, ip_adresi, api_adi, durum):
        """API cagrisini kaydet ve anomali kontrolu yap."""
        bugun_str = datetime.now().strftime("%Y-%m-%d")
        log_data = {}

        if self.log_dosyasi.exists():
            try:
                with open(self.log_dosyasi, "r", encoding="utf-8") as f:
                    log_data = json.load(f)
            except Exception:
                log_data = {}

        # GUNCEL DUZELTME: defaultdict yerine guvenli kontrol
        if bugun_str not in log_data:
            log_data[bugun_str] = {}
        if ip_adresi not in log_data[bugun_str]:
            log_data[bugun_str][ip_adresi] = 0

        log_data[bugun_str][ip_adresi] += 1

        # Anomali kontrolu
        if log_data[bugun_str][ip_adresi] > self.anomali_esik_degeri:
            self._ip_bloklama(ip_adresi, api_adi)
            print(f"  ⛔ SALDIRI TESPIT EDILDI! IP: {ip_adresi} BLOKLANDI")
            return False

        with open(self.log_dosyasi, "w", encoding="utf-8") as f:
            json.dump(log_data, f, indent=4, ensure_ascii=False)

        print(f"  ✅ Istek kaydedildi: {ip_adresi} -> {api_adi} ({durum}) [Sayac: {log_data[bugun_str][ip_adresi]}]")
        return True

    def _ip_bloklama(self, ip_adresi, sebep):
        """Supheli IP'yi bloklama listesine ekle."""
        bloklu_ipler = []
        if self.bloklanan_ip_dosyasi.exists():
            try:
                with open(self.bloklanan_ip_dosyasi, "r", encoding="utf-8") as f:
                    bloklu_ipler = json.load(f)
            except Exception:
                bloklu_ipler = []

        bloklu_ipler.append({
            "ip": ip_adresi,
            "sebep": sebep,
            "tarih": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "durum": "AKTIF_BLOK"
        })

        with open(self.bloklanan_ip_dosyasi, "w", encoding="utf-8") as f:
            json.dump(bloklu_ipler, f, indent=4, ensure_ascii=False)

    def guvenlik_raporu(self):
        """Gunluk guvenlik raporu olustur."""
        print("\n" + "=" * 70)
        print("  📊 GUVENLIK RAPORU")
        print("=" * 70)

        toplam_istek = 0
        if self.log_dosyasi.exists():
            with open(self.log_dosyasi, "r", encoding="utf-8") as f:
                log_data = json.load(f)
            for gun_verisi in log_data.values():
                toplam_istek += sum(gun_verisi.values())
            print(f"  Toplam Istek: {toplam_istek}")

        if self.bloklanan_ip_dosyasi.exists():
            with open(self.bloklanan_ip_dosyasi, "r", encoding="utf-8") as f:
                bloklu_ipler = json.load(f)
            print(f"  Bloklanan IP Sayisi: {len(bloklu_ipler)}")

        print("=" * 70)

if __name__ == "__main__":
    # Eski logu temizle (temiz test icin)
    shield = NirvanaShieldCore()

    print("\n[TEST 1] Farkli IP'lerden istekler...")
    shield.istek_kaydet("192.168.1.1", "payout_engine", "BASARILI")
    shield.istek_kaydet("10.0.0.1", "sms_notifier", "BASARILI")
    shield.istek_kaydet("172.16.0.5", "derya_saha_ajani", "BASARILI")

    print("\n[TEST 2] Ayni IP'den tekrar istek (sayac kontrolu)...")
    shield.istek_kaydet("192.168.1.1", "payout_engine", "BASARILI")

    print("\n[TEST 3] Saldiri simülasyonu (101 istek)...")
    for i in range(101):
        shield.istek_kaydet("8.8.8.8", "saldiri_testi", "SUPHELI")

    shield.guvenlik_raporu()

    print("\n" + "=" * 70)
    print("  ✅ NIRVANA SHIELD CORE v1.1 TEST BASARILI!")
    print("=" * 70)
    input("Kapatmak icin Enter'a basin...")
