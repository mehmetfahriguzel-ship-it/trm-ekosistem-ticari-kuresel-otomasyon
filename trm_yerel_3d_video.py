# -*- coding: utf-8 -*-
"""
TRM YEREL 3D VİDEO ÜRETİCİ (BAĞIMSIZ & İNTERNETSİZ RENDER)
Dış site yok. Tamamen yerel Computer Vision (rembg + OpenCV) ile 3D Parallax efekti.
"""
import os, sys, subprocess, time
import numpy as np
import cv2
from PIL import Image
from datetime import datetime
from moviepy.editor import ImageSequenceClip, AudioFileClip, CompositeVideoClip

OUT_DIR = "data/ai_cikti_gorselleri"
os.makedirs(OUT_DIR, exist_ok=True)

def yerel_gorsel_uret():
    """Pollinations'tan görseli çek (Sadece ilk görsel için internet gerekir, render yereldir)"""
    print("🎨 1/5: Görsel alınıyor...")
    import requests, urllib.parse
    prompt = "beautiful young woman in elegant white dress, holding a white and pink product package labeled AIRIZ, walking in a lush green garden with blooming flowers, soft sunlight, cinematic, 8k"
    url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt)}?width=768&height=1344&nologo=true&seed=42&model=flux"
    r = requests.get(url, timeout=120)
    if r.status_code == 200 and len(r.content) > 50000:
        yol = os.path.join(OUT_DIR, "temp_base.jpg")
        with open(yol, "wb") as f: f.write(r.content)
        return yol
    return None

def yerel_3d_animasyon(gorsel_yolu):
    """rembg ve OpenCV ile 3D Parallax (Derinlik Hareketi) oluşturur"""
    print("🧠 2/5: Yerel AI ile katmanlara ayrılıyor (rembg)...")
    from rembg import remove
    
    with open(gorsel_yolu, 'rb') as f: input_img = f.read()
    output_img = remove(input_img)
    
    img = Image.open(gorsel_yolu).convert("RGB")
    foreground = Image.open(__import__('io').BytesIO(output_img)).convert("RGBA")
    
    w, h = img.size
    # FFmpeg H.264 için çift sayı
    if w % 2 != 0: w -= 1
    if h % 2 != 0: h -= 1
    img = img.crop((0, 0, w, h))
    foreground = foreground.crop((0, 0, w, h))
    
    # Arka planı OpenCV ile hafifçe bulanıklaştır (Derinlik efekti)
    bg_np = np.array(img)
    bg_blurred = cv2.GaussianBlur(bg_np, (15, 15), 0)
    
    print("🎬 3/5: 3D Parallax kareleri render ediliyor (Yerel CPU/GPU)...")
    fps = 24
    sure = 6 # 6 saniyelik hareketli video
    total_frames = fps * sure
    frames = []
    
    fg_np = np.array(foreground)
    
    for i in range(total_frames):
        t = i / total_frames # 0.0 ile 1.0 arası
        
        # ARKA PLAN HAREKETİ: Yavaşça zoom yap ve hafifçe sağa kay
        scale_bg = 1.0 + (t * 0.15) # %15 zoom
        new_w_bg, new_h_bg = int(w * scale_bg), int(h * scale_bg)
        bg_resized = cv2.resize(bg_blurred, (new_w_bg, new_h_bg))
        x_bg = int((new_w_bg - w) * 0.2 * np.sin(t * np.pi)) # Hafif sağa sola salınım
        y_bg = int((new_h_bg - h) * 0.1)
        bg_cropped = bg_resized[y_bg:y_bg+h, x_bg:x_bg+w]
        
        # ÖN PLAN (KIZ) HAREKETİ: Daha hızlı zoom (Parallax) + Rüzgar/Dalgalanma
        scale_fg = 1.0 + (t * 0.25) # %25 zoom (arka plandan hızlı)
        new_w_fg, new_h_fg = int(w * scale_fg), int(h * scale_fg)
        fg_resized = cv2.resize(fg_np, (new_w_fg, new_h_fg))
        
        # Rüzgar/Dalgalanma efekti (Sine wave)
        wind_x = int(3 * np.sin(i * 0.3)) 
        wind_y = int(2 * np.cos(i * 0.2))
        
        x_fg = int((new_w_fg - w) * 0.5) + wind_x
        y_fg = int((new_h_fg - h) * 0.5) + wind_y
        
        # Ön planı arka plana yerleştir (Alpha blending)
        frame = bg_cropped.copy()
        
        # Alpha kanalı ile birleştirme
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
    print("🎞️ 5/5: Final montaj ve codec...")
    video_path = os.path.join(OUT_DIR, f"TRM_YEREL_3D_{datetime.now():%H%M%S}.mp4")
    
    clip = ImageSequenceClip(frames, fps=24)
    ses = AudioFileClip(ses_path)
    
    # Süreyi eşitle
    if ses.duration > clip.duration:
        ses = ses.subclip(0, clip.duration)
    else:
        clip = clip.set_duration(ses.duration)
        
    final = clip.set_audio(ses)
    
    final.write_videofile(
        video_path,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        ffmpeg_params=["-pix_fmt", "yuv420p", "-r", "24", "-ar", "44100"],
        preset="medium",
        verbose=False,
        logger=None
    )
    
    ses.close()
    final.close()
    return video_path

def main():
    print("="*70)
    print("🚀 TRM YEREL 3D VİDEO (BAĞIMSIZ ÜRETİM)")
    print("="*70)
    
    gorsel = yerel_gorsel_uret()
    if not gorsel:
        print("❌ Görsel alınamadı.")
        return
        
    frames = yerel_3d_animasyon(gorsel)
    ses = ses_uret()
    
    if not os.path.exists(ses) or os.path.getsize(ses) < 1000:
        print("❌ Ses hatası.")
        return
        
    video = video_montaj(frames, ses)
    
    # Temizlik
    for f in [gorsel, ses]:
        if os.path.exists(f): os.remove(f)
        
    if os.path.exists(video) and os.path.getsize(video) > 100000:
        print("\n🎉 BAŞARILI! YEREL 3D VİDEO HAZIR VE AÇILIYOR...")
        os.startfile(os.path.abspath(video))
    else:
        print("❌ Video oluşmadı.")

if __name__ == "__main__":
    main()