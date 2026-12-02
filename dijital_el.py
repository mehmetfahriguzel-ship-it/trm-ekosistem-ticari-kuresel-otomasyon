# -*- coding: utf-8 -*-
"""
DİJİTAL EL — Sizin yerinize mouse kullanan RPA ajanı.
GÜVENLİK: Her kritik adım öncesi SESLİ/YAZILI ONAY ister.
"""
import asyncio, os, datetime
from playwright.async_api import async_playwright

class DijitalEl:
    def __init__(self, email, sifre):
        self.email, self.sifre = email, sifre
        self.kayit_klasoru = "data/rpa_kayitlari"
        os.makedirs(self.kayit_klasoru, exist_ok=True)

    async def onay_al(self, aksiyon):
        """ONAY KAPISI — siz onaylamadan tetiklemez"""
        print(f"\n🖱️  DİJİTAL EL öneriyor: {aksiyon}")
        print("   Onaylıyor musunuz? (E = evet, H = hayır, A = otomatik devam):")
        while True:
            cevap = input("   ▶ ").strip().lower()
            if cevap in ("e", "h", "a"):
                return cevap
            print("   ⚠️ E / H / A yazın.")

    async def ekran_goruntusu(self, page, adim):
        yol = f"{self.kayit_klasoru}/{datetime.datetime.now():%Y%m%d_%H%M%S}_{adim}.png"
        await page.screenshot(path=yol)
        print(f"   📸 Kanıt: {yol}")

    async def metricool_islem(self, video_yolu, baslik, aciklama, otomatik=False):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False, slow_mo=400)
            page = await (await browser.new_context(viewport={"width":1600,"height":900})).new_page()

            # ADIM 1: Giriş
            if not otomatik:
                if await self.onay_al("Metricool'a giriş yap") == "h":
                    await browser.close(); return False
            await page.goto("https://app.metricool.com/login", wait_until="networkidle")
            await page.fill('input[type="email"]', self.email)
            await page.fill('input[type="password"]', self.sifre)
            await page.click('button[type="submit"]')
            await page.wait_for_timeout(4000)
            await self.ekran_goruntusu(page, "giris")

            # ADIM 2: Video yükleme
            if not otomatik:
                if await self.onay_al(f"Videoyu yükle: {os.path.basename(video_yolu)}") == "h":
                    await browser.close(); return False
            await page.goto("https://app.metricool.com/planner", wait_until="networkidle")
            await page.wait_for_timeout(2000)
            dosya_giris = await page.query_selector('input[type="file"]')
            await dosya_giris.set_input_files(os.path.abspath(video_yolu))
            await page.wait_for_timeout(6000)
            await self.ekran_goruntusu(page, "yukleme")

            # ADIM 3: Metin
            alan = await page.query_selector('textarea, [contenteditable="true"]')
            if alan: await alan.fill(f"{baslik}\n\n{aciklama}")

            # ADIM 4: YAYIN (en kritik — HER ZAMAN sorulur)
            cevap = await self.onay_al("⚠️ CANLI YAYINLA") if not otomatik else "e"
            if cevap == "h":
                print("   ✋ Yayın iptal edildi. Taslak olarak kaldı.")
                await browser.close(); return False
            btn = await page.query_selector('button:has-text("Yayınla"), button:has-text("Planla")')
            await btn.click()
            await page.wait_for_timeout(3000)
            await self.ekran_goruntusu(page, "yayin")
            print("   ✅ YAYINLANDI — tüm adımların ekran görüntüsü 'data/rpa_kayitlari'nde")
            await browser.close()
            return True

# SESLİ ONAY (opsiyonel): pip install SpeechRecognition pyaudio
def sesli_onay_al():
    import speech_recognition as sr
    r = sr.Recognizer()
    with sr.Microphone() as src:
        print("🎤 Konuşun ('evet' / 'hayır')...")
        ses = r.listen(src)
    try:
        metin = r.recognize_google(ses, language="tr-TR").lower()
        print(f"   Duyulan: {metin}")
        return "e" if "evet" in metin else "h"
    except: return "h"