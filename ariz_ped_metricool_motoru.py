# -*- coding: utf-8 -*-
"""Ariz Ped için gerçek görsel, çözülebilir H.264 MP4 ve Metricool CSV takvimi üreten motor."""
import csv
import os
import sys
from datetime import datetime, timedelta

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Eksik bağımlılık: Pillow. Kurulum: pip install Pillow")
try:
    import numpy as np
except ImportError:
    sys.exit("Eksik bağımlılık: numpy. Kurulum: pip install numpy")
try:
    import imageio_ffmpeg
except ImportError:
    sys.exit("Eksik bağımlılık: imageio-ffmpeg. Kurulum: pip install imageio-ffmpeg")

OUTPUT_DIR = r"C:\Users\Habitat\Desktop\trm-ekosistem-ticari-kuresel-otomasyon"
IMG_PATH = os.path.join(OUTPUT_DIR, "ariz_ped_gorsel_gercek.png")
VID_PATH = os.path.join(OUTPUT_DIR, "ariz_ped_video_gercek.mp4")
CSV_PATH = os.path.join(OUTPUT_DIR, "metricool_ariz_ped_takvim.csv")

CREAM = (250, 244, 238)
PINK_LIGHT = (247, 226, 233)
PINK = (214, 143, 168)
PINK_DEEP = (176, 96, 128)
INK = (60, 42, 50)

