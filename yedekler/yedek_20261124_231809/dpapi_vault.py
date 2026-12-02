# -*- coding: utf-8 -*-
# TRM DPAPI GÜVENLİ KASA (Windows Yerel Şifreleme)
# Harici kütüphane gerektirmez, doğrudan Windows Crypt32.dll kullanır.

import ctypes
import json
import os
from pathlib import Path

class DPAPIKasa:
    def __init__(self, kasa_dosyasi="99_Guvenli_Kasa/guvenli_kasa.dat"):
        self.kasa_yolu = Path(kasa_dosyasi)
        self.kasa_yolu.parent.mkdir(parents=True, exist_ok=True)

    def _sifrele(self, veri_bytes):
        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", ctypes.c_ulong), ("pbData", ctypes.POINTER(ctypes.c_char))]
        
        blob_in = DATA_BLOB(len(veri_bytes), ctypes.cast(veri_bytes, ctypes.POINTER(ctypes.c_char)))
        blob_out = DATA_BLOB()
        
        if ctypes.windll.crypt32.CryptProtectData(ctypes.byref(blob_in), "TRM_Vault", None, None, None, 0, ctypes.byref(blob_out)):
            sifreli_veri = ctypes.string_at(blob_out.pbData, blob_out.cbData)
            ctypes.windll.kernel32.LocalFree(blob_out.pbData)
            return sifreli_veri
        raise Exception("Windows DPAPI şifreleme başarısız!")

    def _coz(self, sifreli_bytes):
        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", ctypes.c_ulong), ("pbData", ctypes.POINTER(ctypes.c_char))]
        
        blob_in = DATA_BLOB(len(sifreli_bytes), ctypes.cast(sifreli_bytes, ctypes.POINTER(ctypes.c_char)))
        blob_out = DATA_BLOB()
        
        if ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)):
            cozulmus_veri = ctypes.string_at(blob_out.pbData, blob_out.cbData)
            ctypes.windll.kernel32.LocalFree(blob_out.pbData)
            return cozulmus_veri
        raise Exception("Şifre çözme başarısız! (Dosya bozuk veya farklı bilgisayardan geldi)")

    def kaydet(self, anahtar, deger):
        """Kasaya yeni bir şifre/anahtar ekler veya günceller."""
        kasa_icerigi = {}
        if self.kasa_yolu.exists():
            with open(self.kasa_yolu, "rb") as f:
                kasa_icerigi = json.loads(self._coz(f.read()).decode('utf-8'))
        
        kasa_icerigi[anahtar] = deger
        sifreli_veri = self._sifrele(json.dumps(kasa_icerigi, ensure_ascii=False).encode('utf-8'))
        
        with open(self.kasa_yolu, "wb") as f:
            f.write(sifreli_veri)
        print(f"[OK] '{anahtar}' güvenli kasaya şifreli olarak kaydedildi.")

    def oku(self, anahtar):
        """Kasadan şifreli bir anahtarı okur."""
        if not self.kasa_yolu.exists():
            return None
        try:
            with open(self.kasa_yolu, "rb") as f:
                kasa_icerigi = json.loads(self._coz(f.read()).decode('utf-8'))
            return kasa_icerigi.get(anahtar)
        except Exception as e:
            print(f"[HATA] Kasa okunamadı: {e}")
            return None

# --- TEST MODÜLÜ ---
if __name__ == "__main__":
    print("=" * 60)
    print("  DPAPI GÜVENLİ KASA TESTİ")
    print("=" * 60)
    
    kasa = DPAPIKasa()
    
    # 1. Test verisi kaydet
    test_anahtari = "TELEGRAM_BOT_TOKEN"
    test_degeri = "8686224874:AAEpa_TEST_TOKEN_ORNEGI_12345"
    
    print(f"\n[1] '{test_anahtari}' kasaya şifrelenerek kaydediliyor...")
    kasa.kaydet(test_anahtari, test_degeri)
    
    # 2. Test verisini oku
    print(f"\n[2] '{test_anahtari}' kasadan geri okunuyor...")
    okunan_deger = kasa.oku(test_anahtari)
    
    if okunan_deger == test_degeri:
        print("[BAŞARILI] Şifreleme ve çözme işlemi kusursuz çalıştı!")
        print(f"   Okunan Değer: {okunan_deger}")
    else:
        print("[HATA] Değerler eşleşmedi!")
        
    print("\nNOT: '99_Guvenli_Kasa/guvenli_kasa.dat' dosyasını Not Defteri ile açmayı dene.")
    print("İçinde insan gözüyle okunabilir hiçbir şey bulamayacaksın. Sadece senin bilgisayarın bunu çözebilir.")
    print("=" * 60)
    input("Kapatmak için Enter'a basın...")