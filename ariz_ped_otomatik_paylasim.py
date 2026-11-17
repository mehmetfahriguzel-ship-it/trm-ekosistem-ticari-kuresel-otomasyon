# -*- coding: utf-8 -*-
"""
Arız Ped Otomatik Paylaşım Sistemi (Güncellenmiş JSON Ayrıştırıcı)
Muhafız Ajan kontrolünden geçen içerikleri Metricool kuyruğuna veya manuel listeye aktarır.
"""
import json
import os
from datetime import datetime
import sys

# Proje kök dizinini path'e ekle (Muhafız Ajan'ı bulabilmesi için)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from trm_agents.sosyal_medya_muhafiz_ajan import SosyalMedyaMuhafizAjan
except ImportError:
    print("❌ HATA: SosyalMedyaMuhafizAjan bulunamadı. trm_agents klasöründe olduğundan emin olun.")
    sys.exit(1)

# Dosya yolları
ARIZ_PED_METINLER = "ariz_ped_icerik_arsivi/ariz_ped_reklam_metinleri.json"
ARIZ_PED_KAMPANYA = "data/sosyal_medya_icerik/ariz_ped_kampanya.json"
PAYLASIM_KUYRUGU = "data/social_queue.json"
ONAYLANAN_ICERIKLER = "data/onaylanan_ariz_ped_icerikleri.json"

