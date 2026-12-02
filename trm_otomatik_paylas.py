#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TRM EKOSİSTEM - OTOMATİK ÜRÜN PAYLAŞIM SİSTEMİ
Tek Komutla: Video Üretim + RSS Güncelleme + Metricool Yayınlama
Kullanım: python trm_otomatik_paylas.py "Ürün Adı ve Açıklaması"
"""

import os
import sys
import asyncio
import edge_tts
import requests
import json
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
from PIL import Image

class TRMOtomatikPaylasim:
    def __init__(self):
        self.data_dir = "data"
        self.avatar_dir = os.path.join(self.data_dir, "avatars")
        self.cikti_dir = os.path.join(self.data_dir, "avatar_videolari")
        self.rss_path = os.path.join(self.data_dir, "ariz_ped_rss_feed.xml")
        
        # Metricool API Bilgileri (Panelinizden alın)
        self.metricool_token = os.getenv("METRICOOL_TOKEN", "")
        self.metricool_user_id = os.getenv("METRICOOL_USER_ID", "")
        
        # Klasörleri oluştur
        for d in [self.avatar_dir, self.cikti_dir]:
            if not os.path.exists(d):
                os.makedirs(d)
        
        print("🚀 TRM OTOMATİK PAYLAŞIM SİSTEMİ BAŞLATILIYOR\n")

    def gorsel_kontrol_et(self, foto_yolu):
        """Dosyanın gerçek bir resim olup olmadığını kontrol eder"""
        try:
            with Image.open(foto_yolu) as img:
                img.verify()
            return True
        except Exception:
            return False

    async def seslendirme_uret(self, metin, dosya_adi="ses.mp3"):
        """edge-tts ile ses üretimi"""
        print(f" Seslendirme üretiliyor...")
        ses_yolu = os.path.join(self.data_dir, dosya_adi)
        communicate = edge_tts.Communicate(metin, "tr-TR-AhmetNeural")
        await communicate.save(ses_yolu)
        print(f"✅ Ses dosyası oluşturuldu")
        return ses_yolu

    def video_olustur(self, urun_adi):
        """Avatar fotoğraflarıyla sinematik video üretimi"""
        print("\n Video üretiliyor...")
        
        # Geçerli fotoğrafları bul
        foto_listesi = []
        if os.path.exists(self.avatar_dir):
            for f in sorted(os.listdir(self.avatar_dir)):
                if f.endswith((".jpg", ".png", ".jpeg")):
                    foto_yolu = os.path.join(self.avatar_dir, f)
                    if self.gorsel_kontrol_et(foto_yolu):
                        foto_listesi.append(foto_yolu)
        
        if not foto_listesi:
            print(" Avatar fotoğrafı bulunamadı! data/avatars klasörüne .jpg dosyaları ekleyin.")
            return None
        
        print(f" {len(foto_listesi)} görsel bulundu")
        
        # Ses metni oluştur
        metin = f"{urun_adi}. Doğal koruma ve gün boyu ferahlık sunar. Cilt dostu yumuşaklığı ile ailenizin güvenliği için özel olarak tasarlandı."
        
        # Ses üret
        ses_dosyasi = os.path.join(self.data_dir, "ses.mp3")
        loop = asyncio.get_event_loop()
        loop.run_until_complete(self.seslendirme_uret(metin, "ses.mp3"))
        
        # Video kliplerini oluştur
        ses_klip = AudioFileClip(ses_dosyasi)
        sure_birim = ses_klip.duration / len(foto_listesi)
        
        klipler = []
        for i, foto in enumerate(foto_listesi):
            clip = ImageClip(foto, duration=sure_birim)
            # Sinematik yakınlaşma efekti
            clip = clip.resize(lambda t: 1.0 + (0.05 * (t / sure_birim)))
            clip = clip.set_position("center")
            if i > 0:
                clip = clip.crossfadein(1.0)
            klipler.append(clip)
        
        # Birleştir ve kaydet
        final_video = concatenate_videoclips(klipler, method="compose")
        final_video = final_video.set_audio(ses_klip)
        
        video_yolu = os.path.join(self.cikti_dir, f"TRM_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4")
        print("⚙️ Render alınıyor...")
        final_video.write_videofile(video_yolu, fps=24, codec="libx264", audio_codec="aac", preset="medium", verbose=False, logger=None)
        
        print(f"✅ Video hazır: {video_yolu}")
        return video_yolu

    def rss_guncelle(self, video_yolu):
        """RSS XML dosyasını güncelle"""
        print("\n RSS güncelleniyor...")
        
        if not os.path.exists(self.rss_path):
            print("⚠️ RSS dosyası bulunamadı, oluşturuluyor...")
            # Basit RSS şablonu oluştur
            rss_icerik = '''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">
  <channel>
    <title>TRM Ürün Paylaşımları</title>
    <item>
      <title>Yeni Ürün</title>
    </item>
  </channel>
</rss>'''
            with open(self.rss_path, 'w', encoding='utf-8') as f:
                f.write(rss_icerik)
        
        try:
            tree = ET.parse(self.rss_path)
            root = tree.getroot()
            channel = root.find('channel')
            item = channel.find('item')
            
            if item is not None:
                # Medya enclosure ekle
                enclosure = ET.SubElement(item, 'enclosure')
                enclosure.set('url', f"file://{os.path.abspath(video_yolu)}")
                enclosure.set('type', 'video/mp4')
                
                tree.write(self.rss_path, encoding='utf-8', xml_declaration=True)
                print("✅ RSS güncellendi")
                return True
        except Exception as e:
            print(f"❌ RSS güncelleme hatası: {e}")
        
        return False

    def metricool_yayinla(self, video_yolu, aciklama):
        """Metricool API ile otomatik yayın"""
        print("\n📤 Metricool'a yükleniyor...")
        
        # Metricool API endpoint
        url = "https://api.metricool.com/api/post"
        
        headers = {
            "Authorization": f"Bearer {self.metricool_token}",
            "Content-Type": "application/json"
        }
        
        # Yarın 09:00 için zaman damgası
        yarin = datetime.now() + timedelta(days=1)
        yarin = yarin.replace(hour=9, minute=0, second=0)
        scheduled_time = int(yarin.timestamp() * 1000)  # milisaniye
        
        payload = {
            "text": aciklama,
            "scheduledDate": scheduled_time,
            "platforms": ["instagram", "facebook"],
            "media": [
                {
                    "type": "video",
                    "url": f"file://{os.path.abspath(video_yolu)}"
                }
            ]
        }
        
        try:
            # Nirvana Emniyet Kalkanı: egress allowlist + DNS + rate-limit + circuit breaker
            try:
                import nirvana_emniyet_kalkani as _kalkan
                _kalkanli = True
            except Exception:
                _kalkanli = False
            if _kalkanli:
                response = _kalkan.guvenli_istek(
                    "POST", url, timeout=30, max_deneme=3, dry_run=False,
                    json=payload, headers=headers)
                if response is None:
                    print("❌ Metricool isteği engellendi veya devre kesici açık.")
                    return False
            else:
                response = requests.post(url, json=payload, headers=headers, timeout=30)
            if response.status_code == 200:
                print("✅ Metricool'a başarıyla yüklendi!")
                print(f" Yayınlanma zamanı: {yarin.strftime('%d.%m.%Y %H:%M')}")
                return True
            else:
                print(f"❌ Metricool hatası: {response.status_code}")
                print(f"   {response.text}")
                return False
        except Exception as e:
            print(f"❌ Metricool bağlantı hatası: {e}")
            print(" Metricool API token'ınız doğru mu kontrol edin.")
            return False

    def calistir(self, urun_adi):
        """Ana otomasyon akışı"""
        print("="*60)
        print(f"ÜRÜN: {urun_adi}")
        print("="*60)
        
        # 1. Video üret
        video_yolu = self.video_olustur(urun_adi)
        if not video_yolu:
            print("❌ Video üretimi başarısız!")
            return False
        
        # 2. RSS güncelle
        self.rss_guncelle(video_yolu)
        
        # 3. Metricool'a yükle
        aciklama = f" {urun_adi}\n\nDoğal koruma ve gün boyu ferahlık sunar. Cilt dostu yumuşaklığı ile ailenizin güvenliği için özel olarak tasarlandı.\n\n#ArızPed #DoğalYaşam #CiltDostu #Ferahlık #AiRiZ"
        
        basarili = self.metricool_yayinla(video_yolu, aciklama)
        
        print("\n" + "="*60)
        if basarili:
            print(" İŞLEM TAMAMLANDI!")
            print("✅ Video üretildi")
            print("✅ RSS güncellendi")
            print("✅ Metricool'a yüklendi")
            print("📅 Yarın 09:00'da otomatik yayınlanacak")
        else:
            print("️ Video ve RSS hazır, ancak Metricool yüklemesi başarısız.")
            print("💡 Manuel olarak Metricool'dan yükleyebilirsiniz.")
        print("="*60)
        
        return basarili

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("❌ KULLANIM: python trm_otomatik_paylas.py \"Ürün Adı ve Açıklaması\"")
        print("\nÖrnek:")
        print('  python trm_otomatik_paylas.py "Arız Ped doğal koruma tanıtımı"')
        sys.exit(1)
    
    urun_adi = " ".join(sys.argv[1:])
    sistem = TRMOtomatikPaylasim()
    sistem.calistir(urun_adi)