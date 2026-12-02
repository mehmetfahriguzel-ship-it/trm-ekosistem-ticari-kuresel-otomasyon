# -*- coding: utf-8 -*-
# TRM SİSTEM NÖBETÇİSİ (AJAN 175) - 7/24 Sağlık Kontrolü
# Bu ajan, sistemin temel bileşenlerinin varlığını ve disk sağlığını denetler.

import os
import sys
import json
import shutil
from datetime import datetime
from pathlib import Path

# Az önce oluşturduğumuz güvenlik kasasını içeri aktar
try:
    from dpapi_vault import DPAPIKasa
    KASA_MEVCUT = True
except ImportError:
    KASA_MEVCUT = False

class SistemNobetcisi:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.rapor_dosyasi = self.base_dir / "sistem_saglik_durumu.json"
        
        # Kontrol edilecek hayati dosyalar
        self.hayati_dosyalar = [
            "app.py",
            "orchestrator_api.py",
            "dpapi_vault.py",
            "imha_et.py"
        ]
        
        # Minimum gerekli disk alanı (MB)
        self.min_disk_mb = 1024  # 1 GB

    def disk_kontrol(self):
        """Sürücüde yeterli boş alan olup olmadığını kontrol eder."""
        try:
            kullanilabilir_bayt = shutil.disk_usage(self.base_dir).free
            kullanilabilir_mb = kullanilabilir_bayt / (1024 * 1024)
            
            if kullanilabilir_mb < self.min_disk_mb:
                return False, f"KRİTİK: Disk alanı tehlikede! Sadece {kullanilabilir_mb:.2f} MB kaldı."
            return True, f"Disk sağlıklı: {kullanilabilir_mb / 1024:.2f} GB boş alan mevcut."
        except Exception as e:
            return False, f"Disk kontrolü hatası: {e}"

    def dosya_kontrol(self):
        """Hayati dosyaların yerinde olup olmadığını kontrol eder."""
        eksik_dosyalar = []
        for dosya in self.hayati_dosyalar:
            if not (self.base_dir / dosya).exists():
                eksik_dosyalar.append(dosya)
        
        if eksik_dosyalar:
            return False, f"EKSİK DOSYALAR TESPİT EDİLDİ: {', '.join(eksik_dosyalar)}"
        return True, "Tüm hayati dosyalar yerinde ve sağlam."

    def saglik_raporu_olustur(self):
        """Tüm kontrolleri yapar ve şifreli/yerel rapor oluşturur."""
        print("=" * 60)
        print("  🛡️  SİSTEM NÖBETÇİSİ (AJAN 175) BAŞLATILIYOR...")
        print("=" * 60)
        
        disk_saglikli, disk_mesaj = self.disk_kontrol()
        dosya_saglikli, dosya_mesaj = self.dosya_kontrol()
        
        genel_durum = "SAĞLIKLI ✅" if (disk_saglikli and dosya_saglikli) else "KRİTİK HATA ❌"
        
        rapor = {
            "zaman_damgasi": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "genel_durum": genel_durum,
            "detaylar": {
                "disk_durumu": disk_mesaj,
                "dosya_durumu": dosya_mesaj,
                "guvenlik_kasasi": "AKTİF" if KASA_MEVCUT else "PASİF"
            }
        }
        
        # Raporu JSON olarak kaydet
        with open(self.rapor_dosyasi, "w", encoding="utf-8") as f:
            json.dump(rapor, f, indent=4, ensure_ascii=False)
            
        print(f"\n[GENEL DURUM] {genel_durum}")
        print(f"  -> {disk_mesaj}")
        print(f"  -> {dosya_mesaj}")
        print(f"  -> Güvenlik Kasası: {'AKTİF' if KASA_MEVCUT else 'PASİF'}")
        print(f"\n[INFO] Rapor kaydedildi: {self.rapor_dosyasi.name}")
        print("=" * 60)

# --- TEST MODÜLÜ ---
if __name__ == "__main__":
    nobetci = SistemNobetcisi()
    nobetci.saglik_raporu_olustur()
    input("\nNöbetçi raporunu tamamladı. Kapatmak için Enter'a basın...")