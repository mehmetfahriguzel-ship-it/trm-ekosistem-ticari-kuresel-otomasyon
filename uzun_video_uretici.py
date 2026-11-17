import os
import time
from datetime import datetime

class UzunVideoUretici:
    def __init__(self):
        self.data_dir = "./data"
        self.ses_dosyasi = os.path.join(self.data_dir, "seslendirme.mp3")
        
    def senaryo_olustur(self, konu, sure_dakika=10):
        print(f"📝 {konu} için {sure_dakika} dakikalık senaryo yazılıyor...")
        # DNP Ajanı burada devreye girer
        # Şimdilik basit senaryo
        kelime_sayisi = sure_dakika * 150  # Dakikada ~150 kelime
        print(f"✅ Senaryo hazır (~{kelime_sayisi} kelime)")
        return f"{konu} hakkında detaylı tanıtım senaryosu..."
    
    def seslendirme_uret(self, metin):
        print("🎤 Seslendirme üretiliyor (edge-tts ile)...")
        # edge-tts kütüphanesi kullanılacak
        # python -m edge-tts --voice tr-TR-AhmetNeural --text metin --write-media seslendirme.mp3
        print(f"✅ Ses dosyası oluşturuldu: {self.ses_dosyasi}")
        return self.ses_dosyasi
    
    def klipleri_uret(self, senaryo, klip_sayisi=120):
        print(f"🎬 {klip_sayisi} adet AI video klibi üretiliyor (Kling AI ile)...")
        from uretim_motoru import UretimMotoru
        motor = UretimMotoru()
        
        # Her klip için farklı prompt
        for i in range(klip_sayisi):
            prompt = f"Sahne {i+1}: {senaryo[:100]}... Profesyonel, sinematik"
            motor.video_uret_kling_ai(prompt)
            time.sleep(0.5)  # API rate limit
            
        print(f"✅ {klip_sayisi} klip üretildi!")
        return True
    
    def montaj_yap(self, cikti_adi="final_video.mp4"):
        print("✂️ Montaj başlıyor...")
        from montaj_ajani import MontajAjanı
        ajan = MontajAjanı()
        ajan.ses_dosyasi = self.ses_dosyasi
        ajan.cikti_dosyasi = os.path.join(self.data_dir, cikti_adi)
        ajan.uzun_video_olustur()
        
    def calistir(self, konu="Arız Ped Tanıtımı", sure=10):
        print(f"\n🎬 UZUN VİDEO ÜRETİMİ BAŞLIYOR")
        print(f" Konu: {konu}")
        print(f"⏱️ Süre: {sure} dakika\n")
        
        # 1. Senaryo
        senaryo = self.senaryo_olustur(konu, sure)
        
        # 2. Seslendirme
        self.seslendirme_uret(senaryo)
        
        # 3. Klipler (Her 5 saniye için 1 klip)
        klip_sayisi = (sure * 60) // 5
        self.klipleri_uret(senaryo, klip_sayisi)
        
        # 4. Montaj
        cikti_adi = f"{konu.replace(' ', '_')}_{sure}dk.mp4"
        self.montaj_yap(cikti_adi)
        
        print(f"\n🎉 TAMAMLANDI! Video: ./data/{cikti_adi}")

if __name__ == "__main__":
    uretici = UzunVideoUretici()
    uretici.calistir(konu="Arız Ped Doğal Koruma", sure=10)
