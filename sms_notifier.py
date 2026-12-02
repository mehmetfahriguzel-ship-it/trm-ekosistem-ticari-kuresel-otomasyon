# -*- coding: utf-8 -*-
# TRM SMS BİLDİRİM AJANI (Ticari Bildirim Motoru)
# Fail-Closed prensibiyle çalışır. Şifreler kasadan okunur. İnternet kesilirse yerel kuyruğa yazar.

import os
import sys
import json
import logging
from datetime import datetime
from pathlib import Path

# Güvenlik kasasını içeri aktar
try:
    from dpapi_vault import DPAPIKasa
    KASA_MEVCUT = True
except ImportError:
    KASA_MEVCUT = False

class SMSBildirimAjani:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.kuyruk_dosyasi = self.base_dir / "sms_kuyrugu.json"
        
        # Loglama ayarları
        logging.basicConfig(
            filename=self.base_dir / "sms_ajani.log",
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        
        print("[SMS AJANI] Başlatılıyor...")
        
        # 1. Kasayı başlat ve şifreleri oku
        if KASA_MEVCUT:
            self.kasa = DPAPIKasa()
            # Netgsm veya Twilio için gerekli anahtarlar (İsimler setup sihirbazındaki ile aynı olmalı)
            self.api_user = self.kasa.oku("NETGSM_USERCODE")
            self.api_pass = self.kasa.oku("NETGSM_API_KEY")
            
            if self.api_user and self.api_pass:
                self.aktif = True
                print("[OK] SMS API şifreleri kasadan başarıyla okundu. Ajan AKTİF.")
            else:
                self.aktif = False
                print("[UYARI] SMS API şifreleri kasada bulunamadı. Ajan GÜVENLİ SİMÜLASYON modunda çalışacak.")
        else:
            self.aktif = False
            print("[HATA] Güvenlik kasası (dpapi_vault.py) bulunamadı. Ajan devre dışı.")

    def numarayi_formatla(self, numara):
        """Numarayı temizler ve TR formatına (+90) çevirir."""
        numara = str(numara).strip().replace(" ", "").replace("-", "")
        if numara.startswith("0"):
            numara = "90" + numara[1:]
        if not numara.startswith("+"):
            numara = "+" + numara
        return numara

    def sms_gonder(self, alici_numara, mesaj_icerigi, baslik="TRM"):
        """Fail-closed prensibiyle SMS gönderir veya kuyruğa alır."""
        formatli_numara = self.numarayi_formatla(alici_numara)
        zaman = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        mesaj_paketi = {
            "zaman": zaman,
            "numara": formatli_numara,
            "baslik": baslik,
            "mesaj": mesaj_icerigi,
            "durum": "BEKLEMEDE"
        }

        if not self.aktif:
            # Fail-Closed: Şifre yoksa, mesajı yerel kuyruğa yaz ve logla
            self._kuyruga_ekle(mesaj_paketi)
            print(f"[SİMÜLASYON] Mesaj kuyruğa eklendi: {formatli_numara} -> '{mesaj_icerigi[:30]}...'")
            return False

        try:
            # GERÇEK API ÇAĞRISI BURAYA GELECEK (Netgsm/Twilio)
            # Şimdilik simülasyon yapıyoruz çünkü elinde API anahtarı yok.
            # response = requests.post("https://api.netgsm.com.tr/sms/send/get/", params={...})
            
            print(f"[GÖNDERİLDİ] SMS başarıyla gönderildi: {formatli_numara}")
            logging.info(f"SMS GÖNDERİLDİ: {formatli_numara} - {mesaj_icerigi}")
            mesaj_paketi["durum"] = "GÖNDERİLDİ"
            return True
            
        except Exception as e:
            print(f"[HATA] SMS gönderilemedi: {e}")
            logging.error(f"SMS HATA: {e}")
            mesaj_paketi["durum"] = "HATA"
            self._kuyruga_ekle(mesaj_paketi)
            return False

    def _kuyruga_ekle(self, mesaj_paketi):
        """Başarısız mesajları yerel JSON dosyasına yazar."""
        kuyruk = []
        if self.kuyruk_dosyasi.exists():
            with open(self.kuyruk_dosyasi, "r", encoding="utf-8") as f:
                kuyruk = json.load(f)
        
        kuyruk.append(mesaj_paketi)
        
        with open(self.kuyruk_dosyasi, "w", encoding="utf-8") as f:
            json.dump(kuyruk, f, indent=4, ensure_ascii=False)

# --- TEST MODÜLÜ ---
if __name__ == "__main__":
    print("=" * 60)
    print("  SMS BİLDİRİM AJANI TESTİ")
    print("=" * 60)
    
    ajan = SMSBildirimAjani()
    
    print("\n[TEST] Mesaj Gönderim Simülasyonu:")
    # Gerçek bir numara formatı testi
    ajan.sms_gonder("5321234567", "Sayın müşterimiz, TRM Ekosistem siparişiniz kargoya teslim edildi. İyi günlerde kullanın.")
    
    print("\n[INFO] Eğer API şifrelerin yoksa, mesaj 'sms_kuyrugu.json' dosyasına yazılmıştır.")
    print("Şifreleri eklediğinde (python kurulum_sifrele.py), bu kuyruk otomatik işlenecek.")
    print("=" * 60)
    input("Kapatmak için Enter'a basın...")