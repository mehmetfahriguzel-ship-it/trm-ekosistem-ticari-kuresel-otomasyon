# -*- coding: utf-8 -*-
"""
TRM İLHAM AJANI v4.0 (KESİN ÇÖZÜM)
- İngilizce AI prompt (doğru görsel)
- Türkçe slogan overlay (profesyonel)
- Debug modu (boş video yok)
- Tek görsel ile güvenli render
"""
import os, time, random, urllib.parse, requests, asyncio, subprocess
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

class IlhamAjani:
    def __init__(self):
        self.out = "data/ai_cikti_gorselleri"
        os.makedirs(self.out, exist_ok=True)

    def turkce_to_english_prompt(self, turkce_prompt):
        """Türkçe prompt'u AI'ın anlayacağı profesyonel İngilizce komuta çevirir"""
        # Akıllı anahtar kelime tespiti
        if "arız" in turkce_prompt.lower() or "ped" in turkce_prompt.lower():
            return "beautiful young woman in elegant luxury marble bathroom, holding pink feminine hygiene pad package, warm soft spa lighting, steam, relaxing atmosphere, photorealistic, 8k, commercial product photography, sharp focus, professional advertisement"
        elif "banyo" in turkce_prompt.lower() or "spa" in turkce_prompt.lower():
            return "elegant woman in luxury spa bathroom, warm lighting, steam, relaxing, photorealistic, 8k, commercial photography"
        else:
            # Genel çeviri (basit)
            return f"{turkce_prompt}, photorealistic, 8k, commercial photography"

    def slogan_uret(self, prompt):
        """Ham prompt yerine profesyonel slogan üretir"""
        if "arız" in prompt.lower() or "ped" in prompt.lower():
            return "Arız Ped | Doğal Koruma & Ferahlık"
        return "TRM Kalitesi"

    def gorsel_uzerine_slogan_bas(self, gorsel_yolu, slogan, cikti_yolu):
        """Pillow ile görselin altına profesyonel slogan basar"""
        try:
            img = Image.open(gorsel_yolu).convert("RGBA")
            draw = ImageDraw.Draw(img)
            try:
                font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 44)
            except:
                font = ImageFont.load_default()
            
            width, height = img.size
            # Alt kısma şık siyah şerit
            draw.rectangle([(0, height - 130), (width, height)], fill=(0, 0, 0, 220))
            # Sloganı ortala
            draw.text((width/2, height - 65), slogan, font=font, fill=(255, 255, 255, 255), anchor="mm")
            
            img.convert("RGB").save(cikti_yolu, "JPEG", quality=95)
            print(f"   ✅ Slogan basıldı: {slogan}")
            return cikti_yolu
        except Exception as e:
            print(f"   ⚠️ Slogan hatası: {e}")
            return gorsel_yolu

    def gorsel_uret(self, prompt, adet=1):
        """SADECE 1 GÖRSEL üretir (render güvenli olsun)"""
        print(f"\n🎨 AI görsel üretiliyor (İngilizce motor)...")
        
        ai_prompt = self.turkce_to_english_prompt(prompt)
        print(f"   📝 AI'a giden komut: {ai_prompt[:80]}...")
        
        seed = random.randint(10000, 99999)
        tam_prompt = f"{ai_prompt}, cinematic lighting, highly detailed, no text"
        url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(tam_prompt)}?width=768&height=1344&nologo=true&seed={seed}&model=flux"
        
        print(f"   ⏳ Görsel üretiliyor (20-40 sn)...")
        try:
            r = requests.get(url, timeout=120, stream=True)
            if r.status_code == 200 and 'image' in r.headers.get('Content-Type', ''):
                yol = os.path.join(self.out, f"TRM_OZGUN_{datetime.now():%H%M%S}.jpg")
                with open(yol, "wb") as f:
                    for chunk in r.iter_content(8192):
                        f.write(chunk)
                # Dosya boyutu kontrolü
                boyut = os.path.getsize(yol)
                if boyut > 50000:
                    print(f"   ✅ Görsel kaydedildi: {os.path.basename(yol)} ({boyut//1024} KB)")
                    return yol
                else:
                    print(f"   ⚠️ Görsel çok küçük ({boyut} byte), siliniyor.")
                    os.remove(yol)
                    return None
            else:
                print(f"   ⚠️ Sunucu yanıt vermedi.")
                return None
        except Exception as e:
            print(f"   ❌ Hata: {e}")
            return None

    def video_yap(self, gorsel_yolu, prompt):
        """Tek görsel ile güvenli video render"""
        if not gorsel_yolu or not os.path.exists(gorsel_yolu):
            print("   ❌ Görsel yok, video üretilemiyor.")
            return None
            
        print(f"\n🎬 Video oluşturuluyor...")
        
        # Slogan
        slogan = self.slogan_uret(prompt)
        sloganli_gorsel = os.path.join(self.out, f"temp_sloganli.jpg")
        self.gorsel_uzerine_slogan_bas(gorsel_yolu, slogan, sloganli_gorsel)
        
        # Ses
        metin = "Arız Ped. Doğal koruma ve gün boyu ferahlık sunar. Cilt dostu yumuşaklığı ile ailenizin güvenliği için özel olarak tasarlandı."
        ses_yolu = os.path.join(self.out, "temp_ses.mp3")
        
        print("   🎤 Seslendirme...")
        try:
            import edge_tts
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            communicate = edge_tts.Communicate(metin, "tr-TR-AhmetNeural")
            loop.run_until_complete(communicate.save(ses_yolu))
            loop.close()
            if not os.path.exists(ses_yolu) or os.path.getsize(ses_yolu) < 1000:
                print("   ❌ Ses dosyası oluşturulamadı.")
                return None
        except Exception as e:
            print(f"   ❌ Ses hatası: {e}")
            return None
        
        # Video render (FFmpeg komutu ile - daha güvenilir)
        video_yolu = os.path.join(self.out, f"TRM_VIDEO_{datetime.now():%H%M%S}.mp4")
        
        print("   ⚙️ FFmpeg ile render...")
        try:
            from moviepy.editor import ImageClip, AudioFileClip
            ses_klip = AudioFileClip(ses_yolu)
            sure = ses_klip.duration
            
            clip = ImageClip(sloganli_gorsel, duration=sure)
            # Tek görsel olduğu için resize YOK (çökme riski)
            clip = clip.set_audio(ses_klip)
            
            # logger=None KALDIRILDI - hata görünür
            clip.write_videofile(video_yolu, fps=24, codec="libx264", audio_codec="aac", preset="medium", ffmpeg_params=["-pix_fmt", "yuv420p"])
            
            ses_klip.close()
            clip.close()
            
            # Dosya kontrolü
            if os.path.exists(video_yolu) and os.path.getsize(video_yolu) > 100000:
                boyut = os.path.getsize(video_yolu)
                print(f"   ✅ VİDEO BAŞARILI: {video_yolu} ({boyut//1024} KB)")
                
                # Temizlik
                if os.path.exists(ses_yolu): os.remove(ses_yolu)
                if os.path.exists(sloganli_gorsel): os.remove(sloganli_gorsel)
                
                return video_yolu
            else:
                print(f"   ❌ Video dosyası boş veya çok küçük.")
                return None
                
        except Exception as e:
            print(f"\n   ❌ RENDER HATASI: {e}")
            return None

    def calistir(self, prompt):
        print("="*70)
        print(f"🐉 TRM İLHAM AJANI v4.0 | PROMPT: {prompt}")
        print("="*70)
        
        gorsel = self.gorsel_uret(prompt, adet=1)
        video = self.video_yap(gorsel, prompt)
        
        print("\n" + "="*70)
        if video:
            print(f"🎉 BAŞARILI! Video: {video}")
            print(f"📂 Klasör: {os.path.abspath(self.out)}")
        else:
            print("❌ Video oluşturulamadı.")
        print("="*70)

if __name__ == "__main__":
    import sys
    p = " ".join(sys.argv[1:]) or "Arız Ped, kadın banyoda ürün tutuyor, sıcak ışık, spa havası"
    IlhamAjani().calistir(p)