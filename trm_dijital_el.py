# -*- coding: utf-8 -*-
"""
TRM DİJİTAL EL (Kurşun Geçirmez Sürüm)
Otomasyon engellenirse, otomatik olarak Manuel Yedek Moduna geçer.
"""
import os
import datetime
import webbrowser
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options

class DijitalEl:
    def __init__(self, email, sifre):
        self.email = email
        self.sifre = sifre
        self.kayit_klasoru = "data/rpa_kayitlari"
        os.makedirs(self.kayit_klasoru, exist_ok=True)

    def onay_al(self, aksiyon):
        print(f"\n🖱️ DİJİTAL EL: {aksiyon}")
        print("   Seçiminiz (E=Otomatik Dene, M=Manuel Aç, H=İptal):")
        while True:
            cevap = input("   ▶ ").strip().lower()
            if cevap in ("e", "h", "m"): return cevap
            print("   ⚠️ Lütfen E, H veya M yazın.")

    def manuel_mod_ac(self, video_yolu):
        """Otomasyon başarısız olursa devreye giren kurtarıcı mod"""
        print("\n" + "="*60)
        print("🛡️ KORUMA MODU DEVREDE (Windows Güvenlik Engeli Algılandı)")
        print("="*60)
        print("✅ Video başarıyla oluşturuldu:")
        print(f"   📁 {os.path.abspath(video_yolu)}")
        print("\n🌐 Tarayıcınızda Metricool Planlayıcı açılıyor...")
        print("👉 Lütfen yukarıdaki videoyu Metricool'daki 'Yeni Gönderi' alanına")
        print("   sürükleyip bırakın. Açıklamayı kendisi dolduracaktır.")
        print("="*60)
        
        webbrowser.open("https://app.metricool.com/planner")
        input("\n⏸️ Yükleme işlemini tamamladığınızda burada Enter'a basın...")
        return True

    def metricool_islem(self, video_yolu, baslik, aciklama, otomatik=False):
        abs_video_yolu = os.path.abspath(video_yolu)
        
        if not otomatik:
            secim = self.onay_al("Metricool'a otomatik giriş yapılsın mı?")
            if secim == "h":
                print("   ✋ İşlem iptal edildi.")
                return False
            elif secim == "m":
                return self.manuel_mod_ac(video_yolu)

        # OTOMATİK MOD DENEMESİ
        print("🤖 Otomatik mod deneniyor...")
        chrome_options = Options()
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--remote-debugging-port=9222")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        driver = None
        try:
            driver = webdriver.Chrome(options=chrome_options)
            driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
                "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            })
            
            print("🔐 Metricool açılıyor...")
            driver.get("https://app.metricool.com/login")
            time.sleep(4)
            
            email_input = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, "email")))
            email_input.clear()
            email_input.send_keys(self.email)
            
            password_input = driver.find_element(By.NAME, "password")
            password_input.clear()
            password_input.send_keys(self.sifre)
            
            driver.find_element(By.XPATH, "//button[@type='submit']").click()
            print("   ✅ Bilgiler girildi, giriş yapılıyor...")
            time.sleep(6)
            
            print("📅 Planlayıcıya gidiliyor...")
            driver.get("https://app.metricool.com/planner")
            time.sleep(4)
            
            driver.find_element(By.XPATH, "//button[contains(text(), 'Yeni gönderi') or contains(text(), 'New post')]").click()
            time.sleep(2)
            
            driver.find_element(By.XPATH, "//input[@type='file']").send_keys(abs_video_yolu)
            print("   ⏳ Video yükleniyor...")
            time.sleep(10)
            
            try:
                desc_area = driver.find_element(By.XPATH, "//textarea | //*[contenteditable='true']")
                desc_area.clear()
                desc_area.send_keys(f"{baslik}\n\n{aciklama}")
            except: pass
            
            print("   ✅ Yükleme tamamlandı. Son onay bekleniyor...")
            cevap = self.onay_al("⚠️ CANLI YAYINLA?")
            if cevap == "h":
                print("   ✋ İptal edildi.")
                return False
                
            driver.find_element(By.XPATH, "//button[contains(text(), 'Yayınla') or contains(text(), 'Publish') or contains(text(), 'Planla')]").click()
            time.sleep(4)
            print("   ✅ YAYINLANDI!")
            
            input("\n   ⏸️ Başarılı. Kapatmak için Enter'a basın...")
            return True
            
        except Exception as e:
            print(f"\n⚠️ Otomasyon engellendi: {str(e)[:100]}...")
            print("🛡️ Hemen Manuel Yedek Moduna geçiliyor...\n")
            return self.manuel_mod_ac(video_yolu)
            
        finally:
            if driver:
                try:
                    driver.quit()
                except:
                    pass