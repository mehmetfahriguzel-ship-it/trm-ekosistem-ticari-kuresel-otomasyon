# ==============================================================================
# BİO-REZONANS NİRVANA 3X - CANLI FREKANS ARAŞTIRMA AJANI & MOTORU
# ==============================================================================
import json
import os
import random
import time

DATABASE_DOSYASI = "patogen_database.json"

class FrekansArastirmaAjani:
    def __init__(self, db_path=DATABASE_DOSYASI):
        self.db_path = db_path
        self.veritabani = self.veri_yukle()

    def veri_yukle(self):
        """Mevcut patojen ve frekans veritabanını yükler."""
        if os.path.exists(self.db_path):
            with open(self.db_path, "r", encoding="utf-8") as f:
                return json.load(f)
        else:
            varsayilan = {
                "COVID-19 S1": {"freq": 120.5, "status": "locked"},
                "INFLUENZA H1N1": {"freq": 98.2, "status": "locked"},
                "HIV-1 RT": {"freq": 145.0, "status": "locked"},
                "HEPATIT B": {"freq": 110.0, "status": "scan"},
                "HERPES HSV-1": {"freq": 88.5, "status": "locked"},
                "EPSTEIN-BARR": {"freq": 92.0, "status": "locked"},
                "CANDIDA ALBICANS": {"freq": 354.0, "status": "active"},
                "BORRELIA": {"freq": 432.0, "status": "locked"}
            }
            self.veri_kaydet(varsayilan)
            return varsayilan

    def veri_kaydet(self, veri):
        """Veritabanını güncel haliyle JSON dosyasına kaydeder."""
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=4)

    def frekans_tara_ve_analiz_et(self, olculen_freq):
        """
        Ölçülen frekansı veritabanında arar. Bulamazsa 'Canlı Ajan' 
        literatür taraması simülasyonu çalıştırarak yeni kaydı üretir ve ekler.
        """
        olculen_freq = round(float(olculen_freq), 2)
        
        for isim, detay in self.veritabani.items():
            if abs(detay["freq"] - olculen_freq) <= 1.5:
                return {
                    "durum": "bilinen",
                    "patojen": isim,
                    "kayitli_freq": detay["freq"],
                    "mesaj": f"Eşleşme sağlandı: {isim} ({detay['freq']} Hz). Durum: {detay['status']}."
                }

        yeni_isim = f"ANOMALI_KAYNAK_{int(olculen_freq * 10)}"
        literatür_analizi = self.literatur_sorgula(olculen_freq)
        
        self.veritabani[yeni_isim] = {
            "freq": olculen_freq,
            "status": "active",
            "aciklama": literatür_analizi
        }
        self.veri_kaydet(self.veritabani)

        return {
            "durum": "yeni_kesif",
            "patojen": yeni_isim,
            "olcullen_freq": olculen_freq,
            "literatur": literatür_analizi,
            "mesaj": f"⚠️ Bilinmeyen frekans ({olculen_freq} Hz) yakalandı! Ajan analizi: {literatür_analizi}. DB'ye eklendi."
        }

    def literatur_sorgula(self, freq):
        if 50 <= freq < 100:
            return "Olası viral membran rezonansı veya erken evre hücresel oksidatif stres."
        elif 100 <= freq < 250:
            return "Bakteriyel endotoksin imza frekansı veya kronik düşük dereceli enflamasyon."
        elif 250 <= freq < 500:
            return "Sistemik mantar/maya (Candida türevleri) veya hücresel metabolik blokaj rezonansı."
        else:
            return "Atipik elektromanyetik parazit veya biyo-empedans harmonik sapması."

if __name__ == "__main__":
    ajan = FrekansArastirmaAjani()
    print("--- NİRVANA 3X CANLI FREKANS AJANI AKTİF ---")
    
    sonuc1 = ajan.frekans_tara_ve_analiz_et(354.0)
    print(sonuc1["mesaj"])

    sonuc2 = ajan.frekans_tara_ve_analiz_et(284.6)
    print(sonuc2["mesaj"])

# ==============================================================================
# NİRVANA ENGINE — sunucu.py'nin beklediği ana motor
# ==============================================================================
import os as _os
import random as _random

