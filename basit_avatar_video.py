import os
import asyncio
import edge_tts
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
from PIL import Image

class BasitAvatarVideoUretici:
    def __init__(self):
        self.data_dir = "data"
        self.avatar_dir = os.path.join(self.data_dir, "avatars")
        self.cikti_dir = os.path.join(self.data_dir, "avatar_videolari")
        
        if not os.path.exists(self.cikti_dir):
            os.makedirs(self.cikti_dir)

    async def seslendirme_uret(self, metin, dosya_adi="avatar_ses.mp3"):
        print(f"🎤 Seslendirme üretiliyor...")
        ses_yolu = os.path.join(self.data_dir, dosya_adi)
        communicate = edge_tts.Communicate(metin, "tr-TR-AhmetNeural")
        await communicate.save(ses_yolu)
        print(f"✅ Ses dosyası oluşturuldu: {ses_yolu}")
        return ses_yolu

    def gorsel_kontrol_et(self, foto_yolu):
        """Dosyanın gerçek bir resim olup olmadığını kontrol eder"""
        try:
            with Image.open(foto_yolu) as img:
                img.verify() # Resmi doğrula
            return True
        except Exception:
            return False

    def video_olustur(self):
        print("\n🚀 TRM SİNEMATİK VİDEO FABRİKASI BAŞLIYOR")
        
        foto_listesi = []
        if os.path.exists(self.avatar_dir):
            for f in sorted(os.listdir(self.avatar_dir)):
                if f.endswith((".jpg", ".png", ".jpeg")):
                    foto_yolu = os.path.join(self.avatar_dir, f)
                    # Sadece geçerli resimleri ekle
                    if self.gorsel_kontrol_et(foto_yolu):
                        foto_listesi.append(foto_yolu)
                    else:
                        print(f"⚠️ UYARI: '{f}' dosyası bozuk veya gerçek bir resim değil. Atlanıyor.")
        
        if not foto_listesi:
            print("❌ HATA: 'data/avatars' klasöründe geçerli .jpg veya .png dosyası bulunamadı!")
            return

        print(f"📸 {len(foto_listesi)} adet geçerli görsel bulundu.")

        metin = "Ariz Ped. Dogal koruma ve gun boyu ferahlik sunar. Cilt dostu yumusakligi ile ailenizin guvenligi icin ozel olarak tasarlandi."
        ses_dosyasi = os.path.join(self.data_dir, "avatar_ses.mp3")
        
        if not os.path.exists(ses_dosyasi):
            loop = asyncio.get_event_loop()
            loop.run_until_complete(self.seslendirme_uret(metin, "avatar_ses.mp3"))
            
        if not os.path.exists(ses_dosyasi):
            print("❌ Ses dosyası oluşturulamadı.")
            return

        ses_klip = AudioFileClip(ses_dosyasi)
        sure_birim = ses_klip.duration / len(foto_listesi)
        print(f"⏱️ Her görsel ekranda yaklaşık {sure_birim:.1f} saniye kalacak.")

        klipler = []
        for i, foto in enumerate(foto_listesi):
            print(f"  ➕ İşleniyor: {os.path.basename(foto)}")
            try:
                clip = ImageClip(foto, duration=sure_birim)
                clip = clip.resize(lambda t: 1.0 + (0.05 * (t / sure_birim)))
                clip = clip.set_position("center")
                if i > 0:
                    clip = clip.crossfadein(1.0)
                klipler.append(clip)
            except Exception as e:
                print(f"  ❌ HATA: '{os.path.basename(foto)}' işlenirken hata oluştu: {e}. Atlanıyor.")

        if not klipler:
            print("❌ HATA: Hiçbir klip başarıyla oluşturulamadı.")
            return

        print("✂️ Videolar birleştiriliyor ve ses ekleniyor...")
        final_video = concatenate_videoclips(klipler, method="compose")
        final_video = final_video.set_audio(ses_klip)

        cikti_yolu = os.path.join(self.cikti_dir, "TRM_Gercekci_Tanitim.mp4")
        print("⚙️ Render alınıyor (Lütfen bekleyin, 1-2 dakika sürebilir)...")
        final_video.write_videofile(cikti_yolu, fps=24, codec="libx264", audio_codec="aac", preset="medium")
        
        print(f"\n🎉 BAŞARILI! Video hazır: {cikti_yolu}")

if __name__ == "__main__":
    uretici = BasitAvatarVideoUretici()
    uretici.video_olustur()