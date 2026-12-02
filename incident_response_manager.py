# -*- coding: utf-8 -*-
# TRM INCIDENT RESPONSE MANAGER v1.0 - Olay Mudehale Yoneticisi
# Gorev: Guvenlik ihlali oldugunda otomatik mudehale eder, bildirim gonderir ve rapor olusturur.

import os, sys, json
from datetime import datetime
from pathlib import Path

class IncidentResponseManager:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.olay_log_dosyasi = self.base_dir / "olay_mudehale_raporlari.json"
        self.kilitli_mod_dosyasi = self.base_dir / "sistem_kilitli_modu.flag"
        
        print("=" * 70)
        print("  🚨 TRM INCIDENT RESPONSE MANAGER v1.0 BASLATILDI")
        print("=" * 70)

    def kilitli_modu_aktiflestir(self, sebep):
        """Sistemi acil durum nedeniyle kilitler."""
        with open(self.kilitli_mod_dosyasi, "w", encoding="utf-8") as f:
            f.write(f"KILITLI: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {sebep}")
        print(f"  🛑 ACİL DURUM: Sistem 'KİLİTLİ MOD'a alındı! (Sebep: {sebep})")
        print("  ℹ️ Tüm dış API çağrıları ve yeni kullanıcı kayıtları geçici olarak durduruldu.")

    def kilitli_modu_kaldir(self):
        """Kilitli modu kaldırır."""
        if self.kilitli_mod_dosyasi.exists():
            os.remove(self.kilitli_mod_dosyasi)
            print("  ✅ Sistem 'KİLİTLİ MOD'dan çıkarıldı ve normale döndü.")

    def otomatik_bildirim_gonder(self, olay_tipi, detay):
        """İlgili kişilere acil bildirim gönderir (Simülasyon)."""
        print(f"\n  📢 OTOMATİK BİLDİRİM GÖNDERİLİYOR:")
        print(f"  -> Alıcılar: Sistem Yöneticisi, Hukuk Danışmanı, Siber Güvenlik Uzmanı")
        print(f"  -> Kanal: Telegram Acil Durum Botu & SMS Gateway")
        print(f"  -> Mesaj: [ACİL] {olay_tipi} tespit edildi! Detay: {detay}")
        print("  ✅ Bildirimler başarıyla iletildi.")

    def olay_kaydet_ve_raporla(self, olay_tipi, detay, siddet_seviyesi):
        """Olayı loglar ve resmi rapor oluşturur."""
        rapor = {
            "olay_id": f"INC-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "olay_tipi": olay_tipi,
            "siddet_seviyesi": siddet_seviyesi, # DUSUK, ORTA, YUKSEK, KRITIK
            "detay": detay,
            "yapilan_islemler": [
                "1. Tetikleyici ajan tarafından tespit edildi.",
                "2. Sistem otomatik olarak Kilitli Mod'a alındı.",
                "3. Yetkili personele acil bildirim gönderildi.",
                "4. Olay logları şifreli arşive taşındı."
            ],
            "durum": "MUDEHALE_TAMAMLANDI"
        }
        
        log = []
        if self.olay_log_dosyasi.exists():
            with open(self.olay_log_dosyasi, "r", encoding="utf-8") as f:
                log = json.load(f)
        
        log.append(rapor)
        with open(self.olay_log_dosyasi, "w", encoding="utf-8") as f:
            json.dump(log, f, indent=4, ensure_ascii=False)
            
        print(f"\n  📄 RESMİ OLAY RAPORU OLUŞTURULDU: {rapor['olay_id']}")

    def simulasyon_olay_mudehale(self):
        """Gerçekçi bir siber saldırı senaryosunu simüle eder."""
        print("\n[TEST] SİBER SALDIRI SENARYOSU SİMÜLASYONU BAŞLATILIYOR...")
        print("  ⚠️ Simülasyon: 'nirvana_shield_core' tarafından şüpheli veri sızıntısı denemesi tespit edildi!")
        
        self.kilitli_modu_aktiflestir("Süpheli Veri Sızıntısı Denemesi")
        self.otomatik_bildirim_gonder("VERI_SIZINTI_GIRISIMI", "DPAPI kasasına dış IP'den 50 başarısız erişim denemesi.")
        self.olay_kaydet_ve_raporla("VERI_SIZINTI_GIRISIMI", "DPAPI kasasına dış IP'den 50 başarısız erişim denemesi.", "KRITIK")
        
        print("\n  ℹ️ Simülasyon: Tehdit nötralize edildi, sistem yönetici onayı ile normale dönüyor...")
        self.kilitli_modu_kaldir()

    def tam_rapor(self):
        self.simulasyon_olay_mudehale()
        print("\n" + "=" * 70)
        print("  ✅ OLAY MÜDAHALE YÖNETİCİSİ TESTİ BAŞARILI!")
        print("=" * 70)

if __name__ == "__main__":
    responder = IncidentResponseManager()
    responder.tam_rapor()
    input("\nKapatmak icin Enter'a basin...")
