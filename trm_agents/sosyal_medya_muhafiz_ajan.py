# -*- coding: utf-8 -*-
"""
TRM Sosyal Medya Sağlık ve Uyum Muhafız Ajanı (Sentinel Social Agent)
Görevi: Hesap kilitlenmelerini, shadowban'ları ve API limit ihlallerini önlemek.
"""
import time
import logging
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("TRM_MuhafizAjan")

class SosyalMedyaMuhafizAjan:
    def __init__(self):
        self.aktif_hesaplar = {}  # Hesap bazlı son paylaşım zamanları
        self.kilitli_hesaplar = set()  # Acil durumda kilitlenen hesaplar
        self.spam_tetikleyicileri = [
            "takip et", "beğen", "yorum yap", "link bio", "dm", "kazandınız", 
            "bedava", "tıkla", "hemen al", "!!!", "???", "₺₺₺"
        ]
        self.gunluk_limitler = {
            "instagram": 10,  # Güvenli bölge (API ile bile olsa)
            "facebook": 20,
            "tiktok": 15,
            "youtube": 5,
            "twitter": 50
        }

    def icerik_guvenlik_taramasi(self, metin, platform):
        """Paylaşımdan önce metni spam ve shadowban riskine karşı tarar."""
        risk_skoru = 0
        tespitler = []
        
        # 1. Yasaklı Kelime/Emoji Kontrolü
        for kelime in self.spam_tetikleyicileri:
            if kelime.lower() in metin.lower():
                risk_skoru += 10
                tespitler.append(f"Spam tetikleyicisi: '{kelime}'")
                
        # 2. Aşırı Hashtag Kontrolü
        hashtag_sayisi = metin.count('#')
        if hashtag_sayisi > 15:
            risk_skoru += 20
            tespitler.append(f"Aşırı hashtag ({hashtag_sayisi})")
            
        # 3. Büyük Harf Çığlığı
        if metin.isupper() and len(metin) > 50:
            risk_skoru += 15
            tespitler.append("Tamamı büyük harf (Spam algısı)")

        if risk_skoru > 20:
            return False, tespitler
        return True, []

    def hiz_siniri_kontrolu(self, hesap_id, platform):
        """Aynı hesaptan art arda hızlı paylaşımı engeller (Rate Limit Kalkanı)."""
        if hesap_id in self.kilitli_hesaplar:
            return False, "HESAP KİLİTLİ! Muhafız Ajan paylaşımı durdurdu."

        son_paylasim = self.aktif_hesaplar.get(hesap_id)
        if son_paylasim:
            # Platform bazlı minimum bekleme süreleri (Saniye)
            min_bekleme = {"instagram": 180, "facebook": 120, "tiktok": 300, "youtube": 600, "twitter": 60}
            sure = min_bekleme.get(platform, 120)
            
            if (datetime.now() - son_paylasim).seconds < sure:
                return False, f"Hız sınırı ihlali! {sure} saniye beklenmeli."
                
        return True, "Güvenli."

    def acil_durum_fren_sistemi(self, hesap_id, hata_mesaji):
        """Eğer platform CAPTCHA veya 2FA isterse hesabı anında kilitler."""
        tehlikeli_sinyaller = ["captcha", "2fa", "doğrulama", "şüpheli giriş", "checkpoint", "rate limit", "429"]
        
        if any(sinyal in hata_mesaji.lower() for sinyal in tehlikeli_sinyaller):
            self.kilitli_hesaplar.add(hesap_id)
            logger.critical(f"🚨 ACİL DURUM! {hesap_id} hesabı tehlike sinyali verdi ({hata_mesaji}). Hesap Muhafız tarafından KİLİTLENDİ!")
            return True # Fren yapıldı
        return False

    def paylasim_izni_ver(self, hesap_id, platform, metin):
        """Ana kapı: Diğer ajanlar buradan izin almadan paylaşım yapamaz."""
        logger.info(f"🛡️ Muhafız Ajan: {hesap_id} ({platform}) için izin kontrol ediliyor...")
        
        # 1. İçerik Taraması
        guvenli, tespitler = self.icerik_guvenlik_taramasi(metin, platform)
        if not guvenli:
            return False, f"İçerik güvensiz: {', '.join(tespitler)}"
            
        # 2. Hız Sınırı Taraması
        hiz_guvenli, hiz_mesaj = self.hiz_siniri_kontrolu(hesap_id, platform)
        if not hiz_guvenli:
            return False, hiz_mesaj
            
        # İzin verildi, zamanı kaydet
        self.aktif_hesaplar[hesap_id] = datetime.now()
        return True, "Paylaşım onaylandı."

# ==========================================================
# TEST VE ENTEGRASYON
# ==========================================================
if __name__ == "__main__":
    muhafiz = SosyalMedyaMuhafizAjan()
    
    # Örnek 1: Güvenli Paylaşım
    izin, mesaj = muhafiz.paylasim_izni_ver("trend_urunler_ig", "instagram", "Yeni ürünümüz Arız Ped stokta! 🌿 #ArızPed #DoğalYaşam")
    print(f"Test 1: {izin} - {mesaj}")
    
    # Örnek 2: Spam İçerik (Reddedilmeli)
    izin, mesaj = muhafiz.paylasim_izni_ver("trend_urunler_ig", "instagram", "HEMEN TIKLA TAKİP ET BEĞEN!!! #a #b #c #d #e #f #g #h #i #j #k #l #m #n #o #p #q")
    print(f"Test 2: {izin} - {mesaj}")
    
    # Örnek 3: Acil Durum Freni
    muhafiz.acil_durum_fren_sistemi("trend_urunler_ig", "Instagram: CAPTCHA doğrulaması gerekiyor.")
    izin, mesaj = muhafiz.paylasim_izni_ver("trend_urunler_ig", "instagram", "Normal bir paylaşım.")
    print(f"Test 3 (Kilitli Hesap): {izin} - {mesaj}")