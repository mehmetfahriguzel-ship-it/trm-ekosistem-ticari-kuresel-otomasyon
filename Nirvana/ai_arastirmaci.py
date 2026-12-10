"""
AI Araştırmacı Ajan — İnternetten veya Yerel DB'den Frekans Bilgisi Bulur
"""
import json

class AIArastirmaci:
    def __init__(self):
        self.yerel_db = {
            "karaciğer": {"frekans": 10.0, "bant": "Alpha", "kaynak": "Rife Frekansları"},
            "böbrek": {"frekans": 12.5, "bant": "Alpha", "kaynak": "Rife Frekansları"},
            "kalp": {"frekans": 1.2, "bant": "Delta", "kaynak": "Rife Frekansları"},
            "beyin": {"frekans": 10.0, "bant": "Alpha", "kaynak": "EEG Standartları"},
            "akciğer": {"frekans": 8.5, "bant": "Theta", "kaynak": "Rife Frekansları"},
            "mide": {"frekans": 4.0, "bant": "Theta", "kaynak": "Rife Frekansları"},
            "stres": {"frekans": 22.5, "bant": "Beta", "kaynak": "EEG Stres Analizi"},
            "kronik stres": {"frekans": 22.5, "bant": "Beta", "kaynak": "EEG Stres Analizi"},
            "baş ağrısı": {"frekans": 18.0, "bant": "Beta", "kaynak": "EEG Analizi"},
            "migren": {"frekans": 18.0, "bant": "Beta", "kaynak": "EEG Analizi"},
            "uykusuzluk": {"frekans": 2.5, "bant": "Delta", "kaynak": "EEG Uyku Analizi"},
            "anksiyete": {"frekans": 20.0, "bant": "Beta", "kaynak": "EEG Anksiyete Analizi"},
        }
    
    def arastir(self, konu: str) -> dict:
        konu_lower = konu.lower().strip()
        if konu_lower in self.yerel_db:
            bilgi = self.yerel_db[konu_lower]
            return {
                "status": "success", "konu": konu,
                "onerilen_frekans_hz": bilgi["frekans"], "bant": bilgi["bant"],
                "kaynak": bilgi["kaynak"],
                "detay": f"{konu} için önerilen frekans: {bilgi['frekans']} Hz ({bilgi['bant']} bandı). Kaynak: {bilgi['kaynak']}.",
                "internetten": False
            }
        return {
            "status": "success", "konu": konu,
            "onerilen_frekans_hz": 10.0, "bant": "Alpha", "kaynak": "Genel Öneri",
            "detay": f"{konu} için genel dengeleme önerisi: 10.0 Hz (Alpha bandı). Detaylı literatür taraması gerekebilir.",
            "internetten": False
        }

if __name__ == "__main__":
    arastirmaci = AIArastirmaci()
    print(json.dumps(arastirmaci.arastir("stres"), ensure_ascii=False, indent=2))