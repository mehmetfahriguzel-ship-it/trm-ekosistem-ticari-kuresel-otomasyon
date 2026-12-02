# -*- coding: utf-8 -*-
# TRM KURULUM SİHİRBAZI: ŞİFRELERİ GÜVENLİ KASAYA MÜHÜRLE
# Bu script, açıkta kalan şifreleri kasaya koyar ve ana dizindeki hassas dosyaları siler.

import os
import sys
from pathlib import Path
from dpapi_vault import DPAPIKasa

def sil_dosya(dosya_adi):
    if os.path.isfile(dosya_adi):
        os.remove(dosya_adi)
        print(f"[SİLİNDİ] {dosya_adi} güvenli şekilde silindi.")

def main():
    print("=" * 60)
    print("  TRM KURULUM SİHİRBAZI: ŞİFRE MÜHÜRLEME")
    print("=" * 60)
    print("\n[DİKKAT] Bu işlem, şifrelerinizi Windows DPAPI ile şifreler.")
    print("Şifreler sadece BU BİLGİSAYARDA ve SENİN HESABINDA açılır.")
    print("-" * 60)
    
    kasa = DPAPIKasa()
    
    # Şifrelenecek alanlar
    alanlar = [
        ("TELEGRAM_BOT_TOKEN", "Telegram Bot Token (BotFather'dan)"),
        ("N8N_WEBHOOK_URL", "n8n Webhook URL'si"),
        ("METRICOOL_API_KEY", "Metricool API Anahtarı"),
        ("GOOGLE_SERVICE_ACCOUNT", "Google Cloud Service Account JSON içeriği (veya dosya yolu)"),
        ("WHATSAPP_API_TOKEN", "WhatsApp Business API Token (Varsa)"),
        ("DIGER_NOT", "Ekstra not veya şifre (Varsa)")
    ]
    
    print("\nLütfen şifrelerinizi girin. (Boş bırakmak için sadece Enter'a basın)\n")
    
    for anahtar, aciklama in alanlar:
        deger = input(f"{aciklama} [{anahtar}]: ").strip()
        if deger:
            kasa.kaydet(anahtar, deger)
        else:
            print(f"[ATLA] {anahtar} boş bırakıldı.")
            
    print("\n" + "-" * 60)
    print("[UYARI] Ana dizinde açıkta kalan hassas dosyalar silinecek!")
    onay = input("Devam etmek için 'EVET' yazın: ").strip().upper()
    
    if onay == "EVET":
        print("\n[TEMİZLİK] Açıkta kalan dosyalar siliniyor...")
        sil_dosya("api_keys.json")
        sil_dosya("secrets.env")
        sil_dosya("config.env")
        sil_dosya("service_account.json")
        sil_dosya("metricool_girdi.env")
        sil_dosya("ceo_access_control.json")
        
        print("\n✅ İŞLEM TAMAMLANDI!")
        print("Artık şifreleriniz sadece '99_Guvenli_Kasa/guvenli_kasa.dat' içinde.")
        print("Bu dosyayı çalsalar bile, sadece senin bilgisayarın okuyabilir.")
    else:
        print("\n[İPTAL] Temizlik işlemi durduruldu. Şifreler kasaya kaydedildi.")
        
    print("=" * 60)
    input("Kapatmak için Enter'a basın...")

if __name__ == "__main__":
    main()