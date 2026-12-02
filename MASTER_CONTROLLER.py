# -*- coding: utf-8 -*-
# TRM MASTER CONTROLLER v1.0 - Nirvana 10 Kule Koordinatörü
# Görev: Her 30 saniyede 10 modülü test eder, kırmızı yakalarsa otomatik savunma başlatır.

import os, sys, json, time, importlib
from datetime import datetime
from pathlib import Path

class MasterController:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.rapor_dosyasi = self.base_dir / "nirvana_saglik_raporu.json"
        self.kilitli_mod_dosyasi = self.base_dir / "sistem_kilitli_modu.flag"
        self.test_araligi = 30  # saniye
        
        self.kuleler = [
            {"id": 1, "ad": "Güvenlik Kalkanı", "dosya": "nirvana_shield_core.py", "modul": "nirvana_shield_core", "kritik": True},
            {"id": 2, "ad": "Otomatik Kurtarma", "dosya": "fail_safe_recovery.py", "modul": "fail_safe_recovery", "kritik": True},
            {"id": 3, "ad": "Veri Bütünlüğü", "dosya": "data_integrity_validator.py", "modul": "data_integrity_validator", "kritik": True},
            {"id": 4, "ad": "Performans İzleyici", "dosya": "performance_monitor.py", "modul": "performance_monitor", "kritik": False},
            {"id": 5, "ad": "Denetim Zinciri", "dosya": "audit_trail_manager.py", "modul": "audit_trail_manager", "kritik": True},
            {"id": 6, "ad": "Anahtar Rotasyonu", "dosya": "encryption_key_rotator.py", "modul": "encryption_key_rotator", "kritik": True},
            {"id": 7, "ad": "Felaket Kurtarma", "dosya": "backup_disaster_recovery.py", "modul": "backup_disaster_recovery", "kritik": True},
            {"id": 8, "ad": "DDoS Koruması", "dosya": "rate_limiter_ddos_protection.py", "modul": "rate_limiter_ddos_protection", "kritik": True},
            {"id": 9, "ad": "Yasal Uyumluluk", "dosya": "compliance_checker.py", "modul": "compliance_checker", "kritik": False},
            {"id": 10, "ad": "Olay Müdahale", "dosya": "incident_response_manager.py", "modul": "incident_response_manager", "kritik": True},
        ]
        
        print("=" * 70)
        print("  🎯 TRM MASTER CONTROLLER v1.0 BAŞLATILDI")
        print("=" * 70)

    def modul_test_et(self, kule):
        """Bir modülü test eder ve durumunu döndürür."""
        dosya_yolu = self.base_dir / kule["dosya"]
        
        # Test 1: Dosya var mı?
        if not dosya_yolu.exists():
            return {"durum": "KIRMIZI", "icon": "🔴", "sebep": "Dosya eksik"}
        
        # Test 2: Import edilebilir mi?
        try:
            if kule["modul"] in sys.modules:
                importlib.reload(sys.modules[kule["modul"]])
            else:
                importlib.import_module(kule["modul"])
        except Exception as e:
            return {"durum": "KIRMIZI", "icon": "🔴", "sebep": f"Import hatası: {str(e)[:50]}"}
        
        # Test 3: Boyutu makul mü?
        boyut = dosya_yolu.stat().st_size
        if boyut < 100:
            return {"durum": "SARI", "icon": "🟡", "sebep": f"Şüpheli küçük ({boyut} byte)"}
        
        return {"durum": "YESIL", "icon": "🟢", "sebep": f"Sağlam ({boyut} byte)"}

    def kilitli_mod_kontrol(self):
        """Sistem kilitli modda mı kontrol et."""
        return self.kilitli_mod_dosyasi.exists()

    def otomatik_savunma_baslat(self, arizali_kuleler):
        """Kritik kule arızalanırsa otomatik savunma başlat."""
        if self.kilitli_mod_kontrol():
            print("  ⚠️ Sistem zaten KİLİTLİ MOD'da, tekrar tetiklenmedi.")
            return
        
        print(f"\n  🚨 KRİTİK ARIZA TESPİT EDİLDİ! {len(arizali_kuleler)} kritik kule arızalı!")
        for k in arizali_kuleler:
            print(f"     -> {k['icon']} {k['ad']}: {k['sebep']}")
        
        # Kilitli mod bayrağı oluştur
        with open(self.kilitli_mod_dosyasi, "w", encoding="utf-8") as f:
            f.write(f"KILITLI: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {', '.join([k['ad'] for k in arizali_kuleler])}")
        print("  🛑 Sistem OTOMATİK olarak KİLİTLİ MOD'a alındı!")
        
        # Incident Response'ı tetikle (varsa)
        try:
            from incident_response_manager import IncidentResponseManager
            irm = IncidentResponseManager()
            irm.kilitli_modu_aktiflestir("Master Controller otomatik tetikledi")
            irm.otomatik_bildirim_gonder("KRITIK_KULE_ARIZASI", f"{len(arizali_kuleler)} kritik kule arızalı")
        except Exception as e:
            print(f"  ⚠️ Incident Response tetiklenemedi: {e}")

    def tek_tarama_yap(self):
        """Tek seferlik tarama yap ve raporu oluştur."""
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Tarama başlatıldı...")
        
        sonuclar = []
        arizali_kritik = []
        yesil_sayisi = 0
        
        for kule in self.kuleler:
            sonuc = self.modul_test_et(kule)
            sonuc["id"] = kule["id"]
            sonuc["ad"] = kule["ad"]
            sonuc["kritik"] = kule["kritik"]
            sonuclar.append(sonuc)
            
            if sonuc["durum"] == "YESIL":
                yesil_sayisi += 1
            elif kule["kritik"] and sonuc["durum"] == "KIRMIZI":
                arizali_kritik.append(sonuc)
        
        # Rapor oluştur
        rapor = {
            "tarama_zamani": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "genel_durum": "YESIL" if yesil_sayisi == 10 else ("SARI" if yesil_sayisi >= 7 else "KIRMIZI"),
            "saglam_kule": yesil_sayisi,
            "toplam_kule": 10,
            "kuleler": sonuclar,
            "kilitli_mod": self.kilitli_mod_kontrol()
        }
        
        with open(self.rapor_dosyasi, "w", encoding="utf-8") as f:
            json.dump(rapor, f, indent=4, ensure_ascii=False)
        
        print(f"  📊 Sonuç: {yesil_sayisi}/10 sağlam | Genel: {rapor['genel_durum']}")
        
        # Otomatik savunma kontrolü
        if arizali_kritik:
            self.otomatik_savunma_baslat(arizali_kritik)
        
        return rapor

    def surekli_izleme_modu(self):
        """Sürekli izleme modu (her 30 saniyede tarama)."""
        print(f"\n  🔄 Sürekli izleme modu aktif (her {self.test_araligi} saniyede tarama)")
        print("  ⏹️ Durdurmak için Ctrl+C bas\n")
        
        try:
            while True:
                self.tek_tarama_yap()
                time.sleep(self.test_araligi)
        except KeyboardInterrupt:
            print("\n  ⏹️ İzleme durduruldu.")

if __name__ == "__main__":
    controller = MasterController()
    
    print("\n[MOD SEÇİMİ]")
    print("  1. Tek tarama yap ve çık")
    print("  2. Sürekli izleme modu (her 30 saniye)")
    
    secim = input("\nSeçiminiz (1 veya 2, boş bırakırsanız 1): ").strip()
    
    if secim == "2":
        controller.surekli_izleme_modu()
    else:
        controller.tek_tarama_yap()
        print("\n" + "=" * 70)
        print("  ✅ TEK TARAMA TAMAMLANDI!")
        print(f"  📄 Rapor kaydedildi: {controller.rapor_dosyasi.name}")
        print("=" * 70)
        input("\nKapatmak için Enter'a basın...")
