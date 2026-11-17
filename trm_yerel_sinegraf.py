# -*- coding: utf-8 -*-
"""
TRM YEREL SİNEGRAF MOTORU (BAĞIMSIZ & İNTERNETSİZ RENDER)
Dış video AI yok. Tamamen yerel OpenCV + Numpy ile "Cinemagraph" (Hareketli Fotoğraf) efekti.
"""
import os, sys, subprocess, time, urllib.parse
import numpy as np
import cv2
from PIL import Image
from datetime import datetime
from moviepy.editor import ImageSequenceClip, AudioFileClip

OUT_DIR = "data/ai_cikti_gorselleri"
os.makedirs(OUT_DIR, exist_ok=True)

def yerel_gorsel_uret():
    print("🎨 1/5: Görsel alınıyor (Son internet kullanımı)...")
    import requests
    prompt = "beautiful young woman in elegant white dress, holding a white and pink product package labeled AIRIZ, walking in a lush green garden with blooming flowers, soft sunlight, cinematic, 8k"
    url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?width=768&height=1344&nologo=true&seed=777&model=flux"
    r = requests.get(url, timeout=120)
    if r.status_code == 200 and len(r.content) > 50000:
        yol = os.path.join(OUT_DIR, "temp_base.jpg")
        with open(yol, "wb") as f: f.write(r.content)
        return yol
    return None

def sinegraf_animasyon(gorsel_yolu):
    print("🧠 2/5: Yerel AI ile katmanlara ayrılıyor (rembg)...")
    from rembg import remove
    
    with open(gorsel_yolu, 'rb') as f: input_img = f.read()
    output_img = remove(input_img)
    
    img = Image.open(gorsel_yolu).convert("RGB")
    foreground = Image.open(__import__('io').BytesIO(output_img)).convert("RGBA")
    
    w, h = img.size
    if w % 2 != 0: w -= 1
    if h % 2 != 0: h -= 1
    img = img.crop((0, 0, w, h))
    foreground = foreground.crop((0, 0, w, h))
    
    bg_np = np.array(img)
    # Arka plana hafif bulanıklık (derinlik hissi)
    bg_blurred = cv2.GaussianBlur(bg_np, (21, 21), 0)
    
    print("🎬 3/5: Sinegraf (Hareketli Fotoğraf) kareleri render ediliyor...")
    fps = 24
    sure = 6 # 6 saniyelik akıcı video
    total_frames = fps * sure
    frames = []
    
    fg_np = np.array(foreground)
    
    for i in range(total_frames):
        t = i / total_frames
        
        # 1. ARKA PLAN HAREKETİ: Yavaş ve sinematik pan
        scale_bg = 1.05
        new_w_bg, new_h_bg = int(w * scale_bg), int(h * scale_bg)
        bg_resized = cv2.resize(bg_blurred, (new_w_bg, new_h_bg))
        x_bg = int((new_w_bg - w) * 0.5 * t) # Soldan sağa yavaş kayma
        y_bg = int((new_h_bg - h) * 0.2 * np.sin(t * np.pi * 2)) # Hafik dikey salınım
        bg_cropped = bg_resized[y_bg:y_bg+h, x_bg:x_bg+w]
        
        # 2. ÖN PLAN (KIZ) HAREKETİ: Nefes ve Rüzgar Simülasyonu
        scale_fg = 1.0 + (t * 0.08) # Çok hafif öne gelme
        new_w_fg, new_h_fg = int(w * scale_fg), int(h * scale_fg)
        fg_resized = cv2.resize(fg_np, (new_w_fg, new_h_fg))
        
        # Rüzgar / Nefes dalgası (Sine wave displacement)
        # Bu, kızın saçlarının ve elbisesinin hafifçe dalgalanmasını sağlar
        wind_x = int(4 * np.sin(i * 0.15)) 
        wind_y = int(3 * np.cos(i * 0.1))
        
        x_fg = int((new_w_fg - w) * 0.5) + wind_x
        y_fg = int((new_h_fg - h) * 0.5) + wind_y
        
        frame = bg_cropped.copy()
        
        # Alpha blending (Ön planı arka plana yerleştir)
        fg_crop = fg_resized[y_fg:y_fg+h, x_fg:x_fg+w]
        if fg_crop.shape[0] == h and fg_crop.shape[1] == w:
            alpha = fg_crop[:, :, 3:4] / 255.0
            fg_rgb = fg_crop[:, :, :3]
            frame = (frame * (1 - alpha) + fg_rgb * alpha).astype(np.uint8)
            
        frames.append(frame)
        
    return frames

def ses_uret():
    print("🎤 4/5: Yerel seslendirme...")
    ses_path = os.path.join(OUT_DIR, "temp_ses.mp3")
    metin = "AIRIZ. Aktif oksijen ve negatif iyon teknolojisi ile gün boyu ferahlık. Doğal koruma, özel tasarım."
    cmd = [sys.executable, "-m", "edge_tts", "--voice", "tr-TR-AhmetNeural", "--text", metin, "--write-media", ses_path]
    subprocess.run(cmd, capture_output=True, text=True)
    return ses_path

def video_montaj(frames, ses_path):
    print("🎞️ 5/5: Final montaj (CPU dostu ultrafast mod)...")
    video_path = os.path.join(OUT_DIR, f"TRM_SINEGRAF_{datetime.now():%H%M%S}.mp4")
    
    clip = ImageSequenceClip(frames, fps=24)
    ses = AudioFileClip(ses_path)
    
    if ses.duration > clip.duration:
        ses = ses.subclip(0, clip.duration)
    else:
        clip = clip.set_duration(ses.duration)
        
    final = clip.set_audio(ses)
    
    # PRESET="ultrafast" i7 işlemcinizi kurtarır, kalite sosyal medya için fazlasıyla yeterlidir.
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
    return video_path

def main():
    print("="*70)
    print("🚀 TRM YEREL SİNEGRAF MOTORU (BAĞIMSIZ ÜRETİM)")
    print("="*70)
    
    gorsel = yerel_gorsel_uret()
    if not gorsel:
        print("❌ Görsel alınamadı.")
        return
        
    frames = sinegraf_animasyon(gorsel)
    ses = ses_uret()
    
    if not os.path.exists(ses) or os.path.getsize(ses) < 1000:
        print("❌ Ses hatası.")
        return
        
    video = video_montaj(frames, ses)
    
    # Temizlik
    for f in [gorsel, ses]:
        if os.path.exists(f): os.remove(f)
        
    if os.path.exists(video) and os.path.getsize(video) > 100000:
        print("\n🎉 BAŞARILI! YEREL SİNEGRAF VİDEOSU HAZIR VE AÇILIYOR...")
        os.startfile(os.path.abspath(video))
    else:
        print("❌ Video oluşmadı.")

if __name__ == "__main__":
    main()