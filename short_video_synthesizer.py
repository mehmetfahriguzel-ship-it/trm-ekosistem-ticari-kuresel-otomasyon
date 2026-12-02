# short_video_synthesizer.py - Agent-303: Otonom Dikey Video Üreticisi
import random

class ShortVideoSynthesizer:
    def __init__(self):
        self.supported_formats = ["TikTok", "Shorts", "Reels"]

    def generate_short_creative(self, product_name, affiliate_link, plan=None):
        print(f"[Agent-303] '{product_name}' için dikey video senaryosu ve görsel varlıklar derleniyor...")
        
        if plan and isinstance(plan, dict) and plan.get("metin"):
            # referans_video_analiz_motoru.py planı: özgün, sahne bazlı metin
            selected_format = plan.get("format") if plan.get("format") in self.supported_formats else random.choice(self.supported_formats)
            script = plan["metin"]
            print(f"[Agent-303] Plan modunda üretildi ({len(plan.get('sahneler', []))} sahne).")
        else:
            selected_format = random.choice(self.supported_formats)
            script = f"🔥 {product_name}! Sadece şimdi bu fırsatı yakala. Detaylar profildeki linkte: {affiliate_link}"
        
        print(f"[Agent-303] Format: {selected_format} | Üretilen Senaryo: {script[:120]}...")
        return {
            "format": selected_format,
            "script": script,
            "status": "ready_for_render"
        }
if __name__ == "__main__":
    synth = ShortVideoSynthesizer()
    synth.generate_short_creative("Akıllı Dikey Süpürge", "https://trendurunlermarket.com/ref/test")