def ariz_ped_iceriklerini_yukle():
    """Arız Ped içeriklerini iç içe geçmiş JSON yapısından düz bir listeye çıkarır."""
    icerikler = []
    
    if os.path.exists(ARIZ_PED_METINLER):
        with open(ARIZ_PED_METINLER, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
            # Beklenen yapı: data["hedef_kitleler"][kitle_adi]["varyasyonlar"]
            if isinstance(data, dict) and "hedef_kitleler" in data:
                for kitle_adi, kitle_verisi in data["hedef_kitleler"].items():
                    if "varyasyonlar" in kitle_verisi:
                        for varyasyon in kitle_verisi["varyasyonlar"]:
                            # Muhafız Ajan'ın anlayacağı düz yapıya dönüştür
                            metin = varyasyon.get("birincil_metin", "")
                            hashtags = " ".join(varyasyon.get("hashtags", []))
                            
                            icerik = {
                                "baslik": varyasyon.get("baslik", "Arız Ped Kampanyası"),
                                "metin": f"{metin}\n\n{hashtags}".strip(),
                                "aciklama": varyasyon.get("aciklama", ""),
                                "cta": varyasyon.get("cta", "Şimdi Keşfet"),
                                "hedef_kitle": kitle_verisi.get("etiket", kitle_adi),
                                "medya_yolu": "data/gorseller/ariz_ped_web/kampanya.jpg" # Varsayılan görsel yolu
                            }
                            icerikler.append(icerik)
            elif isinstance(data, list):
                # Yedek: Eğer dosya düz bir liste ise
                icerikler.extend(data)
            else:
                # Yedek: Tek bir sözlük ise
                icerikler.append(data)
                
    # İkinci bir kaynak dosyası varsa onu da ekle (varsa)
    if os.path.exists(ARIZ_PED_KAMPANYA):
        with open(ARIZ_PED_KAMPANYA, 'r', encoding='utf-8') as f:
            kampanya_data = json.load(f)
            if isinstance(kampanya_data, list):
                icerikler.extend(kampanya_data)
            elif isinstance(kampanya_data, dict) and "icerikler" in kampanya_data:
                icerikler.extend(kampanya_data["icerikler"])
                
    return icerikler

def kuyruga_ekle(icerik, platformlar=None):
    """Onaylanan içeriği paylaşım kuyruğuna ekler (hem liste hem sözlük formatı kabul eder)."""
    if platformlar is None:
        platformlar = ["instagram", "facebook"]
    
    yeni_gorev = {
        "id": int(datetime.now().timestamp()),
        "baslik": icerik.get('baslik', 'Arız Ped'),
        "metin": icerik.get('metin', ''),
        "hedef_kitle": icerik.get('hedef_kitle', 'Genel'),
        "medya_yolu": icerik.get('medya_yolu', ''),
        "platformlar": platformlar,
        "durum": "beklemede",
        "tarih": datetime.now().isoformat(),
        "muhafiz_onayi": True
    }
    
    # Varsayılan sözlük yapısı
    kuyruk = {"kuyruk": []}
    
    if os.path.exists(PAYLASIM_KUYRUGU):
        try:
            with open(PAYLASIM_KUYRUGU, 'r', encoding='utf-8') as f:
                kuyruk = json.load(f)
                # Eğer dosya liste formatındaysa, sözlük formatına çevir
                if isinstance(kuyruk, list):
                    kuyruk = {"kuyruk": kuyruk}
                # Eğer "kuyruk" anahtarı yoksa, ekle
                if "kuyruk" not in kuyruk:
                    kuyruk["kuyruk"] = []
        except (json.JSONDecodeError, Exception):
            kuyruk = {"kuyruk": []}
    
    kuyruk["kuyruk"].append(yeni_gorev)
    
    os.makedirs(os.path.dirname(PAYLASIM_KUYRUGU), exist_ok=True)
    with open(PAYLASIM_KUYRUGU, 'w', encoding='utf-8') as f:
        json.dump(kuyruk, f, indent=4, ensure_ascii=False)
    
    return True

def main():
    print("=" * 60)
    print("🛡️ ARIZ PED OTOMATİK PAYLAŞIM SİSTEMİ BAŞLATILIYOR")
    print("=" * 60)
    
    muhafiz = SosyalMedyaMuhafizAjan()
    icerikler = ariz_ped_iceriklerini_yukle()
    
    print(f"\n📦 Toplam {len(icerikler)} Arız Ped içerik varyasyonu bulundu ve düzleştirildi.")
    
    onaylanan = []
    reddedilen = []
    
    for i, icerik in enumerate(icerikler):
        print(f"\n[{i+1}/{len(icerikler)}] İşleniyor: '{icerik.get('baslik')}' ({icerik.get('hedef_kitle')})")
        
        # KUYRUK OLUŞTURMA MODU: Sadece spam kontrolü yap, hız sınırını atla
        metin = icerik.get('metin', '')
        tam_icerik = f"{icerik.get('baslik', '')}\n\n{metin}"
        
        # Doğrudan güvenlik taraması yap (hız sınırı olmadan)
        guvenli, tespitler = muhafiz.icerik_guvenlik_taramasi(tam_icerik, "instagram")
        
        if guvenli:
            print(f"   ✅ Muhafız onayladı (spam kontrolü geçti)")
            kuyruga_ekle(icerik, ["instagram", "facebook"])
            onaylanan.append(icerik)
        else:
            print(f"   ❌ Muhafız reddetti: {', '.join(tespitler)}")
            reddedilen.append({"icerik": icerik, "sebep": tespitler})
    
    # Rapor
    print("\n" + "=" * 60)
    print("📊 RAPOR")
    print("=" * 60)
    print(f"✅ Onaylanan: {len(onaylanan)}")
    print(f"❌ Reddedilen: {len(reddedilen)}")
    
    # Onaylananları kaydet
    os.makedirs(os.path.dirname(ONAYLANAN_ICERIKLER), exist_ok=True)
    with open(ONAYLANAN_ICERIKLER, 'w', encoding='utf-8') as f:
        json.dump({
            "tarih": datetime.now().isoformat(),
            "onaylanan_sayisi": len(onaylanan),
            "reddedilen_sayisi": len(reddedilen),
            "onaylanan_icerikler": onaylanan,
            "reddedilen_sebepler": [{"baslik": r["icerik"].get("baslik"), "sebep": r["sebep"]} for r in reddedilen]
        }, f, indent=4, ensure_ascii=False)
    
    print(f"\n📂 Onaylanan içerikler: {ONAYLANAN_ICERIKLER}")
    print(f"📂 Paylaşım kuyruğu: {PAYLASIM_KUYRUGU}")
    print("\n💡 Sonraki adım: Metricool'da 'data/social_queue.json' dosyasındaki onaylanmış metinleri zamanlayın.")

if __name__ == "__main__":
    main()