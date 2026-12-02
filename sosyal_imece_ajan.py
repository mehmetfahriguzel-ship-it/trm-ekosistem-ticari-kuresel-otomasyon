import json
import logging
from dataclasses import dataclass
from typing import Dict, List

# Log Yapılandırması
logging.basicConfig(level=logging.INFO, format="%(asctime)s - [%(levelname)s] - %(message)s")

@dataclass
class İlFinansalVeri:
    il_adi: str
    yoksulluk_enflasyon_hissedilen: float  # O ayki il bazlı hissedilen yoksulluk sınırı (TL)
    esnaf_aylik_vergi_payi: float          # (12 aylık vergi / 12) (TL)

class SosyalImeceHalkAjani:
    def __init__(self):
        self.ajans_adi = "Sosyal İmece Halk Bütünleşme Ajanı"
    
    def formul_hesapla_ve_sadelestir(
        self, 
        veri: İlFinansalVeri, 
        kategori: str,  # 'engelli', 'calisan', 'esnaf'
        mevcut_gelir: float = 0.0
    ) -> Dict:
        """
        Sosyal İmece Adalet Formülü:
        - Engelli: İl Hissedilen Yoksulluk Rakamı
        - Çalışan: İl Hissedilen Yoksulluk Rakamı - Mevcut Gelir
        - Esnaf: (İl Hissedilen Yoksulluk Rakamı - Esnaf Aylık Vergi Payı)
        """
        destek_miktari = 0.0
        
        if kategori == "engelli":
            destek_miktari = veri.yoksulluk_enflasyon_hissedilen
            sade_anlatim = (
                f"Siz değerli engelli vatandaşımız; {veri.il_adi} ilimizdeki bu ayki "
                f"yoksulluk ve enflasyon yükünü tamamen sıfırlamak adına hesabınıza tam "
                f"net {destek_miktari:,.2f} TL Sosyal İmece desteği tanımlanmıştır."
            )
        elif kategori == "calisan":
            fark = veri.yoksulluk_enflasyon_hissedilen - mevcut_gelir
            destek_miktari = max(0.0, fark)
            sade_anlatim = (
                f"Çalışan kardeşimiz; {veri.il_adi} ilimizdeki bu ayki adil yaşam "
                f"sınırına ulaşmanız için mevcut gelirinize ek olarak {destek_miktari:,.2f} TL "
                f"Sosyal İmece katkısı verilecektir."
            )
        elif kategori == "esnaf":
            fark = veri.yoksulluk_enflasyon_hissedilen - veri.esnaf_aylik_vergi_payi
            destek_miktari = max(0.0, fark)
            sade_anlatim = (
                f"Üreten esnafımız; 12 aylık vergi yükünüzün bu aya düşen payı "
                f"({veri.esnaf_aylik_vergi_payi:,.2f} TL) düşüldükten sonra, {veri.il_adi} ilimizin "
                f"yaşam dengesini sağlamak için {destek_miktari:,.2f} TL imece desteği alacaksınız."
            )
        else:
            raise ValueError("Geçersiz kategori!")

        return {
            "il": veri.il_adi,
            "kategori": kategori,
            "hesaplanan_destek": destek_miktari,
            "halk_dili_mesaj": sade_anlatim
        }

    def halk_geri_bildirim_analizi(self, yorumlar: List[str]) -> Dict:
        """
        Sosyal medyadan ve panellerden gelen yorumları otonom analiz eder.
        """
        istatistik = {"olumlu": 0, "soru_kafa_karisikligi": 0, "direnc_engelleme": 0}
        cozum_onerileri = []

        for yorum in yorumlar:
            metin = yorum.lower()
            if any(k in metin for k in ["teşekkür", "harika", "allah razı olsun", "destekliyorum"]):
                istatistik["olumlu"] += 1
            elif any(k in metin for k in ["nasıl", "hesaplama", "anlamadım", "ne zaman"]):
                istatistik["soru_kafa_karisikligi"] += 1
            elif any(k in metin for k in ["imkansız", "yalan", "engel", "olmaz"]):
                istatistik["direnc_engelleme"] += 1

        # Otonom Çözüm Üretimi
        if istatistik["soru_kafa_karisikligi"] > 0:
            cozum_onerileri.append(
                "Esnaf ve çalışan hesaplama mantığını gösteren 30 saniyelik basitleştirilmiş bir animasyon görseli hazırlanmalı."
            )
        if istatistik["direnc_engelleme"] > 0:
            cozum_onerileri.append(
                "İl bazlı vergi ve enflasyon şeffaflık tablosu canlı web sitesinde yayınlanarak spekülasyonlar engellenmeli."
            )

        return {
            "toplam_yorum": len(yorumlar),
            "istatistik": istatistik,
            "basari_orani_yuzde": round((istatistik["olumlu"] / max(1, len(yorumlar))) * 100, 2),
            "otonom_cozum_onerileri": cozum_onerileri
        }

# --- CANLI DEMO TESTİ ---
if __name__ == "__main__":
    ajan = SosyalImeceHalkAjani()
    
    # Örnek İl Verisi (Aydın)
    aydin_veri = İlFinansalVeri(
        il_adi="Aydın",
        yoksulluk_enflasyon_hissedilen=38500.0,
        esnaf_aylik_vergi_payi=4200.0
    )
    
    # 1. Esnaf İçin Anlatım Testi
    sonuc = ajan.formul_hesapla_ve_sadelestir(aydin_veri, kategori="esnaf")
    print("\n📢 [HALK DİLİ MESAJI]:")
    print(sonuc["halk_dili_mesaj"])
    
    # 2. Sosyal Medya Yorum İstatistiği Testi
    ornek_yorumlar = [
        "Allah razı olsun çok adil bir sistem olmuş.",
        "Vergi düşümü nasıl hesaplanıyor ben tam anlamadım?",
        "Bu sistemi hayata geçirtmezler imkansız bu.",
        "Aydın esnafı olarak sonuna kadar arkasındayız."
    ]
    
    analiz = ajan.halk_geri_bildirim_analizi(ornek_yorumlar)
    print("\n📊 [GERİ BİLDİRİM VE ANALİZ RAPORU]:")
    print(json.dumps(analiz, ensure_ascii=False, indent=2))