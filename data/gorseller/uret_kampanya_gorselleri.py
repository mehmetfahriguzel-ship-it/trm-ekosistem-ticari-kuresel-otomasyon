#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ariz Ped kampanya görsel konsept çıktısı üretici (PIL, çevrimdışı).

Generatif servis (ImageGen) kullanılamadığında yetkili fallback: Meta
boyut kurallarına uygun, yüksek çözünürlüklü YER TUTUCU konsept görselleri.
Sağlık iddiası içermez; yalnızca kampanyanın olgusal vurguları (Güney Kore
AR-GE üretimi, Tiens küresel dağıtım, nefes alabilen steril yapı) yer alır.

Çıktılar:
  ariz_ped_gorsel_01_kare_1080x1080.png   (Instagram/FB 1:1 feed)
  ariz_ped_gorsel_02_dikey_1080x1350.png  (Instagram/FB 4:5 dikey feed)
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

BURASI = Path(__file__).resolve().parent


def _font(punto):
    for yol in ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(yol, punto)
        except OSError:
            continue
    return ImageFont.load_default()


def _gradyan(w, h, ust, alt):
    taban = Image.new("RGB", (w, h), ust)
    draw = ImageDraw.Draw(taban)
    for y in range(h):
        t = y / max(1, h - 1)
        renk = tuple(int(ust[i] + (alt[i] - ust[i]) * t) for i in range(3))
        draw.line([(0, y), (w, y)], fill=renk)
    return taban


def _nefes_katmanlari(draw, w, h, merkez_y, renk):
    # Nefes alabilen katmanlı steril yapıyı temsil eden yumuşak yayalar + hava akış noktaları
    for k in range(6):
        offset = int((k - 2.5) * h * 0.045)
        yay = [ (x, merkez_y + offset + int(math.sin(x / w * math.pi * 2) * h * 0.02))
                for x in range(0, w + 1, 12) ]
        draw.line(yay, fill=renk, width=6)
    for i in range(40):
        x = (i * 97) % w
        y = merkez_y - h * 0.12 + ((i * 53) % int(h * 0.24))
        r = 3 + (i % 3)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))


def _ag_noktalari(draw, w, h, renk):
    # Tiens küresel dağıtım ağını temsil eden düğüm + bağlantı yayları
    noktalar = [(int(w * 0.2), int(h * 0.30)), (int(w * 0.5), int(h * 0.22)),
                (int(w * 0.8), int(h * 0.32)), (int(w * 0.35), int(h * 0.45)),
                (int(w * 0.65), int(h * 0.44)), (int(w * 0.5), int(h * 0.55))]
    for i, (x1, y1) in enumerate(noktalar):
        for x2, y2 in noktalar[i + 1:]:
            draw.line([(x1, y1), (x2, y2)], fill=renk, width=2)
    for x, y in noktalar:
        draw.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 255, 255),
                     outline=renk, width=3)


def _bant(img, metinler):
    draw = ImageDraw.Draw(img)
    w, h = img.size
    bant_y = int(h * 0.74)
    draw.rectangle([0, bant_y, w, h], fill=(255, 255, 255))
    draw.line([(0, bant_y), (w, bant_y)], fill=(70, 130, 180), width=4)
    y = bant_y + int(h * 0.03)
    for metin, punto, renk in metinler:
        f = _font(punto)
        bbox = draw.textbbox((0, 0), metin, font=f)
        x = (w - (bbox[2] - bbox[0])) // 2
        draw.text((x, y), metin, font=f, fill=renk)
        y += (bbox[3] - bbox[1]) + int(h * 0.018)


def kare():
    w = h = 1080
    img = _gradyan(w, h, (232, 244, 252), (206, 228, 244))
    draw = ImageDraw.Draw(img)
    _nefes_katmanlari(draw, w, h, int(h * 0.45), (120, 175, 215))
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    _bant(img, [("Ariz Ped", 84, (40, 70, 110)),
                ("Güney Kore AR-GE Üretimi", 40, (70, 110, 150)),
                ("Nefes Alabilen Modern Steril Yapı", 34, (90, 130, 165))])
    yol = BURASI / "ariz_ped_gorsel_01_kare_1080x1080.png"
    img.save(yol, "PNG")
    return yol


def dikey():
    w, h = 1080, 1350
    img = _gradyan(w, h, (236, 248, 246), (210, 232, 238))
    draw = ImageDraw.Draw(img)
    _ag_noktalari(draw, w, int(h * 0.7), (120, 180, 170))
    _nefes_katmanlari(draw, w, h, int(h * 0.52), (120, 175, 215))
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    _bant(img, [("Ariz Ped", 84, (40, 70, 110)),
                ("Tiens Küresel Dağıtım Ağı", 40, (70, 120, 130)),
                ("Güney Kore AR-GE · Günlük Konfor", 34, (90, 130, 165))])
    yol = BURASI / "ariz_ped_gorsel_02_dikey_1080x1350.png"
    img.save(yol, "PNG")
    return yol


if __name__ == "__main__":
    for p in (kare(), dikey()):
        print("URETILDI:", p.name)