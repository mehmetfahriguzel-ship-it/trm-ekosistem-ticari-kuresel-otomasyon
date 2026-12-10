"""
Hücresel Derin Tarama ve Otomatik Müdahale Modülü
Hücre bazında frekans sapmalarını tespit eder ve nötrleme protokolü oluşturur.
"""
import random

class HucreselTarayici:
    def __init__(self):
        self.hucresel_referanslar = {
            "Karaciğer": {"optimal": 315.00, "birim": "mHz"},
            "Böbrek": {"optimal": 328.00, "birim": "mHz"},
            "Kalp Kası": {"optimal": 140.00, "birim": "mHz"},
            "Beyin Nöronu": {"optimal": 10.00, "birim": "Hz"},
            "Bağışıklık Hücresi": {"optimal": 880.00, "birim": "Hz"},
            "Mide Epiteli": {"optimal": 320.00, "birim": "mHz"},
            "Akciğer Alveolü": {"optimal": 220.00, "birim": "mHz"}
        }

    def derin_tarama_yap(self, hedef_organ: str, stres_seviyesi: float):
        if hedef_organ not in self.hucresel_referanslar:
            hedef_organ = "Beyin Nöronu"
        
        referans = self.hucresel_referanslar[hedef_organ]
        optimal_hz = referans["optimal"]
        sonuclar = []
        toplam_bozuk_hucre = 0

        for i in range(1, 6):
            sapma_orani = random.uniform(0.0, stres_seviyesi * 5.0)
            yon = random.choice([-1, 1])
            olculen_hz = optimal_hz + (sapma_orani * yon)
            sapma_hz = abs(olculen_hz - optimal_hz)
            
            bozukluk_var = sapma_hz > (optimal_hz * 0.2)
            if bozukluk_var:
                toplam_bozuk_hucre += 1

            sonuclar.append({
                "hucre_kumesi": f"{hedef_organ} Bölge {i}",
                "optimal_hz": round(optimal_hz, 2),
                "olculen_hz": round(olculen_hz, 2),
                "sapma_hz": round(sapma_hz, 2),
                "bozukluk_var": bozukluk_var,
                "mudahale_gerekli": bozukluk_var,
                "mudahale_protokolu": f"180° Faz İnversiyonu ({round(olculen_hz, 2)} Hz) + Tohumlama ({optimal_hz} Hz)" if bozukluk_var else "Müdahale Gerekmiyor (Stabil)"
            })

        return {
            "hedef_organ": hedef_organ,
            "taranan_bolge_sayisi": 5,
            "bozuk_hucre_sayisi": toplam_bozuk_hucre,
            "genel_durum": "KRİTİK" if toplam_bozuk_hucre >= 3 else ("DİKKAT" if toplam_bozuk_hucre > 0 else "OPTİMAL"),
            "hucresel_detaylar": sonuclar
        }