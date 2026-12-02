# -*- coding: utf-8 -*-
# TRM NIRVANA STATUS DASHBOARD v1.0 - 10 Kule Sağlık Paneli
# Gorev: Tum Nirvana modullerini tek komutla tarar, yesil/kirmizi isik verir.

import os, sys, json, time, sqlite3
from datetime import datetime
from pathlib import Path

import sys
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


class NirvanaStatusDashboard:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.rapor_dosyasi = self.base_dir / "nirvana_saglik_raporu.json"
        
        # 10 Nirvana Kulesi + 6 Temel Motor
        self.kuleler = [
            {"dosya": "nirvana_shield_core.py", "ad": "1. Guvenlik Kalkani", "modul": "nirvana_shield_core"},
            {"dosya": "fail_safe_recovery.py", "ad": "2. Otomatik Kurtarma", "modul": "fail_safe_recovery"},
            {"dosya": "data_integrity_validator.py", "ad": "3. Veri Butunlugu", "modul": "data_integrity_validator"},
            {"dosya": "performance_monitor.py", "ad": "4. Performans Izleyici", "modul": "performance_monitor"},
            {"dosya": "audit_trail_manager.py", "ad": "5. Denetim Zinciri", "modul": "audit_trail_manager"},
            {"dosya": "encryption_key_rotator.py", "ad": "6. Anahtar Rotasyonu", "modul": "encryption_key_rotator"},
            {"dosya": "backup_disaster_recovery.py", "ad": "7. Felaket Kurtarma", "modul": "backup_disaster_recovery"},
            {"dosya": "rate_limiter_ddos_protection.py", "ad": "8. DDoS Korumasi", "modul": "rate_limiter_ddos_protection"},
            {"dosya": "compliance_checker.py", "ad": "9. Yasal Uyumluluk", "modul": "compliance_checker"},
            {"dosya": "incident_response_manager.py", "ad": "10. Olay Mudehale", "modul": "incident_response_manager"},
        ]
        
        self.temel_motorlar = [
            {"dosya": "payout_engine.py", "ad": "Odeme Motoru v3.1"},
            {"dosya": "il_bazli_refah_ai.py", "ad": "Il Bazli Refah AI"},
            {"dosya": "dpapi_vault.py", "ad": "DPAPI Guvenlik Kasasi"},
            {"dosya": "master_imece_dongusu.py", "ad": "A'dan Z'ye Master Dongu"},
            {"dosya": "aylik_sifirlama.py", "ad": "Aylik Sifirlama Motoru"},
            {"dosya": "katilimci_kayit_ve_mulkat.py", "ad": "Anac Rehber Mulakat"},
            {"dosya": "hesap_isinma_algoritmasi.py", "ad": "Hesap Isinma Algoritmasi"},
        ]
        
        print("=" * 78)
        print("  🏰 TRM NIRVANA STATUS DASHBOARD v1.0 - 10 KULE SAĞLIK PANELİ")
        print("=" * 78)
        print(f"  Tarama Zamani: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}")
        print(f"  Sistem Versiyonu: TRM Nirvana v4.0 + Uluslararasi TRM v2.0")
        print(f"  Yasal Cerceve: UTEYKDER Dernegi ve IR-SA AS. Protokol")
        print("=" * 78)

    def kule_tara(self, kule):
        """Tek bir kuleyi tarar ve durumunu dondurur."""
        dosya_yolu = self.base_dir / kule["dosya"]
        
        # 1. Dosya var mi?
        if not dosya_yolu.exists():
            return {"durum": "EKSİK", "icon": "🔴", "detay": "Dosya bulunamadi"}
        
        # 2. Import edilebilir mi?
        try:
            __import__(kule["modul"])
        except Exception as e:
            return {"durum": "ARIZALI", "icon": "🔴", "detay": f"Import hatasi: {str(e)[:40]}"}
        
        # 3. Boyut kontrolu (bos dosya olmamali)
        boyut = dosya_yolu.stat().st_size
        if boyut < 100:
            return {"durum": "ZAYIF", "icon": "🟡", "detay": f"Dosya cok kucuk ({boyut} byte)"}
        
        return {"durum": "SAĞLAM", "icon": "🟢", "detay": f"{boyut} byte, aktif"}

    def temel_motor_tara(self, motor):
        """Temel motor dosyalarini tarar."""
        dosya_yolu = self.base_dir / motor["dosya"]
        if not dosya_yolu.exists():
            return {"durum": "EKSİK", "icon": "🔴"}
        return {"durum": "HAZIR", "icon": "🟢"}

    def veritabani_kontrol(self):
        """Ana veritabani dosyasinin durumunu kontrol eder."""
        db_yolu = self.base_dir / "sosyal_imece.db"
        if not db_yolu.exists():
            return "🔴 Veritabani yok"
        try:
            conn = sqlite3.connect(db_yolu)
            cursor = conn.cursor()
            cursor.execute("PRAGMA integrity_check")
            sonuc = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM katilimcilar")
            kisi_sayisi = cursor.fetchone()[0]
            conn.close()
            if sonuc == "ok":
                return f"🟢 Saglam ({kisi_sayisi} katilimci)"
            else:
                return f"🔴 Bozuk: {sonuc}"
        except Exception as e:
            return f"🔴 Hata: {str(e)[:30]}"

    def tam_tarama(self):
        """Tum kuleleri ve motorlari tarar, nihai raporu verir."""
        
        # --- BOLUM 1: NIRVANA 10 KULESİ ---
        print("\n" + "=" * 78)
        print("  🏰 BÖLÜM 1: NIRVANA 10 KULESİ (GÜVENLİK KATMANI)")
        print("=" * 78)
        
        kule_sonuclari = []
        yesil_kule = 0
        for kule in self.kuleler:
            sonuc = self.kule_tara(kule)
            kule_sonuclari.append({"kule": kule["ad"], **sonuc})
            print(f"  {sonuc['icon']} {kule['ad']:<30} | {sonuc['durum']:<8} | {sonuc['detay']}")
            if sonuc["durum"] == "SAĞLAM":
                yesil_kule += 1
        
        kule_oran = (yesil_kule / len(self.kuleler)) * 100
        print(f"\n  📊 Kule Sagligi: {yesil_kule}/{len(self.kuleler)} (%{kule_oran:.1f})")

        # --- BOLUM 2: TEMEL MOTORLAR ---
        print("\n" + "=" * 78)
        print("  ⚙️ BÖLÜM 2: TEMEL MOTORLAR (FİNANSAL OMURGA)")
        print("=" * 78)
        
        motor_sonuclari = []
        yesil_motor = 0
        for motor in self.temel_motorlar:
            sonuc = self.temel_motor_tara(motor)
            motor_sonuclari.append({"motor": motor["ad"], **sonuc})
            print(f"  {sonuc['icon']} {motor['ad']:<35} | {sonuc['durum']}")
            if sonuc["durum"] == "HAZIR":
                yesil_motor += 1
        
        motor_oran = (yesil_motor / len(self.temel_motorlar)) * 100
        print(f"\n  📊 Motor Sagligi: {yesil_motor}/{len(self.temel_motorlar)} (%{motor_oran:.1f})")

        # --- BOLUM 3: VERITABANI ---
        print("\n" + "=" * 78)
        print("  💾 BÖLÜM 3: VERİTABANI DURUMU")
        print("=" * 78)
        db_durum = self.veritabani_kontrol()
        print(f"  {db_durum}")

        # --- FINAL KARAR ---
        print("\n" + "=" * 78)
        print("  🎯 NİHAİ NIRVANA KARARI")
        print("=" * 78)
        
        genel_saglik = (kule_oran + motor_oran) / 2
        if genel_saglik >= 99:
            final_icon = "🟢"
            final_mesaj = "SİSTEM %99.9 HAZIR! CANLIYA ALMA ONAYI VERİLEBİLİR."
            final_durum = "GO_LIVE_ONAYLI"
        elif genel_saglik >= 85:
            final_icon = "🟡"
            final_mesaj = "SİSTEM BÜYÜK ÖLÇÜDE HAZIR. Eksik kuleler tamamlanmali."
            final_durum = "HAZIRLIK_ASAMASI"
        else:
            final_icon = "🔴"
            final_mesaj = "SİSTEM HENÜZ HAZIR DEĞİL. Kritik eksikler mevcut."
            final_durum = "HAZIR_DEGIL"
        
        print(f"  {final_icon} Genel Saglik: %{genel_saglik:.1f}")
        print(f"  {final_icon} {final_mesaj}")
        print("=" * 78)
        
        # --- JSON RAPOR ---
        rapor = {
            "tarama_tarihi": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "genel_saglik_yuzde": round(genel_saglik, 2),
            "kule_sagligi": round(kule_oran, 2),
            "motor_sagligi": round(motor_oran, 2),
            "veritabani": db_durum,
            "kuleler": kule_sonuclari,
            "motorlar": motor_sonuclari,
            "nihai_karar": final_durum,
            "nihai_mesaj": final_mesaj
        }
        with open(self.rapor_dosyasi, "w", encoding="utf-8") as f:
            json.dump(rapor, f, indent=4, ensure_ascii=False)
        print(f"\n  📄 Nihai Rapor Kaydedildi: {self.rapor_dosyasi.name}")

if __name__ == "__main__":
    dashboard = NirvanaStatusDashboard()
    dashboard.tam_tarama()
    input("\nKapatmak icin Enter'a basin...")
