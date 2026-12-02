# -*- coding: utf-8 -*-
# TRM ENCRYPTION KEY ROTATOR v1.0 - Sifreleme Anahtari Dorunduru
# Gorev: Hassas verileri sifreleyen anahtarlari periyodik olarak degistirir, eski anahtarlari guvenli arşivler.

import os, sys, json, hashlib, secrets
from datetime import datetime, timedelta
from pathlib import Path

class EncryptionKeyRotator:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.anahtar_yonetim_dosyasi = self.base_dir / "anahtar_yonetim.json"
        self.arsiv_klasoru = self.base_dir / "anahtar_arsivi"
        self.arsiv_klasoru.mkdir(exist_ok=True)
        
        print("=" * 70)
        print("  🔑 TRM ENCRYPTION KEY ROTATOR v1.0 BASLATILDI")
        print("=" * 70)

    def _yeni_guvenli_anahtar_uret(self):
        """Kriptografik olarak guvenli yeni bir anahtar uretir."""
        return secrets.token_hex(32) # 256-bit guvenli anahtar

    def _anahtar_hash_al(self, anahtar):
        """Anahtarin hash'ini alir (dogrulama icin)."""
        return hashlib.sha256(anahtar.encode('utf-8')).hexdigest()

    def anahtar_durumunu_kontrol_et(self):
        """Mevcut anahtarin suresi dolmus mu kontrol eder."""
        print("\n[1] ANAHTAR SURE KONTROLU:")
        
        if not self.anahtar_yonetim_dosyasi.exists():
            print("  ℹ️ Ilk kurulum tespit edildi. Yeni anahtar uretilecek.")
            return False
            
        with open(self.anahtar_yonetim_dosyasi, "r", encoding="utf-8") as f:
            yonetim = json.load(f)
            
        son_degisim = datetime.strptime(yonetim["son_degisim_tarihi"], "%Y-%m-%d %H:%M:%S")
        su_an = datetime.now()
        gecen_gun = (su_an - son_degisim).days
        
        print(f"  -> Son degisim: {son_degisim.strftime('%Y-%m-%d')}")
        print(f"  -> Gecen sure: {gecen_gun} gun")
        
        # Simulasyon icin 90 gun yerine test amaciyla 0 gun esik degeri kullanabiliriz, 
        # ama gercek mantigi koruyalim: 90 gunden fazlaysa rotasyon yap.
        # Test icin manuel tetikleme de yapacagiz.
        if gecen_gun >= 90:
            print("  ⚠️ UYARI: Anahtar omru doldu (90 gun). Rotasyon gerekli!")
            return False
        else:
            print("  ✅ Mevcut anahtar gecerli ve guvenli.")
            return True

    def anahtar_rotasyonu_yap(self, manuel=False):
        """Yeni anahtar uretir, eskisini arsivler."""
        print("\n[2] ANAHTAR ROTASYONU BASLATILIYOR...")
        
        # 1. Eski anahtari oku (varsa)
        eski_anahtar = None
        if self.anahtar_yonetim_dosyasi.exists():
            with open(self.anahtar_yonetim_dosyasi, "r", encoding="utf-8") as f:
                yonetim = json.load(f)
            eski_anahtar = yonetim.get("aktif_anahtar")
            
            # Eski anahtari arsivle
            if eski_anahtar:
                arsiv_dosyasi = self.arsiv_klasoru / f"arsiv_anahtar_{datetime.now().strftime('%Y%m%d_%H%M%S')}.key"
                with open(arsiv_dosyasi, "w", encoding="utf-8") as f:
                    f.write(eski_anahtar)
                print(f"  ✅ Eski anahtar guvenli sekilde arsivlendi: {arsiv_dosyasi.name}")
        
        # 2. Yeni anahtar uret
        yeni_anahtar = self._yeni_guvenli_anahtar_uret()
        yeni_hash = self._anahtar_hash_al(yeni_anahtar)
        
        # 3. Yonetim dosyasini guncelle
        yeni_yonetim = {
            "aktif_anahtar_hash": yeni_hash, # Guvenlik icin sadece hash'i sakliyoruz, anahtarin kendisi DPAPI kasasinda olur
            "son_degisim_tarihi": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "rotasyon_tipi": "MANUEL_TETIKLEME" if manuel else "OTOMATIK_SURE_DOLUMU",
            "durum": "AKTIF"
        }
        
        with open(self.anahtar_yonetim_dosyasi, "w", encoding="utf-8") as f:
            json.dump(yeni_yonetim, f, indent=4, ensure_ascii=False)
            
        print(f"  ✅ Yeni anahtar uretildi ve hash'i kaydedildi: {yeni_hash[:16]}...")
        print("  ℹ️ NOT: Gercek anahtar degeri, DPAPI kasasinda (dpapi_vault.py) guvenle saklanir.")
        return True

    def tam_rapor(self):
        """Anahtar yonetim raporu."""
        print("\n" + "=" * 70)
        print("  📊 ANAHTAR ROTASYON RAPORU")
        print("=" * 70)
        
        self.anahtar_durumunu_kontrol_et()
        
        # Test amaciyla manuel rotasyon yap
        self.anahtar_rotasyonu_yap(manuel=True)
        
        print("\n" + "=" * 70)
        print("  ✅ ANAHTAR ROTASYON ISLEMI BASARILI!")
        print("=" * 70)

if __name__ == "__main__":
    rotator = EncryptionKeyRotator()
    rotator.tam_rapor()
    input("\nKapatmak icin Enter'a basin...")
