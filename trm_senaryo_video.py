# -*- coding: utf-8 -*-
"""
TRM SENARYO VİDEO v2 - RETRY + BEKLEME (Rate Limit Çözümü)
4 Sahneli profesyonel tanıtım videosu. Her sahne 3 kez denenir.
"""
import os, sys, requests, urllib.parse, subprocess, time
from datetime import datetime
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

OUT_DIR = "data/ai_cikti_gorselleri"
os.makedirs(OUT_DIR, exist_ok=True)

# SENARYO (Basitleştirilmiş, hepsinde insan var = daha stabil)
SENARYO = [
    {
        "prompt": "young woman in white bathrobe holding small pink product box, looking at camera, luxury marble bathroom, warm lighting, photorealistic, 8k, advertising",
        "altyazi": "Arız Ped ile tanışın",
        "sure": 4.0
    },
    {
        "prompt": "elegant woman in white bathrobe smiling gently, pink product in hands, marble bathroom background, soft steam, photorealistic, 8k, commercial",
        "altyazi": "Cilt dostu, gün boyu ferahlık",
        "sure": 4.0
    },
    {
        "prompt": "confident woman in white bathrobe holding pink package, relaxed spa atmosphere, marble walls, warm cinematic light, photorealistic, 8k",
        "altyazi": "Aileniz için özel tasarım",
        "sure": 4.0
    },
    {
        "prompt": "beautiful woman in white bathrobe, pink product package visible, luxury bathroom, final brand shot, photorealistic, 8k, advertising",
        "altyazi": "Arız Ped | Doğal Ferahlık",
        "sure": 3.0
    }
]

def gorsel_uret_retry(prompt, seed, max_deneme=3):
    """Görsel üretir, başarısızsa 3 kez dener, aralarda bekler"""
    for deneme in range(1, max_deneme + 1):
        try:
            encoded = urllib.parse.quote(prompt)
            negative = urllib.parse.quote("deformed face, bad anatomy, nsfw, ugly, blurry, cartoon")
            url = f"https://image.pollinations.ai/prompt/{encoded}?width=768&height=1344&nologo=true&seed={seed}&model=flux&negative_prompt={negative}"
            
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            r = requests.get(url, headers=headers, timeout=120)
            
            if r.status_code == 200 and len(r.content) > 50000:
                print(f"   ✅ Deneme {deneme}: Başarılı ({len(r.content)//1024} KB)")
                return r.content
            else:
                print(f"   ⚠️ Deneme {deneme}: Sunucu {r.status_code}, {deneme*5} sn bekleniyor...")
                time.sleep(deneme * 5)  # 5, 10, 15 sn bekleme
        except Exception as e:
            print(f"   ⚠️ Deneme {deneme}: Hata {e}, {deneme*5} sn bekleniyor...")
            time.sleep(deneme * 5)
    
    return None

def altyazi_ekle(img_bytes, altyazi, cikti_yolu):
    """Görsel üzerine altyazı ekle ve FFmpeg uyumlu çift piksel yap"""
    img = Image.open(BytesIO(img_bytes)).convert("RGBA")
    
    # FFmpeg H.264 çift piksel kuralı
    w, h = img.size
    if w % 2 != 0: w -= 1
    if h % 2 != 0: h -= 1
    if w != img.size[0] or h != img.size[1]:
        img = img.crop((0, 0, w, h))
    
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 36)
    except:
        font = ImageFont.load_default()
    
    draw.rectangle([(0, h - 110), (w, h)], fill=(0, 0, 0, 220))
    draw.text((w/2, h - 55), altyazi, font=font, fill=(255, 255, 255, 255), anchor="mm")
    img.convert("RGB").save(cikti_yolu, "JPEG", quality=95)
    return cikti_yolu

def ses_uret(metin):
    """edge-tts ile ses üret"""
    ses_path = os.path.join(OUT_DIR, "temp_ses.mp3")
    cmd = [
        sys.executable, "-m", "edge_tts",
        "--voice", "tr-TR-AhmetNeural",
        "--text", metin,
        "--write-media", ses_path
    ]
    subprocess.run(cmd, capture_output=True, text=True)
    if os.path.exists(ses_path) and os.path.getsize(ses_path) > 1000:
        return ses_path
    return None

def main():
    print("="*70)
    print("🎬 TRM SENARYO VİDEO v2 (RETRY + BEKLEME)")
    print("="*70)
    
    gorsel_yollari = []
    basarili_sahne_sayisi = 0
    
    # 1. HER SAHNE İÇİN GÖRSEL ÜRET (Retry ile)
    for i, sahne in enumerate(SENARYO):
        print(f"\n🎨 Sahne {i+1}/4: {sahne['altyazi']}")
        img_bytes = gorsel_uret_retry(sahne["prompt"], seed=777 + i)
        
        if img_bytes:
            yol = os.path.join(OUT_DIR, f"temp_sahne_{i}.jpg")
            altyazi_ekle(img_bytes, sahne["altyazi"], yol)
            gorsel_yollari.append((yol, sahne["sure"]))
            basarili_sahne_sayisi += 1
            print(f"   ✅ Sahneler arası 8 sn bekleme (rate limit)...")
            time.sleep(8)  # KRİTİK: Sahneler arası bekleme
        else:
            print(f"   ❌ Sahne {i+1} üretilemedi, atlanıyor")
    
    # En az 2 sahne olmalı
    if basarili_sahne_sayisi < 2:
        print("\n❌ Yeterli sahne üretilemedi. Lütfen tekrar deneyin.")
        return
    
    # 2. SESLENDİRME
    print("\n🎤 Seslendirme yapılıyor...")
    ses_metni = "Arız Ped ile tanışın. Cilt dostu formülü, gün boyu ferahlık sunar. Ailenizin güvenliği için özel olarak tasarlandı. Arız Ped, doğal ferahlık."
    ses_path = ses_uret(ses_metni)
    
    if not ses_path:
        print("❌ Ses üretilemedi")
        return
    print("✅ Ses hazır")
    
    # 3. VİDEO MONTAJ
    print("\n🎬 Video montajı...")
    klipler = []
    for i, (gorsel_yolu, sure) in enumerate(gorsel_yollari):
        clip = ImageClip(gorsel_yolu, duration=sure)
        if i > 0:
            clip = clip.crossfadein(1.0)
        klipler.append(clip)
    
    final = concatenate_videoclips(klipler, method="compose")
    ses = AudioFileClip(ses_path)
    final = final.set_audio(ses)
    
    video_path = os.path.join(OUT_DIR, f"TRM_SENARYO_{datetime.now():%H%M%S}.mp4")
    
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
    
    # Temizlik
    ses.close()
    final.close()
    for yol, _ in gorsel_yollari:
        if os.path.exists(yol): os.remove(yol)
    if os.path.exists(ses_path): os.remove(ses_path)
    
    # SONUÇ
    if os.path.exists(video_path) and os.path.getsize(video_path) > 100000:
        print("\n" + "="*70)
        print(f"🎉 BAŞARILI! {basarili_sahne_sayisi} SAHNELİ VİDEO HAZIR!")
        print(f"📁 Konum: {os.path.abspath(video_path)}")
        print("="*70)
        os.startfile(os.path.abspath(video_path))
    else:
        print("❌ Video oluşmadı")

if __name__ == "__main__":
    main()