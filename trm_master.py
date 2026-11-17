# -*- coding: utf-8 -*-
"""
TRM MASTER ORKESTRATÖR (Senkron Uyumlu)
Tek komutla: Avatar Fabrikası + Dijital El (RPA) çalıştırır.
"""
import sys
import os
from trm_avatar_fabrikasi import AvatarFabrikasi
from trm_dijital_el import DijitalEl

if __name__ == "__main__":
    prompt = " ".join(sys.argv[1:]) or "Arız Ped doğal koruma ve ferahlık tanıtımı"
    
    print("="*60)
    print("🚀 TRM MASTER BAŞLATILIYOR")
    print(f"📝 PROMPT: {prompt}")
    print("="*60)
    
    # 1. ADIM: Videoyu Üret
    print("\n[1/2] Avatar Fabrikası devrede...")
    video_yolu = AvatarFabrikasi().video_uret(prompt)
    
    if not video_yolu or not os.path.exists(video_yolu):
        print("❌ Video üretimi başarısız! İşlem durduruldu.")
        sys.exit(1)
    
    # 2. ADIM: Dijital El ile Metricool'a Yükle
    print("\n[2/2] Dijital El devrede...")
    email = os.getenv("METRICOOL_EMAIL", "trendurunlermarket@gmail.com")
    sifre = os.getenv("METRICOOL_PASSWORD", "")
    
    el = DijitalEl(email, sifre)
    aciklama = f"{prompt}\n\n#ArızPed #DoğalYaşam #CiltDostu #Ferahlık #AiRiZ"
    
    # Artık asyncio.run() YOK, doğrudan senkron çağırıyoruz!
    el.metricool_islem(video_yolu, prompt, aciklama)
    
    print("\n" + "="*60)
    print("🎉 İŞLEM TAMAMLANDI!")
    print("="*60)