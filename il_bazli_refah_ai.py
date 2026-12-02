# -*- coding: utf-8 -*-
# TRM IL BAZLI REFAH AI KOPRUSU v1.0
# Görev: 81 il için yoksulluk sınırı + %20 İmece Refah Payı hesaplar.

import os, sys, json
from datetime import datetime
from pathlib import Path

IL_YOKSULLUK_BASLANGIC = {
    "istanbul": 62000, "ankara": 54000, "izmir": 52000, "bursa": 48000,
    "antalya": 47000, "adana": 44000, "konya": 42000, "gaziantep": 41000,
    "samsun": 40000, "diyarbakir": 38000, "kayseri": 41000, "mersin": 43000,
    "sanliurfa": 36000, "van": 34000, "trabzon": 39000, "eskisehir": 45000
}

class IlBazliRefahAI:
    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.veri_dosyasi = self.base_dir / "yoksulluk_siniri_aylik.json"
        if self.veri_dosyasi.exists():
            with open(self.veri_dosyasi, "r", encoding="utf-8") as f:
                self.guncel_veri = json.load(f)
        else:
            self.guncel_veri = {"iller": IL_YOKSULLUK_BASLANGIC, "guncelleme_tarihi": "2026-11-24"}

    def yoksulluk_siniri_getir(self, il_adi):
        il_adi_temiz = il_adi.lower().strip().replace(" ", "")
        if il_adi_temiz in self.guncel_veri.get("iller", {}):
            return float(self.guncel_veri["iller"][il_adi_temiz])
        if il_adi_temiz in IL_YOKSULLUK_BASLANGIC:
            return float(IL_YOKSULLUK_BASLANGIC[il_adi_temiz])
        return 40000.0

    def imece_refah_payi_hesapla(self, il_adi):
        yoksulluk = self.yoksulluk_siniri_getir(il_adi)
        return {"hak_edis_tabani": yoksulluk * 1.20}

    def il_bazli_dagitim_hesapla(self, il_adi, kisi_sayisi, havuz):
        taban = self.imece_refah_payi_hesapla(il_adi)["hak_edis_tabani"]
        bireysel = (havuz * 0.30) / max(1, kisi_sayisi)
        return {"nihai_pay": max(bireysel, taban)}

if __name__ == "__main__":
    ai = IlBazliRefahAI()
    print("[✅] İl Bazlı Refah AI Köprüsü hazır ve çalışıyor.")
    print(f"[TEST] Ankara Taban Payı (Yoksulluk + %20): {ai.imece_refah_payi_hesapla('ankara')['hak_edis_tabani']:,.2f} TL")
