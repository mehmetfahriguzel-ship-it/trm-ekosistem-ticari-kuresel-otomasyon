import os
import random
from datetime import datetime
from moviepy.editor import VideoFileClip, ImageClip, AudioFileClip, concatenate_videoclips, CompositeVideoClip, TextClip, ColorClip

class TRMYerelVideoUretici:
    def __init__(self):
        self.data_dir = "./data"
        self.arsiv_dir = "../SOSYAL _IMECE/yedeklerim_arsiv" # Yedeklerim arşiviniz
        self.ses_dosyasi = os.path.join(self.data_dir, "tanitim_ses.mp3")
        self.cikti_dosyasi = os.path.join(self.data_dir, "TRM_Yerel_Uzun_Video.mp4")

    def medya_topla(self):
        print("📂 TRM Yerel Arşiv ve Data klasöründen medya toplanıyor...")
        medyalar = []
        
        # 1. Data klasöründeki videolar
        if os.path.exists(os.path.join(self.data_dir, "ai_cikti_gorselleri")):
            for f in os.listdir(os.path.join(self.data_dir, "ai_cikti_gorselleri")):
                if f.endswith((".mp4", ".mov")):
                    medyalar.append(os.path.join(self.data_dir, "ai_cikti_gorselleri", f))
                    
        # 2. Yedeklerim Arşivindeki videolar ve görseller
        for klasor in ["videolar", "gorseller"]:
            yol = os.path.join(self.arsiv_dir, klasor)
            if os.path.exists(yol):
                for f in os.listdir(yol):
                    if f.endswith((".mp4", ".mov", ".jpg", ".png", ".jpeg")):
                        medyalar.append(os.path.join(yol, f))
                        
        print(f"✅ Toplam {len(medyalar)} adet yerel medya dosyası bulundu.")
        return medyalar

    def gorseli_hareketlendir(self, img_path, sure=5):
        """Görsellere sinematik Ken Burns (Yakınlaşma/Uzaklaşma) efekti verir"""
        clip = ImageClip(img_path, duration=sure)
        # Rastgele yakınlaşma veya uzaklaşma efekti
        zoom_in = random.choice([True, False])
        if zoom_in:
            clip = clip.resize(lambda t: 1 + 0.1 * (t / sure))
        else:
            clip = clip.resize(lambda t: 1.1 - 0.1 * (t / sure))
        return clip.set_position("center")

    def montaj_yap(self, medya_listesi):
        print("✂️ TRM Montaj Ajanı devrede: Sinematik birleştirme başlıyor...")
        
        if not os.path.exists(self.ses_dosyasi):
            print("⚠️ UYARI: Ses dosyası bulunamadı. Lütfen edge-tts ile oluşturun.")
            return
            
        ses_klip = AudioFileClip(self.ses_dosyasi)
        hedef_sure = ses_klip.duration
        print(f"🎯 Hedef video süresi: {hedef_sure:.1f} saniye")

        klipler = []
        toplam_sure = 0
        
        # Medyaları hedef süreye ulaşana kadar ekle
        for i, medya in enumerate(medya_listesi * 10): # Listeyi döngüsel kullan
            if toplam_sure >= hedef_sure:
                break
                
            if medya.endswith((".jpg", ".png", ".jpeg")):
                # Görselse, 5 saniyelik sinematik klip yap
                clip = self.gorseli_hareketlendir(medya, sure=5)
            else:
                # Videoysa, olduğu gibi al (maksimum 10 saniye)
                try:
                    clip = VideoFileClip(medya).subclip(0, min(10, VideoFileClip(medya).duration))
                except Exception:
                    continue # Bozuk videoyu atla
                    
            # Yumuşak geçiş (Crossfade) ekle
            if len(klipler) > 0:
                clip = clip.crossfadein(1.0)
                
            klipler.append(clip)
            toplam_sure += clip.duration

        print(f"🎞️ {len(klipler)} parça birleştiriliyor...")
        final_video = concatenate_videoclips(klipler, method="compose")
        
        # Videoyu tam ses süresine eşitle
        if final_video.duration < hedef_sure:
            final_video = final_video.loop(duration=hedef_sure)
        else:
            final_video = final_video.subclip(0, hedef_sure)
            
        # Sesi ekle
        final_video = final_video.set_audio(ses_klip)
        
        print("⚙️ Render alınıyor (Lütfen bekleyin, bu işlem kaliteye göre 1-5 dk sürebilir)...")
        final_video.write_videofile(
            self.cikti_dosyasi, 
            fps=24, 
            codec="libx264", 
            audio_codec="aac",
            preset="medium", # Hız/Kalite dengesi
            threads=4 # Bilgisayarınızın çekirdek sayısına göre artırılabilir
        )
        
        # Belleği temizle
        ses_klip.close()
        final_video.close()
        for c in klipler:
            c.close()
            
        print(f"\n🎉 BAŞARILI! TRM Yerel Uzun Video hazır: {self.cikti_dosyasi}")

if __name__ == "__main__":
    print("🚀 TRM YEREL VİDEO ÜRETİM SİSTEMİ BAŞLATILIYOR")
    uretici = TRMYerelVideoUretici()
    medyalar = uretici.medya_topla()
    if len(medyalar) > 0:
        uretici.montaj_yap(medyalar)
    else:
        print("❌ HATA: İşlenecek medya dosyası bulunamadı. Lütfen data/ai_cikti_gorselleri veya yedeklerim_arsiv klasörlerine .mp4 veya .jpg dosyaları ekleyin.")
