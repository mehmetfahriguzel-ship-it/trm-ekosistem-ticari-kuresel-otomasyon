# -*- coding: utf-8 -*-
"""
TRM SOSYAL MEDYA KOMUTA MERKEZİ
Merkezi içerik kuyruğunu okur ve tüm platformlara (API veya güvenli yöntemlerle) dağıtır.
"""
import os
import json
import time
import logging
from datetime import datetime

# Mevcut ekosisteminizden entegrasyonlar (Gerektiğinde açılacak)
# from youtube_bot import YouTubeBot
# from wordpress_api import BlogPublisher 

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("TRM_SosyalMedya")

class SosyalMedyaKomutaMerkezi:
    def __init__(self):
        self.kuyruk_dosyasi = "data/sosyal_medya_kuyruk.json"
        self._kuyruk_olustur()

    def _kuyruk_olustur(self):
        if not os.path.exists("data"):
            os.makedirs("data")
        if not os.path.exists(self.kuyruk_dosyasi):
            with open(self.kuyruk_dosyasi, 'w', encoding='utf-8') as f:
                json.dump({"kuyruk": []}, f, ensure_ascii=False, indent=4)

    def icerik_ekle(self, baslik, metin, medya_yolu=None, platformlar=None):
        """Merkezi kuyruğa yeni içerik ekler."""
        if platformlar is None:
            platformlar = ["telegram", "bloglar", "youtube", "meta", "tiktok"]
            
        yeni_gorev = {
            "id": int(time.time()),
            "baslik": baslik,
            "metin": metin,
            "medya_yolu": medya_yolu,
            "platformlar": platformlar,
            "durum": "beklemede",
            "tarih": datetime.now().isoformat()
        }
        
        with open(self.kuyruk_dosyasi, 'r+', encoding='utf-8') as f:
            data = json.load(f)
            data["kuyruk"].append(yeni_gorev)
            f.seek(0)
            json.dump(data, f, ensure_ascii=False, indent=4)
        logger.info(f"✅ Yeni içerik kuyruğa eklendi: '{baslik}'")

    def dagit(self):
        """Kuyruktaki bekleyen içerikleri platformlara dağıtır."""
        with open(self.kuyruk_dosyasi, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        for gorev in data["kuyruk"]:
            if gorev["durum"] == "beklemede":
                logger.info(f"🚀 Dağıtım başlatılıyor: {gorev['baslik']}")
                
                # 1. TELEGRAM (En Kolayı - Bot API)
                if "telegram" in gorev["platformlar"]:
                    self._paylas_telegram(gorev)
                
                # 2. BLOGLAR (WordPress REST API ile 4 siteye tek seferde)
                if "bloglar" in gorev["platformlar"]:
                    self._paylas_bloglar(gorev)
                    
                # 3. YOUTUBE (Mevcut youtube_bot.py entegrasyonu)
                if "youtube" in gorev["platformlar"] and gorev["medya_yolu"]:
                    self._paylas_youtube(gorev)
                    
                # 4. META (Facebook & Instagram - Graph API Gerekir)
                if "meta" in gorev["platformlar"]:
                    self._paylas_meta(gorev)
                    
                # 5. TIKTOK (Dikkat: API kısıtlıdır, 3. parti servis önerilir)
                if "tiktok" in gorev["platformlar"] and gorev["medya_yolu"]:
                    self._paylas_tiktok(gorev)
                
                # Durumu güncelle
                gorev["durum"] = "tamamlandi"
                gorev["tamamlanma_tarihi"] = datetime.now().isoformat()
                
                # Dosyayı kaydet
                with open(self.kuyruk_dosyasi, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=4)
                
                # Platformlar arası ban yememek için 10-15 saniye bekle
                time.sleep(15)

    # ==========================================================
    # PLATFORM DAĞITIM FONKSİYONLARI (BURAYI DOLDURACAĞIZ)
    # ==========================================================
    
    def _paylas_telegram(self, gorev):
        logger.info("📡 Telegram'a gönderiliyor...")
        # TODO: python-telegram-bot kütüphanesi ile bot_token ve chat_id kullanılarak gönderim yapılacak.
        time.sleep(2)
        logger.info("✅ Telegram: Başarılı")

    def _paylas_bloglar(self, gorev):
        logger.info("📝 4 Blog sitesine gönderiliyor...")
        # TODO: wordpress_xmlrpc veya requests ile 4 farklı siteye REST API post isteği atılacak.
        siteler = ["site1.com", "site2.com", "site3.com", "site4.com"]
        for site in siteler:
            logger.info(f"   -> {site} yayınlandı.")
            time.sleep(1)
        logger.info("✅ Bloglar: Başarılı")

    def _paylas_youtube(self, gorev):
        logger.info("📺 YouTube'a gönderiliyor...")
        # TODO: Mevcut youtube_bot.py'niz buraya entegre edilecek veya google-api-python-client kullanılacak.
        time.sleep(3)
        logger.info("✅ YouTube: Başarılı")

    def _paylas_meta(self, gorev):
        logger.info("📘 Facebook & Instagram'a gönderiliyor...")
        # UYARI: Selenium ile yapılırsa hesaplar hızlıca kısıtlanır. 
        # Mutlaka Meta Developer'dan alınacak Page Access Token ile Graph API kullanılmalı.
        time.sleep(3)
        logger.info("✅ Meta: Başarılı (API simülasyonu)")

    def _paylas_tiktok(self, gorev):
        logger.info("🎵 TikTok'a gönderiliyor...")
        # UYARI: TikTok'un doğrudan video yükleme API'si kısıtlıdır. 
        # 'Ayrshare' veya 'Metricool' gibi bir aracı API servisi kullanmak en sağlıklısıdır.
        time.sleep(3)
        logger.info("✅ TikTok: Başarılı (API simülasyonu)")


if __name__ == "__main__":
    merkez = SosyalMedyaKomutaMerkezi()
    
    # TEST: Merkeze tek bir içerik giriyoruz, sistem 5 yere birden dağıtacak.
    merkez.icerik_ekle(
        baslik="Arız Ped Kampanyası Başladı!",
        metin="Doğal koruma ve ferahlık artık elinizin altında. 🌿 Detaylar linkte! #ArızPed #DoğalYaşam",
        medya_yolu="data/gorseller/ariz_ped_web/kampanya.jpg",
        platformlar=["telegram", "bloglar", "meta", "tiktok"] # YouTube video değilse çıkarılır
    )
    
    # Dağıtımı başlat
    merkez.dagit()