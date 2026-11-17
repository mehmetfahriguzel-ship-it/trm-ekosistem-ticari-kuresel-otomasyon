# -*- coding: utf-8 -*-
"""
TRM ORCHESTRATOR v2 - Ana Koordinatör
Prompt al → AI üret → Playwright RPA ile yayınla
Kullanım: python trm_orchestrator.py "Ürün adı ve açıklama"
"""

import sys
import os
import asyncio
import edge_tts
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
from PIL import Image
from datetime import datetime

class TRMOrchestrator:
    def __init__(self):
        self.data_dir = "data"
        self.avatar_dir = os.path.join(self.data_dir, "avatars")
        self.cikti_dir = os.path.join(self.data_dir, "avatar_videolari")
        
        # Metricool bilgileri (Environment variable'dan oku)
        self.metricool_email = os.getenv("METRICOOL_EMAIL", "trendurunlermarket@gmail.com")
        self.metricool_password = os.getenv("METRICOOL_PASSWORD", "")
        
        # Klasörleri oluştur
        for d in [self.avatar_dir, self.cikti_dir]:
            if not os.path.exists(d):
                os.makedirs(d)
        
        print("🚀 TRM ORCHESTRATOR v2 BAŞLATILIYOR\n")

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
        print(f"🎤 Seslendirme üretiliyor...")
        ses_yolu = os.path.join(self.data_dir, dosya_adi)
        communicate = edge_tts.Communicate(metin, "tr-TR-AhmetNeural")
        await communicate.save(ses_yolu)
        print(f"✅ Ses dosyası oluşturuldu")
        return ses_yolu

    def video_olustur(self, urun_adi):
        """Avatar fotoğraflarıyla sinematik video üretimi"""
        print("\n🎬 Video üretiliyor...")
        
        # Geçerli fotoğrafları bul
        foto_listesi = []
        if os.path.exists(self.avatar_dir):
            for f in sorted(os.listdir(self.avatar_dir)):
                if f.endswith((".jpg", ".png", ".jpeg")):
                    foto_yolu = os.path.join(self.avatar_dir, f)
                    if self.gorsel_kontrol_et(foto_yolu):
                        foto_listesi.append(foto_yolu)
        
        if not foto_listesi:
            print("❌ Avatar fotoğrafı bulunamadı! data/avatars klasörüne .jpg dosyaları ekleyin.")
            return None
        
        print(f"📸 {len(foto_listesi)} görsel bulundu")
        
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

    async def rpa_yayinla(self, video_yolu, urun_adi):
        """Playwright ile Metricool'a otomatik yükleme ve yayınlama"""
        print("\n🤖 RPA Botu devreye giriyor...")
        
        if not self.metricool_password:
            print("⚠️ Metricool şifresi bulunamadı!")
            print("💡 Şifreyi ayarlamak için:")
            print("   setx METRICOOL_PASSWORD \"sifreniz\"")
           