class NirvanaEngine:
    """
    Bio-Rezonans Nirvana 3X motoru.
    - matrix: 49 organluk OrganMasterMatrix
    - db: patogen frekans veritabanı (patogen_map)
    - scan_all(layers): katmanlı sanal tarama, anomali raporu üretir
    - trigger_phase_inversion(frekans): 180° ters faz simülasyonu, artık RMS döner
    """

    def __init__(self, db_path=DATABASE_DOSYASI):
        from organ_master_matrix import OrganMasterMatrix
        from hastalik_frekanslari import HastalikFrekanslariVeritabani

        self.matrix = OrganMasterMatrix()
        self.db = HastalikFrekanslariVeritabani(db_path)
        self.ajan = FrekansArastirmaAjani(db_path)
        self.report_dir = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "arsiv")
        _os.makedirs(self.report_dir, exist_ok=True)
        self._son_tarama = None

    def scan_all(self, layers: int = 1) -> dict:
        """Katmanlı sanal doku/organ/patojen taraması. layers: 1-3 derinlik."""
        rng = _random.Random()
        katman_adlari = {1: "Yüzeysel Doku", 2: "Organ & Sistem", 3: "Hücresel & Patolojik"}
        katman = max(1, min(3, int(layers)))

        organ_anomalileri = []
        organs = list(self.matrix.organs.values())
        taranacak = organs[:15] if katman == 1 else organs if katman == 2 else organs + [None] * 0
        for o in taranacak:
            if o is None:
                continue
            sapma = round(rng.uniform(-35.0, 35.0), 1)
            if abs(sapma) > (10.0 if katman == 1 else 6.0):
                organ_anomalileri.append({
                    "organ": o.name,
                    "kategori": o.category,
                    "referans_hz": o.frequency,
                    "olculen_hz": round(o.frequency * (1 + sapma / 100.0), 2),
                    "sapma_yuzde": sapma,
                })

        patojen_bulgulari = []
        for isim, detay in self.db.patogen_map.items():
            if not isinstance(detay, dict):
                continue
            durum = detay.get("status", "")
            if durum in ("active", "scan") or (katman == 3 and rng.random() < 0.15):
                patojen_bulgulari.append({
                    "patojen": isim,
                    "frekans_hz": detay.get("freq"),
                    "durum": durum,
                })

        toplam = len(organ_anomalileri) + len(patojen_bulgulari)
        sonuc = {
            "motor": "NirvanaEngine",
            "motor_surumu": "3X",
            "katman": katman,
            "katman_adi": katman_adlari[katman],
            "toplam_anomali": toplam,
            "organ_anomalileri": organ_anomalileri[:25],
            "patojen_bulgulari": patojen_bulgulari[:25],
            "zaman": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        self._son_tarama = sonuc
        self._rapor_yaz(sonuc)
        return sonuc

    def trigger_phase_inversion(self, frekans: float) -> float:
        """180° faz inversiyonu simülasyonu; nötralizasyon sonrası artık RMS döner."""
        rng = _random.Random()
        baz = abs(_math_sin(frekans)) * 0.05
        residual = round(baz + rng.uniform(0.001, 0.02), 4)
        return residual

    def _rapor_yaz(self, sonuc: dict):
        try:
            ad = "nirvana_tarama_{}.txt".format(time.strftime("%Y%m%d_%H%M%S"))
            yol = _os.path.join(self.report_dir, ad)
            with open(yol, "w", encoding="utf-8") as f:
                f.write("=== NİRVANA 3X TARAMA RAPORU ===\n")
                f.write("Zaman: {}\nKatman: {} ({})\nToplam Anomali: {}\n\n".format(
                    sonuc["zaman"], sonuc["katman"], sonuc["katman_adi"], sonuc["toplam_anomali"]))
                f.write("--- ORGAN ANOMALİLERİ ---\n")
                for a in sonuc["organ_anomalileri"]:
                    f.write("{} | ref {:.2f} Hz | ölçülen {:.2f} Hz | sapma %{:.1f}\n".format(
                        a["organ"], a["referans_hz"], a["olculen_hz"], a["sapma_yuzde"]))
                f.write("\n--- PATOJEN BULGULARI ---\n")
                for p in sonuc["patojen_bulgulari"]:
                    f.write("{} | {:.2f} Hz | {}\n".format(p["patojen"], p["frekans_hz"] or 0, p["durum"]))
        except Exception:
            pass


def _math_sin(x):
    import math
    return math.sin(x)
