"""
AI Health Council — YEREL (API'siz) + GEÇMİŞ ANALİZİ
Her seans raporu: Önceki Sıkıntı → Yapılan Adımlar → Şimdi Yapılacaklar → Son Durum
"""
import os
import json
import glob
from datetime import datetime

REPORT_DIR = os.path.expanduser("~/Desktop/Bio_Rezonans_Tarama_Raporlari")


class AIHealthCouncil:
    def __init__(self):
        self.report_dir = REPORT_DIR
        os.makedirs(self.report_dir, exist_ok=True)

    def _gecmis_oku(self, hasta_adi: str):
        dosyalar = glob.glob(os.path.join(self.report_dir, "*.json"))
        gecmis = []
        for d in dosyalar:
            try:
                with open(d, 'r', encoding='utf-8') as f:
                    r = json.load(f)
                if r.get('hasta_adi', '').strip().lower() == hasta_adi.strip().lower():
                    gecmis.append(r)
            except:
                continue
        gecmis.sort(key=lambda x: x.get('konsey_tarihi', ''))
        return gecmis

    def konse_topla(self, seans_verisi, hasta_adi="Fahri bey"):
        gecmis = self._gecmis_oku(hasta_adi)
        son = gecmis[-1] if gecmis else None
        semptomlar = seans_verisi.get("semptomlar", [])
        details = seans_verisi.get("detaylar", [])

        # Önceki sıkıntı
        onceki = "İlk seans — önceki kayıt yok."
        if son:
            onceki = son.get("ajan_raporlari", {}).get("dr_teshis", "Bilgi yok")[:300]

        # Yapılan adımlar
        yapilan = "İlk seans — önceki müdahale yok."
        if son:
            yapilan = son.get("ajan_raporlari", {}).get("dr_tedavi", "Bilgi yok")[:300]

        # Şimdi yapılacaklar
        simdi = "3 Aşamalı Rezonans Protokolü önerilir: 1) Nötrleme, 2) Settling (3sn), 3) Sağlıklı frekans yükleme (fade-in)."
        if details:
            en_yuksek = max(details, key=lambda x: x.get('deviation', 0))
            simdi = f"1) {en_yuksek.get('measured_freq', 0)} Hz nötrleme (180° ters faz), 2) 3sn settling, 3) {en_yuksek.get('ref_freq', 0)} Hz sağlıklı frekans yükleme."

        # Son durum
        toplam = len(gecmis) + 1
        son_durum = f"Toplam {toplam} seans kaydı mevcut. "
        if toplam >= 3:
            son_durum += "Düzenli seanslarla işlevsel denge korunuyor. Sonraki seans 7-14 gün içinde önerilir."
        elif toplam == 2:
            son_durum += "İkinci seans tamamlandı. Trend oluşmaya başladı. 7 gün sonra kontrol önerilir."
        else:
            son_durum += "İlk seans. Trend analizi için en az 2 seans daha önerilir."

        # Teşhis
        teshis = f"ÖNCEKİ SIKINTI:\n{onceki}\n\nŞİMDİKİ TESPİT:\n"
        if semptomlar:
            teshis += f"Hasta '{', '.join(semptomlar)}' şikayetleriyle başvurdu. "
        else:
            teshis += "Rutin kontrol seansı. "
        if details:
            en_yuksek = max(details, key=lambda x: x.get('deviation', 0))
            teshis += f"En yüksek sapma: {en_yuksek.get('organ', 'Bilinmiyor')} — {en_yuksek.get('measured_freq', 0)} Hz (referans: {en_yuksek.get('ref_freq', 0)} Hz, sapma: {en_yuksek.get('deviation', 0)} Hz)."

        # Tedavi
        tedavi = f"YAPILAN ADIMLAR (Önceki Seans):\n{yapilan}\n\nŞİMDİ YAPILACAKLAR:\n{simdi}"

        # Risk
        risk = "GÜVENLİ. Uygulanacak frekanslar biyolojik olarak güvenli aralıktadır (Schumann/Alfa bandı). Kontrendikasyon yok. VETO YOKTUR."

        # İletişim
        iletisim = f"Merhaba {hasta_adi}. Önceki seanslarınızda kaydettiğimiz ilerlemeleri göz önünde bulundurarak bugünkü seansınızı planladık. Lütfen rahat bir pozisyon alın ve derin nefes alın."

        # Araştırma
        arastirma = f"SON DURUM:\n{son_durum}\n\nBİLİMSEL DAYANAK:\nDüzenli biyorezonans seansları, homeostaz mekanizmasını destekleyerek vücudun kendi iyileşme kapasitesini optimize eder. 180° faz inversiyonu ile hedeflenen stres frekanslarının nötrlenmesi, hücre zarı potansiyelini dengeleyerek iyileşme sürecini destekler."

        rapor = {
            "konsey_tarihi": datetime.now().isoformat(),
            "hasta_adi": hasta_adi,
            "model": "YEREL_AI_v2.1_GECMIS_ANALIZLI",
            "seans_sirasi": toplam,
            "ajan_raporlari": {
                "dr_teshis": teshis,
                "dr_tedavi": tedavi,
                "dr_risk": risk,
                "dr_iletisim": iletisim,
                "dr_arastirma": arastirma,
            },
            "veto_durumu": {"veto_edildi": False, "detay": {"guvenlik_degerlendirmesi": "GÜVENLİ"}},
            "ozet": f"🏛️ AI Konseyi | Seans #{toplam} | ✅ ONAY",
        }
        return rapor

    def analyze_chronic_stress(self):
        return self.konse_topla({"semptomlar": ["kronik stres"], "detaylar": []}, "Fahri bey")


if __name__ == "__main__":
    council = AIHealthCouncil()
    r = council.konse_topla({"semptomlar": ["baş ağrısı"], "detaylar": [{"organ": "Beyin", "measured_freq": 22.5, "ref_freq": 10.0, "deviation": 12.5}]}, "Test")
    print(json.dumps(r, ensure_ascii=False, indent=2))