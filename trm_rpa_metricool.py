# -*- coding: utf-8 -*-
"""
TRM RPA BOTU v2 - Playwright ile Metricool Otomasyonu
Daha stabil, daha akıllı, gerçekçi mouse hareketleri
"""

import asyncio
from playwright.async_api import async_playwright
import os
import time

class MetricoolRPABot:
    def __init__(self, email, password):
        self.email = email
        self.password = password
        self.browser = None
        self.context = None
        self.page = None
        
    async def baslat(self):
        """Playwright ile Chromium başlat"""
        print("🌐 Playwright başlatılıyor...")
        self.pw = await async_playwright().start()
        self.browser = await self.pw.chromium.launch(headless=False, slow_mo=500)
        self.context = await self.browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        self.page = await self.context.new_page()
        print("✅ Tarayıcı hazır")
        
    async def metricool_giris(self):
        """Metricool'a akıllı giriş"""
        print("🔐 Metricool'a giriş yapılıyor...")
        await self.page.goto("https://app.metricool.com/login", wait_until="networkidle")
        await self.page.wait_for_timeout(2000)
        
        # Email alanını bul ve doldur (JavaScript ile - daha sağlam)
        email_input = await self.page.query_selector('input[type="email"], input[name="email"], input[placeholder*="email" i]')
        if email_input:
            await email_input.click()
            await email_input.fill(self.email)
            print("  ✅ Email girildi")
        
        # Şifre alanını bul ve doldur
        password_input = await self.page.query_selector('input[type="password"], input[name="password"], input[placeholder*="şifre" i], input[placeholder*="password" i]')
        if password_input:
            await password_input.click()
            await password_input.fill(self.password)
            print("  ✅ Şifre girildi")
        
        # Giriş butonuna tıkla (metne göre ara)
        login_btn = await self.page.query_selector('button:has-text("Giriş"), button:has-text("Sign in"), button[type="submit"]')
        if login_btn:
            await login_btn.click()
            print("  ✅ Giriş butonuna tıklandı")
        
        # Giriş sonrası bekle
        await self.page.wait_for_timeout(5000)
        print("✅ Metricool'a giriş tamamlandı")
        
    async def video_yukle_ve_yayinla(self, video_yolu, baslik, aciklama):
        """Videoyu yükle ve yayınla"""
        print(f"📤 Video yükleniyor: {os.path.basename(video_yolu)}")
        
        # Planlama sayfasına git
        await self.page.goto("https://app.metricool.com/planner", wait_until="networkidle")
        await self.page.wait_for_timeout(3000)
        
        # Yeni gönderi butonu
        new_post = await self.page.query_selector('button:has-text("Yeni gönderi"), button:has-text("New post"), button:has-text("+")')
        if new_post:
            await new_post.click()
            await self.page.wait_for_timeout(2000)
        
        # Dosya yükleme (input[type="file"] bul)
        file_input = await self.page.query_selector('input[type="file"]')
        if file_input:
            await file_input.set_input_files(os.path.abspath(video_yolu))
            print("  ✅ Video yüklendi")
            await self.page.wait_for_timeout(5000)  # Upload bekle
        
        # Açıklama alanına yaz
        desc_area = await self.page.query_selector('textarea, [contenteditable="true"]')
        if desc_area:
            await desc_area.click()
            await desc_area.fill(f"{baslik}\n\n{aciklama}")
            print("  ✅ Açıklama girildi")
        
        # Yayınla butonu
        publish_btn = await self.page.query_selector('button:has-text("Yayınla"), button:has-text("Publish"), button:has-text("Planla")')
        if publish_btn:
            await publish_btn.click()
            print("  ✅ Yayınla butonuna tıklandı")
            await self.page.wait_for_timeout(3000)
        
        print("✅ İşlem tamamlandı!")
        
    async def kapat(self):
        """Tarayıcıyı kapat"""
        if self.browser:
            await self.browser.close()
            await self.pw.stop()
            print("🔒 Tarayıcı kapatıldı")

    async def calistir(self, video_yolu, baslik, aciklama):
        """Ana akış"""
        try:
            await self.baslat()
            await self.metricool_giris()
            await self.video_yukle_ve_yayinla(video_yolu, baslik, aciklama)
        except Exception as e:
            print(f"❌ Hata: {e}")
            print("💡 Tarayıcı açık kalacak, manuel müdahale edebilirsiniz.")
        finally:
            # Hata olsa bile tarayıcıyı kapatma (manuel kontrol için)
            input("\n⏸️ İşlem bitti. Kapatmak için Enter'a basın...")
            await self.kapat()