FONT_BOLD = [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf"]
FONT_REG = [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]

TITLE = "ARIZ PED"
SUBTITLE = "DOĞAL KORUMA VE FERAHLIK"
TAGLINE = "Gün boyu ferahlık • Cilt dostu konfor"
HASHTAGS = "#ArizPed  #DoğalYaşam"


def load_font(size, bold=True):
    for path in (FONT_BOLD if bold else FONT_REG):
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default(size)


def fit_font(text, max_width, start_size, bold=True):
    size = start_size
    while size > 12:
        font = load_font(size, bold)
        if font.getlength(text) <= max_width:
            return font
        size -= 2
    return load_font(12, bold)


def clamp01(x):
    return max(0.0, min(1.0, x))


def gradient(size):
    w, h = size
    top = np.array(CREAM, dtype=float)
    bot = np.array(PINK_LIGHT, dtype=float)
    t = np.linspace(0.0, 1.0, h)[:, None, None]
    row = (top * (1 - t) + bot * t).astype("uint8")
    arr = np.repeat(row, w, axis=1)
    return Image.fromarray(arr, "RGB")


def draw_sprout(d, cx, cy, scale, color):
    s = scale
    lw = max(2, int(3 * s))
    d.line([(cx, cy + 44 * s), (cx, cy - 12 * s)], fill=color, width=lw)
    d.ellipse([cx - 48 * s, cy - 30 * s, cx - 6 * s, cy + 8 * s], outline=color, width=lw)
    d.ellipse([cx + 6 * s, cy - 30 * s, cx + 48 * s, cy + 8 * s], outline=color, width=lw)
    d.ellipse([cx - 17 * s, cy - 56 * s, cx + 17 * s, cy - 14 * s], outline=color, width=lw)


def make_image():
    img = gradient((1080, 1080))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([40, 40, 1040, 1040], radius=44, outline=PINK, width=6)
    draw_sprout(d, 540, 250, 1.7, PINK_DEEP)
    d.text((540, 470), TITLE, font=load_font(130, True), fill=INK, anchor="mm")
    d.text((540, 580), SUBTITLE, font=fit_font(SUBTITLE, 900, 52, True), fill=PINK_DEEP, anchor="mm")
    d.line([(330, 650), (750, 650)], fill=PINK, width=3)
    d.text((540, 940), TAGLINE, font=fit_font(TAGLINE, 900, 38, False), fill=INK, anchor="mm")
    d.text((540, 995), HASHTAGS, font=load_font(32, True), fill=PINK_DEEP, anchor="mm")
    img.save(IMG_PATH, "PNG")
    return IMG_PATH


def make_video():
    w, h, fps, seconds = 720, 720, 24, 5
    total = fps * seconds
    base = gradient((w, h)).convert("RGBA")
    fonts = {
        "brand": load_font(76, True),
        "sub": fit_font(SUBTITLE, 640, 32, True),
        "foot": fit_font(TAGLINE, 640, 26, False),
        "tag": load_font(24, True),
    }
    gen = imageio_ffmpeg.write_frames(
        VID_PATH, (w, h), fps=fps, codec="libx264",
        pix_fmt_in="rgb24", pix_fmt_out="yuv420p", quality=8, macro_block_size=16,
    )
    gen.send(None)
    try:
        for i in range(total):
            ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            d.rounded_rectangle([24, 24, w - 24, h - 24], radius=28, outline=PINK + (255,), width=4)
            draw_sprout(d, w // 2, 150, 1.15, PINK_DEEP + (255,))
            a1 = int(255 * clamp01((i - 4) / 22))
            d.text((w // 2, 300), TITLE, font=fonts["brand"], fill=INK + (a1,), anchor="mm")
            p = clamp01((i - 16) / 24)
            d.text((w // 2, int(372 + (1 - p) * 30)), SUBTITLE, font=fonts["sub"],
                   fill=PINK_DEEP + (int(255 * p),), anchor="mm")
            a2 = int(255 * clamp01((i - 60) / 20))
            d.text((w // 2, h - 96), TAGLINE, font=fonts["foot"], fill=INK + (a2,), anchor="mm")
            d.text((w // 2, h - 56), HASHTAGS, font=fonts["tag"], fill=PINK_DEEP + (a2,), anchor="mm")
            frame = Image.alpha_composite(base, ov).convert("RGB")
            gen.send(frame.tobytes())
    finally:
        gen.close()
    return VID_PATH


def build_calendar():
    base = datetime.now()
    posts = [
        (1, "10:00", "🌸 Ariz Ped ile tanışın: gün boyu ferahlık ve yumuşak konfor bir arada. "
                     "Cilt dostu yapısıyla her anınızda yanınızda. ✨ #ArizPed #GünBoyuFerahlık #CiltDostu", IMG_PATH),
        (3, "14:30", "🌿 Hafif, nefes alan ve konforlu. Ariz Ped'in doğallıktan ilham alan tasarımını keşfedin; "
                     "günün temposuna güvenle ayak uydurun. ✨ #ArizPed #DoğalYaşam #Konfor", VID_PATH),
        (5, "09:30", "🌿 Doğallığı ve yumuşaklığı sevenler için Ariz Ped. Kendinize iyi bakmanın en konforlu hali. "
                     "🌸 #ArizPed #CiltDostuKonfor #Ferahlık", IMG_PATH),
        (7, "18:00", "✨ Sizin gün boyu ferahlık sırrınız ne? Yorumlarda buluşalım; Ariz Ped ile konforu birlikte "
                     "keşfedelim. 🌸 #ArizPed #GünlükKonfor #DoğalYaşam", IMG_PATH),
    ]
    rows = []
    for offset, tm, text, media in posts:
        rows.append({
            "date": (base + timedelta(days=offset)).strftime("%Y-%m-%d"),
            "time": tm,
            "text": text,
            "media": media,
        })
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "time", "text", "media"])
        writer.writeheader()
        writer.writerows(rows)
    return CSV_PATH


def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            pass
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print("--- Ariz Ped Otonom İçerik Motoru ---")
    print(f"[+] Görsel: {make_image()}")
    print(f"[+] Video (H.264 MP4): {make_video()}")
    print(f"[+] CSV takvim: {build_calendar()}")
    print("ARİZ PED TİCARİ MOTOR TAMAMLANDI - PARA KAZANMAYA HAZIR")


if __name__ == "__main__":
    main()