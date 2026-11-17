# -*- coding: utf-8 -*-
"""
TRM HAFİF 3D MOTOR v2 (FFmpeg YOLU OTOMATİK BULUNUR)
MoviePy'nin kendi FFmpeg'ini kullanır, PATH sorunu yaşamaz.
"""
import os, sys, subprocess, requests, urllib.parse, shutil
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "data/ai_cikti_gorselleri"
os.makedirs(OUT_DIR, exist_ok=True)

def ffmpeg_yolu_bul():
    """FFmpeg'in gerçek yolunu bulur"""
    # 1. PATH'te var mı?
    yol = shutil.which("ffmpeg")
    if yol:
        return yol
    
    # 2. MoviePy ile gelen imageio_ffmpeg'den al
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except:
        pass
    
    # 3. Yaygın kurulum yolları
    olasi_yollar = [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        os.path.expanduser("~") + r"\ffmpeg\bin\ffmpeg.exe",
    ]
    for p in olasi_yollar:
        if os.path.exists(p):
            return p
    
    return None

def main():
    print("="*60)
    print("🚀 TRM HAFİF 3D MOTOR v2 BAŞLATILIYOR")
    print("="*60)

    # FFmpeg yolunu bul
    ffmpeg = ffmpeg_yolu_bul()
    if not ffmpeg:
        print("❌ FFmpeg bulunamadı! MoviePy ile tekrar denenecek.")
    else:
        print(f"✅ FFmpeg bulundu: {ffmpeg}")

    # 1. GÖRSELİ ÇEK
    print("🎨 1/4: Görsel alınıyor...")
    prompt = "beautiful young woman in elegant white dress, holding a white and pink product package labeled AIRIZ, walking in a lush green garden with blooming flowers, soft sunlight, cinematic, 8k"
    url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?width=768&height=1344&nologo=true&seed=777&model=flux"
    
    r = requests.get(url, timeout=120, headers={"User-Agent": "Mozilla/5.0"})
    if r.status_code != 200 or len(r.content) < 50000:
        print("❌ Görsel alınamadı.")
        return
    img_path = os.path.join(OUT_DIR, "temp_base.jpg")
    with open(img_path, "wb") as f:
        f.write(r.content)

    # 2. SLOGAN EKLE
    print("📝 2/4: Slogan ekleniyor...")
    img = Image.open(img_path)
    w, h = img.size
    if w % 2 != 0: w -= 1
    if h % 2 != 0: h -= 1
    img = img.crop((0, 0, w, h))
    
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 36)
    except:
        font = ImageFont.load_default()
    draw.rectangle([(0, h - 110), (w, h)], fill=(0, 0, 0, 220))
    draw.text((w/2, h - 55), "AIRIZ | Doğal Ferahlık", font=font, fill=(255, 255, 255, 255), anchor="mm")
    img.save(img_path, "JPEG", quality=90)

    # 3. SES ÜRET
    print("🎤 3/4: Seslendirme yapılıyor...")
    ses_path = os.path.join(OUT_DIR, "temp_ses.mp3")
    metin = "AIRIZ. Aktif oksijen ve negatif iyon teknolojisi ile gün boyu ferahlık. Doğal koruma, özel tasarım."
    subprocess.run([sys.executable, "-m", "edge_tts", "--voice", "tr-TR-AhmetNeural", "--text", metin, "--write-media", ses_path], capture_output=True)
    
    if not os.path.exists(ses_path) or os.path.getsize(ses_path) < 1000:
        print("❌ Ses hatası.")
        return

    # 4. VİDEO RENDER
    print("🎬 4/4: Video render alınıyor...")
    video_path = os.path.join(OUT_DIR, f"TRM_HAFIF_3D_{datetime.now():%H%M%S}.mp4")
    
    # YÖNTEM A: FFmpeg komutu ile (hızlı, RAM dostu)
    if ffmpeg:
        print("   ⚡ FFmpeg ile doğrudan render...")
        cmd = [
            ffmpeg, "-y",
            "-loop", "1", "-i", img_path,
            "-i", ses_path,
            "-vf", "zoompan=z='min(zoom+0.001,1.3)':d=144:s=768x1344:fps=24,format=yuv420p",
            "-c:v", "libx264", "-preset", "ultrafast",
            "-c:a", "aac", "-b:a", "128k", "-shortest",
            "-pix_fmt", "yuv420p",
            video_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0 and os.path.exists(video_path) and os.path.getsize(video_path) > 100000:
            print("   ✅ FFmpeg render başarılı!")
        else:
            print(f"   ⚠️ FFmpeg başarısız, MoviePy'ye geçiliyor...")
            video_path = None
    else:
        video_path = None
    
    # YÖNTEM B: MoviePy ile (yedek)
    if not video_path or not os.path.exists(video_path):
        print("   🐢 MoviePy ile render (biraz daha yavaş ama garantili)...")
        try:
            from moviepy.editor import ImageClip, AudioFileClip
            ses = AudioFileClip(ses_path)
            clip = ImageClip(img_path, duration=ses.duration)
            clip = clip.resize(lambda t: 1.0 + (0.15 * (t / ses.duration)))  # Yavaş zoom
            final = clip.set_audio(ses)
            final.write_videofile(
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
            final.close()
            print("   ✅ MoviePy render başarılı!")
        except Exception as e:
            print(f"   ❌ MoviePy hatası: {e}")

    # Temizlik
    for f in [img_path, ses_path]:
        if os.path.exists(f):
            os.remove(f)

    # SONUÇ
    if os.path.exists(video_path) and os.path.getsize(video_path) > 100000:
        print("\n" + "="*60)
        print("🎉 BAŞARILI! VİDEO HAZIR VE AÇILIYOR...")
        print(f"📁 Konum: {os.path.abspath(video_path)}")
        print("="*60)
        os.startfile(os.path.abspath(video_path))
    else:
        print("❌ Video oluşmadı.")

if __name__ == "__main__":
    main()