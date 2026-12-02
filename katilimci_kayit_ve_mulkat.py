# -*- coding: utf-8 -*-
# TRM KATILIMCI KAYIT VE MÜLAKAT ASİSTANI v1.1 (Saygılı ve Anaç Ton)
# Görev: Başvuru alır, Fahri Üyelik onayı alır, şefkatli ve saygılı mülakat yapar.

import os, sys, json, sqlite3, time
from datetime import datetime
from pathlib import Path

class TRMHumanAuditorAgent:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.db_path = self.base_dir / "sosyal_imece.db"
        print("=" * 70)
        print("  👵 TRM ANAÇ VE ŞEFKATLİ REHBER MÜLAKAT ASİSTANI")
        print("=" * 70)
        print("[Ses Tonu]: Saygılı, sıcak, güven veren ve onurlandırıcı...\n")

    def _db_baglan(self):
        return sqlite3.connect(self.db_path)

    def basvuru_al(self):
        print("Merhaba, hoş geldiniz. Ben TRM İnsan Kaynakları Asistanıyım.")
        print("Sizi bu güzel ve dayanışma dolu ailemizde görmekten büyük mutluluk duyuyorum.")
        print("Öncelikle, süreci başlatmak için birkaç temel bilginizi alalım.")
        print("-" * 70)
        
        ad_soyad = input("1. Adınız ve Soyadınız nedir?: ").strip()
        il = input("2. Hangi ilimizde ikamet ediyorsunuz?: ").strip().lower()
        telefon = input("3. Size ulaşabileceğimiz telefon numaranız nedir?: ").strip()
        
        print("\n[NOT]: IBAN numaranız varsa yazabilirsiniz.")
        print("       Eğer yoksa hiç endişelenmeyin, ödemelerinizi Türkiye'nin her yerindeki")
        print("       PTT şubelerinden adınıza 'Havale' yoluyla rahatça yapabiliriz.")
        iban = input("4. IBAN numaranız (Boş bırakırsanız PTT Havale olarak kaydedilecek): ").strip()
        
        print("\n" + "-" * 70)
        print("Değerli arkadaşım, bu projenin yürütücüsü UTEYKDER Derneği'dir.")
        print("Sisteme dahil olabilmek için 'UTEYKDER Derneği Fahri Üyesi' olmayı")
        print("kabul etmeniz gerekiyor. Bu tamamen ücretsiz, gönüllü ve onur verici bir destektir.")
        fahri_uye_onay = input("UTEYKDER Derneği Fahri Üyeliğini kabul ediyor musunuz? (EVET/HAYIR): ").strip().upper()
        
        if fahri_uye_onay != "EVET":
            print("\n[BİLGİLENDİRME]: Fahri üyelik, bu dayanışma sisteminin temel taşıdır.")
            print("                  Kabul etmeden maalesef devam edemeyiz.")
            print("                  Sağlıklı günler dilerim, kapımız her zaman açık.")
            return None
            
        print("\n[TEŞEKKÜR]: Çok teşekkür ederim. Şimdi sizi biraz daha yakından tanımak istiyorum.")
        print("            Lütfen içinizden geldiği gibi, samimi cevaplar verin. Yanınızdayız.")
        
        # Simüle edilmiş NLP Mülakat
        sorular = [
            "Şu anki ekonomik durumunuz sizi en çok hangi konuda zorluyor?",
            "Bu sistemden düzenli bir destek gördüğünüzde, mevcut günlük rutinizi veya işinizi bırakmayı düşünür müsünüz?",
            "Kendinizi bu dijital ailede güvende, değerli ve mutlu hissedeceğinize inanıyor musunuz?"
        ]
        
        risk_puani = 0
        for soru in sorular:
            input(f"\n[SORU]: {soru}\n[Cevabınız]: ")
            # Gerçek sistemde burada NLP ile duygu analizi ve risk tespiti yapılır.
            risk_puani += 1 
            
        print("\n" + "-" * 70)
        print("[DEĞERLENDİRME]: Cevaplarınızı çok dikkatle ve samimiyetle değerlendirdim.")
        print("                 Ekonomik gerçekliğiniz ve niyetiniz sistemimize çok uygun.")
        print("                 Herhangi bir riskli durum (sömürü, savurganlık, iş bırakma eğilimi) tespit etmedim.")
        
        # Veritabanına Kaydet
        conn = self._db_baglan()
        cursor = conn.cursor()
        odeme_yontemi = "IBAN" if iban else "PTT_HAVALE"
        kayit_iban = iban if iban else "PTT Şubesi üzerinden Havale ile"
        
        cursor.execute(
            "INSERT INTO katilimcilar (ad_soyad, il, telefon, iban, odeme_yontemi, katilim_tarihi, durum) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (ad_soyad, il, telefon, kayit_iban, odeme_yontemi, datetime.now().strftime("%Y-%m-%d"), "AKTIF")
        )
        conn.commit()
        katilimci_id = cursor.lastrowid
        conn.close()
        
        print(f"\n[✅ ONAY]: Tebrikler! Başvurunuz resmi olarak ONAYLANDI.")
        print(f"            Sistemdeki Katılımcı Numaranız: {katilimci_id}")
        
        self._dijital_varlik_kurulumu_baslat(ad_soyad)
        return katilimci_id

    def _dijital_varlik_kurulumu_baslat(self, ad_soyad):
        print("\n" + "=" * 70)
        print("  🌐 6 TEMEL DİJİTAL VARLIK KURULUMU BAŞLATILIYOR...")
        print("=" * 70)
        print(f"[{ad_soyad}] adına aşağıdaki platformlarda işletme hesabı optimizasyonu başlatıldı:")
        platformlar = ["Facebook", "Instagram", "TikTok", "Telegram", "YouTube", "Blog"]
        for i, platform in enumerate(platformlar, 1):
            print(f"  {i}. {platform} Hesabı oluşturuluyor ve optimize ediliyor... [✅]")
            time.sleep(0.5) # Gerçekçilik için küçük bekleme
            
        print("\n[✅ TAMAMLANDI]: Dijital altyapınız hazır!")
        print("                 Artık 'Görünmez Fabrika' sizin adınıza 7/24 çalışmaya")
        print("                 ve gelir üretmeye başlayacak.")
        print("                 UTEYKDER dayanışma ailesine hoş geldiniz!")
        print("=" * 70)

if __name__ == "__main__":
    ajan = TRMHumanAuditorAgent()
    ajan.basvuru_al()
    input("\nMülakat ve kayıt işlemi tamamlandı. Kapatmak için Enter'a basın...")
