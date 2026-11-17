# -*- coding: utf-8 -*-
"""
TRM EKOSİSTEMİ - ÜRETİM MOTORU (v2.0)
Görsel (Midjourney/DALL-E) ve Video (Kling AI) üretimini yönetir.
Üretilen medyayı otomatik olarak RSS beslemesine işler.
"""
import os
import requests
import json
import xml.etree.ElementTree as ET
from datetime import datetime

class UretimMotoru:
    def __init__(self):
        # API Anahtarları (.env dosyasından veya doğrudan buradan okunur)
        self.kling_api_key = os.getenv("KLING_API_KEY", "KLING_API_ANAHTARINIZ_BURAYA")
        self.mj_discord_token = os.getenv("MJ_DISCORD_TOKEN", "MJ_TOKEN_BURAYA")
        
        # Dizin Yapısı (Güvenli yol birleştirme)
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.data_dir = os.path.join(self.base_dir, "data")
        self.media_dir = os.path.join(self.data_dir, "ai_cikti_gorselleri")
        self.rss_path = os.path.join(self.data_dir, "ariz_ped_rss_feed.xml")
        
        # Klasör yoksa oluştur
        if not os.path.exists(self.media_dir):
            os.makedirs(self.media_dir)
            print(f"📁 Medya çıktı klasörü oluşturuldu: {self.media_dir}")

    def gorsel_uret_midjourney(self, prompt):
        """Midjourney/Discord API ile görsel üretir (Mockup/Hazır Yapı)"""
        print(f"🎨 Midjourney'de görsel üretiliyor: {prompt[:40]}...")
        try:
            # GERÇEK ENTEGRASYON: Burada Midjourney API/Discord Webhook isteği atılacak
            # Şimdilik simülasyon:
            filename = f"mj_gorsel_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            filepath = os.path.join(self.media_dir, filename)
            
            # Test için boş bir dosya oluştur (Gerçekte API'den gelen byte'lar yazılır)
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("Görsel verisi buraya gelecek")
                
            print(f"✅ Görsel kaydedildi: {filepath}")
            return {"status": "success", "type": "image", "path": filepath}
        except Exception as e:
            print(f"❌ Görsel üretme hatası: {e}")
            return {"status": "error", "message": str(e)}

    def video_uret_kling_ai(self, prompt, reference_image_path=None):
        """Kling AI API ile video üretir"""
        print(f"🎬 Kling AI'da video üretiliyor...")
        try:
            headers = {
                "Authorization": f"Bearer {self.kling_api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model_name": "kling-v1-master",
                "task_type": "image_to_video" if reference_image_path else "text_to_video",
                "prompt": prompt,
                "duration": "5s",
                "aspect_ratio": "9:16"
            }
            
            # GERÇEK ENTEGRASYON: requests.post("https://api.klingai.com/v1/videos", json=payload, headers=headers)
            # Şimdilik simülasyon:
            filename = f"kling_video_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
            filepath = os.path.join(self.media_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("Video verisi buraya gelecek")
                
            print(f"✅ Video job başlatıldı. Dosya yolu: {filepath}")
            return {
                "status": "processing",
                "job_id": f"kling_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                "path": filepath,
                "estimated_time_seconds": 60
            }
        except Exception as e:
            print(f"❌ Video üretme hatası: {e}")
            return {"status": "error", "message": str(e)}

    def toplu_klip_uret(self, konu, adet=5):
        """Uzun video için birden fazla ardışık klip üretir"""
        print(f"🎞️ '{konu}' için {adet} adet ardışık klip üretimi başlatılıyor...")
        uretilen_klipler = []
        
        for i in range(adet):
            sahne_promptu = f"{konu} - Sahne {i+1}: Sürekli akış, profesyonel ışık, 9:16 format"
            sonuc = self.video_uret_kling_ai(sahne_promptu)
            if sonuc["status"] != "error":
                uretilen_klipler.append(sonuc["path"])
                
        print(f"✅ Toplu üretim tamamlandı. {len(uretilen_klipler)} klip hazır.")
        return uretilen_klipler

    def rss_i_yenile(self, media_path, media_type="video/mp4"):
        """Üretilen medyayı RSS XML dosyasındaki ilk <item> içine <enclosure> olarak ekler"""
        print(f"📝 RSS Beslemesi güncelleniyor: {self.rss_path}")
        
        if not os.path.exists(self.rss_path):
            print("⚠️ RSS dosyası bulunamadı! Lütfen önce RSS dosyasını oluşturun.")
            return False
            
        try:
            # Dosya adını URL formatına çevir (GitHub Raw URL'si olarak varsayalım)
            filename = os.path.basename(media_path)
            github_repo = "Uluslararasi-TRM-Full-Otomasyon-Systems/ariz_ped_rss_feed.xml"
            media_url = f"https://raw.githubusercontent.com/{github_repo}/refs/heads/main/data/{filename}"
            
            # XML'i parse et
            tree = ET.parse(self.rss_path)
            root = tree.getroot()
            
            # İlk <item> etiketini bul
            channel = root.find('channel')
            first_item = channel.find('item')
            
            if first_item is not None:
                # <enclosure> etiketi oluştur
                enclosure = ET.SubElement(first_item, 'enclosure')
                enclosure.set('url', media_url)
                enclosure.set('type', media_type)
                
                # <description> içine de medya bilgisi ekle (Opsiyonel ama iyi olur)
                desc = first_item.find('description')
                if desc is not None and desc.text:
                    desc.text += f"\n\n🎥 [Video/Görsel Eklendi: {filename}]"
                
                # XML'i tekrar kaydet (Pretty Print için)
                import xml.dom.minidom
                xml_str = xml.dom.minidom.parseString(ET.tostring(root, encoding='utf-8')).toprettyxml(indent="  ")
                
                with open(self.rss_path, 'w', encoding='utf-8') as f:
                    # XML declaration'ı tekrar eklemek için
                    f.write('<?xml version="1.0" encoding="utf-8"?>\n')
                    f.write(xml_str[xml_str.find('?>') + 2:]) # İlk satırı atlayıp gerisini yaz
                    
                print(f"✅ RSS dosyasına {media_type} başarıyla eklendi: {media_url}")
                return True
            else:
                print("❌ RSS içinde <item> etiketi bulunamadı.")
                return False
                
        except Exception as e:
            print(f"❌ RSS güncelleme hatası: {e}")
            return False


if __name__ == "__main__":
    print("🚀 TRM Üretim Motoru Test Modunda Başlatılıyor...\n")
    motor = UretimMotoru()
    
    # TEST SENARYOSU:
    # 1. Bir görsel üret (Simülasyon)
    # resim = motor.gorsel_uret_midjourney("Arız Ped paketi tutan kadın, sıcak ışık")
    
    # 2. Uzun video için 3 klip üret (Simülasyon)
    klipler = motor.toplu_klip_uret("Arız Ped Konfor Tanıtımı", adet=3)
    
    # 3. İlk klibi RSS'e ekle
    if klipler:
        motor.rss_i_yenile(klipler[0], media_type="video/mp4")
        
    print("\n✅ Üretim Motoru testleri başarıyla tamamlandı.")