# -*- coding: utf-8 -*-
"""
Affiliate Urun Videosu Uretici — Trendyol musteri linkleri icin
kisa dikey (9:16) tanitim videolari uretir.
Cikti: data/affiliate_videolari/<urun>_<tarih>.mp4 + .txt caption
Her calistirmada 1 urun uretir (gun numarasina gore doner).
"""
import os, sys, json, asyncio
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
OUT = os.path.join(DATA, "affiliate_videolari")
os.makedirs(OUT, exist_ok=True)

URUNLER = [
    {"ad": "Organik Zeytinyagi 1L",
     "metin": "Organik zeytinyagi, katkisiz ve soyle sikim. Mutfagin en saglikli yardimcisi. Link aciklamada.",
     "konu": "Organik Zeytinyagi 1L"},
    {"ad": "Kozmetik Cilt Bakim Seti",
     "metin": "Cilt bakim seti: temizleyici, nemlendirici ve maske tek pakette. Cildinize hak ettigi bakimi verin. Link aciklamada.",
     "konu": "Cilt Bakim Seti"},
    {"ad": "Nemlendirici Krem",
     "metin": "Nemlendirici krem, 24 saat nem saglar. Kuru ve hassas ciltler icin ideal. Link aciklamada.",
     "konu": "Nemlendirici Krem"},
    {"ad": "Sampuan 500ml",
     "metin": "Sampuan 500ml, buyuk hacim ve ekonomik fiyat. Saclariniz parlansin. Link aciklamada.",
     "konu": "Sampuan 500ml"},
    {"ad": "Dogal Bal 1kg",
     "metin": "Dogal bal 1kg, yuzde yuz gercek ve katkisiz. Kahvaltilarin vazgecilmezi. Link aciklamada.",
     "konu": "Dogal Bal 1kg"},
]

LINKLER = {
    "Organik Zeytinyagi 1L": "https://www.trendyol.com/gida-saglik-ve-ozel-bakim/organik-urunler/organik-zeytin-yagi?affiliate=trendurunlermarket",
    "Kozmetik Cilt Bakim Seti": "https://www.trendyol.com/kozmetik/cilt-bakim/cilt-bakim-seti?affiliate=trendurunlermarket",
    "Nemlendirici Krem": "https://www.trendyol.com/kozmetik/cilt-bakim/nemlendirici-krem?affiliate=trendurunlermarket",
    "Sampuan 500ml": "https://www.trendyol.com/kozmetik/sac-bakim/sampuan?affiliate=trendurunlermarket",
    "Dogal Bal 1kg": "https://www.trendyol.com/gida-saglik-ve-ozel-bakim/tatli-urunler/bal?affiliate=trendurunlermarket",
}

W, H = 1080, 1920


def slide_yap(baslik, alt, alt2="", yol=None):
    """PIL ile dikey slide uretir."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (W, H), (18, 18, 28))
    d = ImageDraw.Draw(img)
    try:
        f1 = ImageFont.truetype("arial.ttf", 90)
        f2 = ImageFont.truetype("arial.ttf", 56)
        f3 = ImageFont.truetype("arial.ttf", 44)
    except Exception:
        f1 = f2 = f3 = ImageFont.load_default()
    d.rectangle([0, H//2 - 320, W, H//2 + 320], fill=(35, 35, 55))
    # baslik ortala
    bbox = d.textbbox((0, 0), baslik, font=f1)
    tw = bbox[2] - bbox[0]
    y = H//2 - 200
    d.text(((W - tw)//2, y), baslik, font=f1, fill=(255, 200, 60))
    if alt:
        bbox = d.textbbox((0, 0), alt, font=f2)
        tw = bbox[2] - bbox[0]
        # kelime kaydirma
        words = alt.split()
        satir, lines = "", []
        for w_ in words:
            t = (satir + " " + w_).strip()
            bb = d.textbbox((0,0), t, font=f2)
            if bb[2]-bb[0] > W-160:
                lines.append(satir); satir = w_
            else: satir = t
        if satir: lines.append(satir)
        yy = H//2 - 40
        for ln in lines[:4]:
            bb = d.textbbox((0,0), ln, font=f2)
            d.text(((W-(bb[2]-bb[0]))//2, yy), ln, font=f2, fill=(240,240,240))
            yy += 80
    if alt2:
        bbox = d.textbbox((0, 0), alt2, font=f3)
        d.text(((W-(bbox[2]-bbox[0]))//2, H-420), alt2, font=f3, fill=(120,220,120))
    d.text((60, H-140), "Link aciklamada / biyografide", font=f3, fill=(160,160,180))
    if yol:
        img.save(yol)
    return img


async def ses_uret(metin, yol):
    import edge_tts
    c = edge_tts.Communicate(metin, "tr-TR-EmelNeural")
    await c.save(yol)


def video_uret(u, idx):
    from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
    slug = u["ad"].lower().replace(" ", "_").replace(".", "")
    tarih = datetime.now().strftime("%Y%m%d")
    mp4 = os.path.join(OUT, f"{slug}_{tarih}.mp4")
    if os.path.exists(mp4):
        print("zaten var:", mp4); return mp4

    p1, p2, p3 = (os.path.join(OUT, slug+"_1.png"),
                  os.path.join(OUT, slug+"_2.png"),
                  os.path.join(OUT, slug+"_3.png"))
    s1 = slide_yap("FIRSAT", u["ad"], "", p1)
    s2 = slide_yap(u["ad"], u["metin"], "", p2)
    s3 = slide_yap("SIMDI AL", "Link aciklamada", "Kampanya bitmeden", p3)

    mp3 = os.path.join(OUT, slug+"_ses.mp3")
    asyncio.run(ses_uret(u["metin"] + " " + u["ad"] + ". Simdi linke tiklayin.", mp3))

    clips = [ImageClip(p1, duration=3), ImageClip(p2, duration=8), ImageClip(p3, duration=4)]
    video = concatenate_videoclips(clips, method="compose").resize((W, H))
    audio = AudioFileClip(mp3)
    video = video.set_audio(audio)
    video.write_videofile(mp4, fps=24, codec="libx264", audio_codec="aac",
                          preset="ultrafast", verbose=False, logger=None)
    for p in (slug+"_1.png", slug+"_2.png", slug+"_3.png", slug+"_ses.mp3"):
        try: os.remove(os.path.join(OUT, p))
        except Exception: pass

    cap = os.path.join(OUT, f"{slug}_{tarih}.txt")
    open(cap, "w", encoding="utf-8").write(
        f"{u['ad']} 🔥 en uygun fiyat trendurunlermarket.com'da!\n"
        f"{u['metin']}\n{LINKLER.get(u['ad'],'')}\n"
        "#kampanya #indirim #firsat #alisveris")
    print("OK:", mp4)
    return mp4


def main():
    idx = datetime.now().timetuple().tm_yday % len(URUNLER)
    video_uret(URUNLER[idx], idx)

if __name__ == "__main__":
    main()
