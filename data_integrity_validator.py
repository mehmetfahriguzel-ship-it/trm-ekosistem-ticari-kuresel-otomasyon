# -*- coding: utf-8 -*-
# TRM DATA INTEGRITY VALIDATOR v1.0 - Veri Butunlugu Dogrulayici
# Gorev: Veritabani ve JSON dosyalarinin butunlugunu kontrol eder, veri kaybini onler.

import os, sys, json, hashlib, sqlite3
from datetime import datetime
from pathlib import Path

class DataIntegrityValidator:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.db_path = self.base_dir / "sosyal_imece.db"
        self.json_dosyalari = [
            "odeme_ledger.json",
            "hesap_isinma_log.json",
            "nirvana_guvenlik_log.json",
            "bloklanan_ipler.json",
            "kurtarma_log.json",
            "dosya_hashlari.json"
        ]
        self.validator_log = self.base_dir / "validator_log.json"
        
        print("=" * 70)
        print("  🔍 TRM DATA INTEGRITY VALIDATOR v1.0 BASLATILDI")
        print("=" * 70)

    def veritabani_butunluk_kontrol(self):
        """SQLite veritabaninin butunlugunu kontrol eder."""
        print("\n[1] VERITABANI BUTUNLUK KONTROLU:")
        
        if not self.db_path.exists():
            print("  ⚠️ Veritabani dosyasi bulunamadi!")
            return False
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # PRAGMA integrity_check
            cursor.execute("PRAGMA integrity_check")
            sonuc = cursor.fetchone()[0]
            
            if sonuc == "ok":
                print("  ✅ Veritabani butunlugu saglam (PRAGMA integrity_check: OK)")
            else:
                print(f"  🚨 Veritabani bozuk! Sonuc: {sonuc}")
                self._log_yaz("veritabani", "BOZUK", sonuc)
                conn.close()
                return False
            
            # Tablo sayisi kontrolu
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tablolar = [row[0] for row in cursor.fetchall()]
            print(f"  ✅ Tablo sayisi: {len(tablolar)} ({', '.join(tablolar)})")
            
            # Veri tutarliligi kontrolu: odemeler.katilimci_id -> katilimcilar.id
            if "odemeler" in tablolar and "katilimcilar" in tablolar:
                cursor.execute("""
                    SELECT COUNT(*) FROM odemeler 
                    WHERE katilimci_id NOT IN (SELECT id FROM katilimcilar)
                """)
                yetim_kayit = cursor.fetchone()[0]
                
                if yetim_kayit == 0:
                    print("  ✅ Veri tutarliligi saglam (Yetim kayit yok)")
                else:
                    print(f"  🚨 {yetim_kayit} adet yetim kayit tespit edildi!")
                    self._log_yaz("veritabani", "YETIM_KAYIT", f"{yetim_kayit} adet")
            
            # Toplam kayit sayisi
            for tablo in tablolar:
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {tablo}")
                    sayi = cursor.fetchone()[0]
                    print(f"  ✅ {tablo}: {sayi} kayit")
                except:
                    pass
            
            conn.close()
            return True
            
        except Exception as e:
            print(f"  🚨 Veritabani kontrolu hatasi: {e}")
            self._log_yaz("veritabani", "HATA", str(e))
            return False

    def json_hash_kontrol(self):
        """JSON dosyalarinin hash'lerini kontrol eder."""
        print("\n[2] JSON DOSYA BUTUNLUK KONTROLU:")
        
        hash_dosyasi = self.base_dir / "dosya_hashlari.json"
        if not hash_dosyasi.exists():
            print("  ℹ️ Hash kaydi bulunamadi, JSON kontrolu atlandi.")
            return True
        
        with open(hash_dosyasi, "r", encoding="utf-8") as f:
            kayitli_hashlar = json.load(f)
        
        bozuk_dosyalar = []
        for dosya_adi, veri in kayitli_hashlar.items():
            if not dosya_adi.endswith(".json"):
                continue
            
            dosya_yolu = self.base_dir / dosya_adi
            if not dosya_yolu.exists():
                print(f"  ⚠️ DOSYA EKSİK: {dosya_adi}")
                bozuk_dosyalar.append(dosya_adi)
                continue
            
            # JSON dosyasini oku ve hash hesapla
            try:
                with open(dosya_yolu, "r", encoding="utf-8") as f:
                    icerik = f.read()
                
                # JSON formati kontrolu
                json.loads(icerik)
                
                # Hash kontrolu
                hasher = hashlib.sha256()
                hasher.update(icerik.encode("utf-8"))
                mevcut_hash = hasher.hexdigest()
                
                if mevcut_hash == veri["hash"]:
                    print(f"  ✅ {dosya_adi}: Saglam")
                else:
                    print(f"  🚨 {dosya_adi}: DEGISTIRILMIS! (Hash uyumsuz)")
                    bozuk_dosyalar.append(dosya_adi)
                    self._log_yaz("json", "DEGISTIRILMIS", dosya_adi)
                    
            except json.JSONDecodeError:
                print(f"  🚨 {dosya_adi}: BOZUK JSON FORMATI!")
                bozuk_dosyalar.append(dosya_adi)
                self._log_yaz("json", "BOZUK_FORMAT", dosya_adi)
            except Exception as e:
                print(f"  🚨 {dosya_adi}: HATA - {e}")
                bozuk_dosyalar.append(dosya_adi)
        
        if not bozuk_dosyalar:
            print("  ✅ Tum JSON dosyalari saglam.")
        else:
            print(f"\n  🚨 {len(bozuk_dosyalar)} JSON dosyasinda sorun tespit edildi!")
        
        return len(bozuk_dosyalar) == 0

    def veri_tutarlilik_kontrol(self):
        """Veri tutarliligini kontrol eder."""
        print("\n[3] VERI TUTARLILIK KONTROLU:")
        
        if not self.db_path.exists():
            print("  ⚠️ Veritabani bulunamadi.")
            return False
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Katilimci sayisi
            cursor.execute("SELECT COUNT(*) FROM katilimcilar")
            katilimci_sayisi = cursor.fetchone()[0]
            print(f"  ✅ Toplam katilimci: {katilimci_sayisi}")
            
            # Odeme sayisi
            cursor.execute("SELECT COUNT(*) FROM odemeler")
            odeme_sayisi = cursor.fetchone()[0]
            print(f"  ✅ Toplam odeme: {odeme_sayisi}")
            
            # Toplam odeme tutari
            cursor.execute("SELECT SUM(katilimci_payi) FROM odemeler")
            toplam_odeme = cursor.fetchone()[0] or 0
            print(f"  ✅ Toplam odeme tutari: {toplam_odeme:,.2f} TL")
            
            # Aylık odeme kontrolu (son ay)
            cursor.execute("""
                SELECT strftime('%Y-%m', odeme_tarihi) as ay, COUNT(*) as sayi, SUM(katilimci_payi) as toplam
                FROM odemeler
                GROUP BY ay
                ORDER BY ay DESC
                LIMIT 3
            """)
            print("\n  📊 Son 3 ay odeme ozeti:")
            for row in cursor.fetchall():
                print(f"    - {row[0]}: {row[1]} odeme, {row[2]:,.2f} TL")
            
            conn.close()
            return True
            
        except Exception as e:
            print(f"  🚨 Veri tutarlilik kontrolu hatasi: {e}")
            return False

    def _log_yaz(self, modul, durum, detay):
        """Validator loguna kaydet."""
        log = []
        if self.validator_log.exists():
            with open(self.validator_log, "r", encoding="utf-8") as f:
                log = json.load(f)
        
        log.append({
            "tarih": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "modul": modul,
            "durum": durum,
            "detay": detay
        })
        
        with open(self.validator_log, "w", encoding="utf-8") as f:
            json.dump(log, f, indent=4, ensure_ascii=False)

    def tam_rapor(self):
        """Tam butunluk raporu."""
        print("\n" + "=" * 70)
        print("  📊 DATA INTEGRITY VALIDATOR RAPORU")
        print("=" * 70)
        
        db_saglam = self.veritabani_butunluk_kontrol()
        json_saglam = self.json_hash_kontrol()
        veri_saglam = self.veri_tutarlilik_kontrol()
        
        print("\n" + "=" * 70)
        if db_saglam and json_saglam and veri_saglam:
            print("  ✅ TÜM VERİLER SAĞLAM! Sistem guvenli.")
        else:
            print("  🚨 BAZI VERİLERDE SORUN TESPİT EDİLDİ! Detaylar icin log dosyasini kontrol edin.")
        print("=" * 70)

if __name__ == "__main__":
    validator = DataIntegrityValidator()
    validator.tam_rapor()
    input("\nKapatmak icin Enter'a basin...")
