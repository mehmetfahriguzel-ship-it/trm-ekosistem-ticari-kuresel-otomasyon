# -*- coding: utf-8 -*-
import os
from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips

class MontajAjanı:
    def __init__(self):
        self.klip_klasoru = "./data/ai_cikti_gorselleri/"
        self.ses_dosyasi = "./data/tanitim_ses.mp3" # Sizin ses dosyanız
        self.cikti_dosyasi = "./data/final_uzun_video.mp4"

    def uzun_video_olustur(self):
        print("✂️ Montaj Ajanı: Klipler ve ses dosyası birleştiriliyor...")
        
        if not os.path.exists(self.ses_dosyasi):
            print("⚠️ Ses dosyası bulunamadı. Lütfen 'tanitim_ses.mp3' dosyasını data klasörüne koyun.")
            return

        # 1. Ses dosyasını yükle
        ses_klip = AudioFileClip(self.ses_dosyasi)
        toplam_sure = ses_klip.duration
        
        # 2. Üretilen klipleri topla
        klip_dosyalari = sorted([f for f in os.listdir(self.klip_klasoru) if f.endswith('.mp4')])
        if not klip_dosyalari:
            print("❌ Hiç video klibi bulunamadı!")
            return
            
        klipler = [VideoFileClip(os.path.join(self.klip_klasoru, f)) for f in klip_dosyalari]
        
        # 3. Klipleri arka arkaya ekle
        print(f"🎞️ {len(klipler)} adet klip birleştiriliyor...")
        birlesik_video = concatenate_videoclips(klipler, method="compose")
        
        # 4. Videoyu ses süresine göre ayarla
        if birlesik_video.duration < toplam_sure:
            birlesik_video = birlesik_video.loop(duration=toplam_sure)
        else:
            birlesik_video = birlesik_video.subclip(0, toplam_sure)
            
        # 5. Sesi ekle ve render al
        final_video = birlesik_video.set_audio(ses_klip)
        print("⚙️ Render alınıyor (Bu işlem birkaç dakika sürebilir)...")
        final_video.write_videofile(self.cikti_dosyasi, fps=24, codec='libx264', audio_codec='aac')
        
        print(f"✅ MONTAJ TAMAMLANDI! Video hazır: {self.cikti_dosyasi}")
        
        # Belleği temizle
        ses_klip.close()
        birlesik_video.close()
        final_video.close()

if __name__ == "__main__":
    ajan = MontajAjanı()
    ajan.uzun_video_olustur()