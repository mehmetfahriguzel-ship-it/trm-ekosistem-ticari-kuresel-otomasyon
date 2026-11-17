# -*- coding: utf-8 -*-
"""
TRM NİHAİ VİDEO ÜRETİCİ (KODERE)
- %100 Çalışan Codec (Windows Media Player uyumlu)
- İngilizce AI Prompt (Doğru görsel garantisi)
- Otomatik Oynatma
"""
import os, sys, asyncio, requests, subprocess
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
import edge_tts
from moviepy.editor import ImageClip, AudioFileClip

# --- AYARLAR ---
OUT_DIR = "data/ai_cikti_gorselleri"
os.makedirs(OUT_DIR, exist_ok=True)

def turkce_to_god_prompt(turkce):
    """Türkçe prompt'u AI'ın asla şaşırmayacağı İngilizce 'God Prompt'a çevirir"""
    if "arız" in turkce.lower() or "ped" in turkce.lower() or "banyo" in turkce.lower():
        return "A beautiful elegant young woman in a luxury modern marble bathroom, holding a premium pink feminine hygiene pad package, warm soft cinematic lighting, steam, relaxing spa atmosphere, photorealistic, 8k, commercial product photography, sharp focus, highly detailed, no text"
    return f"{turkce}, photorealistic, 8k, commercial photography, highly detailed"

def slogan_bas(gorsel_yolu, slogan):
    img = Image.open(gorsel_yolu).convert("RGBA")
    draw = ImageDraw.Draw(img)
    try: font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 44)
    except: font = ImageFont.load_default()
    w, h = img.size
    draw.rectangle([(0, h - 120), (w, h)], fill=(0, 0, 0, 220))
    draw.text((w/2, h - 60), slogan, font=font, fill=(255, 255, 255, 255), anchor="mm")
    img.convert("RGB").save(gorsel_yolu, "JPEG", quality=95)

async def ses_uret(metin, yol):
    comm = edge_tts.Communicate(metin, "tr-TR-AhmetNeural")
    await comm.save(yol)

def video_uret(prompt):
    print("="*60)
    print(f"🚀 KODERE BAŞLATILIYOR | PROMPT: {prompt}")
    print("="*60)
    
    # 1. Görsel Üret
    ai_prompt = turkce_to_god_prompt(prompt)
    print(f"🎨 AI Görsel Üretiliyor...")
    url = f"https://image.pollinations.ai/prompt/{requests.utils.quote(ai_prompt)}?width=768&height=1344&nologo=true&seed=42&model=flux"
    
    img_yol = os.path.join(OUT_DIR, "temp_gorsel.jpg")
    r = requests.get(url, timeout=120)
    if r.status_code != 200 or len(r.content) < 50000:
        print("❌ Görsel üretilemedi!")
        return
    with open(img_yol, "wb") as f: f.write(r.content)
    print(f"✅ Görsel kaydedildi.")

    # 2. Slogan Bas
    slogan_bas(img_yol, "Arız Ped | Doğal Koruma & Ferahlık")
    print("✅ Slogan eklendi.")

    # 3. Ses Üret
    ses_yol = os.path.join(OUT_DIR, "temp_ses.mp3")
    metin = "Arız Ped. Doğal koruma ve gün boyu ferahlık sunar. Cilt dostu yumuşaklığı ile ailenizin güvenliği için özel olarak tasarlandı."
    print("🎤 Seslendirme yapılıyor...")
    loop = asyncio.new_event_loop()
    loop.run_until_complete(ses_uret(metin, ses_yol))
    loop.close()
    print("✅ Ses kaydedildi.")

    # 4. Video Render (Sihirli Dokunuş: ffmpeg_params)
    video_yol = os.path.join(OUT_DIR, f"TRM_NIHAI_{datetime.now():%H%M%S}.mp4")
    print("⚙️ Video render alınıyor (Codec ayarlanıyor)...")
    
    ses = AudioFileClip(ses_yol)
    clip = ImageClip(img_yol, duration=ses.duration)
    clip = clip.set_audio(ses)
    
    # Windows Media Player ve tüm cihazlar için ZORUNLU codec parametreleri:
    clip.write_videofile(
        video_yol, 
        fps=24, 
        codec="libx264", 
        audio_codec="aac", 
        ffmpeg_params=["-pix_fmt", "yuv420p", "-r", "24", "-ar", "44100"],
        verbose=False, 
        logger=None
    )
    
    ses.close()
    clip.close()
    
    # Temizlik
    os.remove(ses_yol)
    os.remove(img_yol)

    if os.path.exists(video_yol) and os.path.getsize(video_yol) > 100000:
        print(f"\n🎉 BAŞARILI! Video hazır: {video_yol}")
        print("▶️ Video otomatik olarak açılıyor...")
        # Videoyu otomatik aç
        os.startfile(os.path.abspath(video_yol))
    else:
        print("❌ Video dosyası oluşmadı veya çok küçük.")

if __name__ == "__main__":
    p = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "Arız Ped, kadın banyoda ürün tutuyor, sıcak ışık, spa havası"
    video_uret(p)