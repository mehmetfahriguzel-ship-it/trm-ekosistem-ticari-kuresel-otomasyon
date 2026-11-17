# -*- coding: utf-8 -*-
"""
TRM SON HAMLE v6 - TEK VE KESİN ÇÖZÜM
Tedarikçi sunumu için optimize edilmiş, tek geçerli prompt ve ayarlar.
"""
import os, sys, requests, urllib.parse, subprocess
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import ImageClip, AudioFileClip

OUT_DIR = "data/ai_cikti_gorselleri"
os.makedirs(OUT_DIR, exist_ok=True)

def main():
    print("="*60)
    print("🚀 TRM SON HAMLE v6 (TEK VE KESİN ÇÖZÜM)")
    print("="*60)
    
    try:
        # 1. GÖRSEL ÜRETİMİ (Nihai, en iyi sonuç veren prompt)
        print("🎨 1/4: Profesyonel görsel üretiliyor...")
        prompt = "professional woman in modest white bathrobe, holding a small pink rectangular hygiene product package clearly visible in her hands, looking at camera, luxury marble bathroom, warm soft lighting, steam, photorealistic, 8k, commercial advertising, perfect face, highly detailed, no text"
        
        encoded_prompt = urllib.parse.quote(prompt)
        negative = urllib.parse.quote("deformed face, bad anatomy, extra fingers, nsfw, ugly, blurry, cartoon, missing hands")
        url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=768&height=1344&nologo=true&seed=777&model=flux&negative_prompt={negative}"
        
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        r = requests.get(url, headers=headers, timeout=120)
        
        if r.status_code == 200 and len(r.content) > 50000:
            img_path = os.path.join(OUT_DIR, "temp_gorsel.jpg")
            with open(img_path, "wb") as f:
                f.write(r.content)
            print("   ✅ Görsel başarıyla indirildi.")
        else:
            print(f"   ❌ Görsel hatası: {r.status_code}")
            return

        # 2. SLOGAN EKLEME + FFmpeg ÇİFT PİKSEL DÜZELTMESİ
        print("📝 2/4: Slogan ekleniyor ve boyutlar düzeltiliyor...")
        img = Image.open(img_path).convert("RGBA")
        
        w, h = img.size
        if w % 2 != 0: w -= 1
        if h % 2 != 0: h -= 1
        if w != img.size[0] or h != img.size[1]:
            img = img.crop((0, 0, w, h))
        
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 36) # Kesilmeyecek boyut
        except:
            font = ImageFont.load_default()
        
        draw.rectangle([(0, h - 110), (w, h)], fill=(0, 0, 0, 220))
        draw.text((w/2, h - 55), "Arız Ped | Doğal Ferahlık", font=font, fill=(255, 255, 255, 255), anchor="mm")
        img.convert("RGB").save(img_path, "JPEG", quality=95)
        print("   ✅ Slogan başarıyla eklendi.")

        # 3. SESLENDİRME (Subprocess - %100 Garanti)
        print("🎤 3/4: Türkçe seslendirme yapılıyor...")
        ses_path = os.path.join(OUT_DIR, "temp_ses.mp3")
        metin = "Arız Ped. Doğal koruma ve gün boyu ferahlık sunar. Cilt dostu yumuşaklığı ile ailenizin güvenliği için özel olarak tasarlandı."
        
        cmd = [
            sys.executable, "-m", "edge_tts",
            "--voice", "tr-TR-AhmetNeural",
            "--text", metin,
            "--write-media", ses_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0 or not os.path.exists(ses_path) or os.path.getsize(ses_path) < 1000:
            print("   ❌ SES HATASI")
            return
        print("   ✅ Seslendirme başarıyla kaydedildi.")

        # 4. VİDEO MONTAJ (Windows Media Player Uyumlu)
        print("🎬 4/4: Video birleştiriliyor ve render alınıyor...")
        video_path = os.path.join(OUT_DIR, f"TRM_SON_HAMLE_{datetime.now():%H%M%S}.mp4")
        
        ses = AudioFileClip(ses_path)
        clip = ImageClip(img_path, duration=ses.duration)
        clip = clip.set_audio(ses)
        
        clip.write_videofile(
            video_path,
            fps=24,
            codec="libx264",
            audio_codec="aac",
            ffmpeg_params=["-pix_fmt", "yuv420p", "-r", "24", "-ar", "44100"],
            preset="ultrafast",
            verbose=False,
            logger=None
        )
        
        ses.close()
        clip.close()
        
        if os.path.exists(ses_path): os.remove(ses_path)
        if os.path.exists(img_path): os.remove(img_path)
        
        if os.path.exists(video_path) and os.path.getsize(video_path) > 100000:
            print("\n" + "="*60)
            print("🎉 BAŞARILI! VİDEO HAZIR VE OTOMATİK AÇILIYOR...")
            print("="*60)
            os.startfile(os.path.abspath(video_path))
        else:
            print("❌ Video dosyası oluşmadı.")
            
    except Exception as e:
        print(f"\n❌ BEKLENMEDİK HATA: {e}")

if __name__ == "__main__":
    main()