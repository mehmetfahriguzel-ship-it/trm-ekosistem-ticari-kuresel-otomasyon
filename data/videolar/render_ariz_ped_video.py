import os
import subprocess
from datetime import datetime

class TRMAvatarVideoUretici:
    def __init__(self):
        self.data_dir = "./data"
        self.avatar_dir = os.path.join(self.data_dir, "avatars")
        self.ses_dir = os.path.join(self.data_dir, "seslendirmeler")
        self.cikti_dir = os.path.join(self.data_dir, "avatar_videolari")
        self.sadtalker_path = "../SadTalker"
        
        for d in [self.avatar_dir, self.ses_dir, self.cikti_dir]:
            if not os.path.exists(d):
                os.makedirs(d)

    def avatar_listesi(self):
        avatars = []
        if os.path.exists(self.avatar_dir):
            for f in os.listdir(self.avatar_dir):
                if f.endswith((".jpg", ".png", ".jpeg")):
                    avatars.append(os.path.join(self.avatar_dir, f))
        return avatars

    def seslendirme_uret(self, metin, dosya_adi="avatar_ses.mp3"):
        print(f"🎤 Seslendirme üretiliyor: {dosya_adi}")
        ses_yolu = os.path.join(self.ses_dir, dosya_adi)
        komut = f'python -m edge-tts --voice tr-TR-AhmetNeural --text "{metin}" --write-media "{ses_yolu}"'
        subprocess.run(komut, shell=True)
        return ses_yolu

    def avatar_konustur(self, avatar_foto, ses_dosya, cikti_adi="avatar_video.mp4"):
        print(f"🎬 Avatar konuşturuluyor: {os.path.basename(avatar_foto)}")
        cikti_yolu = os.path.join(self.cikti_dir, cikti_adi)
        komut = f'cd {self.sadtalker_path} && python inference.py --driven_audio "{ses_dosya}" --source_image "{avatar_foto}" --result_dir "{self.cikti_dir}" --still --preprocess full'
        try:
            subprocess.run(komut, shell=True, check=True)
            print(f"✅ Avatar video oluşturuldu: {cikti_yolu}")
            return cikti_yolu
        except Exception as e:
            print(f"❌ Hata: {e}")
            return None

    def toplu_uret(self, konu="Arız Ped Tanıtımı"):
        print(f"\n🚀 TRM AVATAR VİDEO FABRİKASI BAŞLIYOR")
        print(f" Konu: {konu}\n")
        avatars = self.avatar_listesi()
        if not avatars:
            print("❌ Avatar fotoğrafı bulunamadı!")
            return
        print(f"📸 {len(avatars)} avatar bulundu")
        metin = f"{konu}. Doğal koruma ve ferahlık sunar. Cilt dostu, güvenli konfor."
        for i, avatar in enumerate(avatars):
            print(f"\n--- Avatar {i+1}/{len(avatars)} ---")
            ses_dosya = self.seslendirme_uret(metin, f"avatar_{i+1}_ses.mp3")
            avatar_adi = os.path.basename(avatar).split(".")[0]
            self.avatar_konustur(avatar, ses_dosya, f"{avatar_adi}_video.mp4")
        print(f"\n🎉 TAMAMLANDI! Tüm avatar videoları hazır: {self.cikti_dir}")

if __name__ == "__main__":
    uretici = TRMAvatarVideoUretici()
    uretici.toplu_uret("Arız Ped Doğal Koruma")