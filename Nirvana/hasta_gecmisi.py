"""
Hasta Geçmişi ve İyileşme Takibi
"""
import os
import json
import glob

REPORT_DIR = os.path.expanduser("~/Desktop/Bio_Rezonans_Tarama_Raporlari")


class HastaGecmisi:
    def __init__(self):
        self.report_dir = REPORT_DIR
        os.makedirs(self.report_dir, exist_ok=True)

    def get_hasta_raporlari(self, hasta_adi: str):
        dosyalar = glob.glob(os.path.join(self.report_dir, "*.json"))
        hasta_raporlari = []
        for d in dosyalar:
            try:
                with open(d, 'r', encoding='utf-8') as f:
                    r = json.load(f)
                if r.get('hasta_adi', '').strip().lower() == hasta_adi.strip().lower():
                    hasta_raporlari.append({
                        'tarih': r.get('konsey_tarihi', r.get('tarih', ''))[:10],
                        'dosya_adi': os.path.basename(d),
                        'ozet': r.get('ozet', 'Özet yok'),
                        'seans_sirasi': r.get('seans_sirasi', '?'),
                    })
            except:
                continue
        hasta_raporlari.sort(key=lambda x: x['tarih'], reverse=True)
        return hasta_raporlari

    def analiz_et(self, hasta_adi: str):
        raporlar = self.get_hasta_raporlari(hasta_adi)
        if not raporlar:
            return {"status": "error", "mesaj": f"'{hasta_adi}' için kayıt yok."}

        toplam = len(raporlar)
        son = raporlar[0]
        ilk = raporlar[-1]

        if toplam > 1:
            trend = f"İlk kayıt ({ilk['tarih']}) ile son kayıt ({son['tarih']}) arasında toplam {toplam} seans. Düzenli takip önerilir."
        else:
            trend = "Tek seans kaydı var. İlerleme takibi için yeni seanslar planlanmalı."

        return {
            "status": "success",
            "hasta_adi": hasta_adi,
            "toplam_seans_sayisi": toplam,
            "son_seans_tarihi": son['tarih'],
            "son_seans_ozeti": son['ozet'],
            "iyilesme_trendi": trend,
            "gecmis_kayitlari": raporlar,
        }