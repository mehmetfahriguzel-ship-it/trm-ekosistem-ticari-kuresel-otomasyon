# -*- coding: utf-8 -*-
"""
Arız Ped RSS Feed Oluşturucu
Metricool'un otomatik okuyacağı RSS 2.0 formatında feed üretir.
"""
import json
import os
from datetime import datetime
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom.minidom import parseString

# Dosya yolları
ARIZ_PED_METINLER = "ariz_ped_icerik_arsivi/ariz_ped_reklam_metinleri.json"
RSS_CIKTI_DOSYASI = "data/ariz_ped_rss_feed.xml"

def ariz_ped_iceriklerini_yukle():
    """Arız Ped içeriklerini iç içe geçmiş JSON yapısından düz bir listeye çıkarır."""
    icerikler = []
    if os.path.exists(ARIZ_PED_METINLER):
        with open(ARIZ_PED_METINLER, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, dict) and "hedef_kitleler" in data:
                for kitle_adi, kitle_verisi in data["hedef_kitleler"].items():
                    if "varyasyonlar" in kitle_verisi:
                        for varyasyon in kitle_verisi["varyasyonlar"]:
                            metin = varyasyon.get("birincil_metin", "")
                            hashtags = " ".join(varyasyon.get("hashtags", []))
                            icerikler.append({
                                "baslik": varyasyon.get("baslik", "Arız Ped Kampanyası"),
                                "aciklama": f"{metin}\n\n{hashtags}".strip(),
                                "hedef_kitle": kitle_verisi.get("etiket", kitle_adi),
                                "tarih": datetime.now().isoformat()
                            })
    return icerikler

def rss_feed_olustur(icerikler):
    """RSS 2.0 formatında feed oluşturur."""
    rss = Element("rss", version="2.0")
    channel = SubElement(rss, "channel")
    
    SubElement(channel, "title").text = "Arız Ped Otomatik Sosyal Medya İçerikleri"
    SubElement(channel, "link").text = "https://trendurunlermarket.com" # Kendi sitenizle değiştirebilirsiniz
    SubElement(channel, "description").text = "Arız Ped için otomatik oluşturulmuş, Muhafız Ajan'dan geçmiş içerikler."
    SubElement(channel, "lastBuildDate").text = datetime.now().strftime("%a, %d %b %Y %H:%M:%S +0000")
    SubElement(channel, "language").text = "tr"
    
    for icerik in icerikler:
        item = SubElement(channel, "item")
        SubElement(item, "title").text = icerik["baslik"]
        SubElement(item, "description").text = icerik["aciklama"]
        SubElement(item, "pubDate").text = datetime.now().strftime("%a, %d %b %Y %H:%M:%S +0000")
        SubElement(item, "category").text = icerik["hedef_kitle"]
    
    # XML'i okunabilir formatta güzelleştir
    rough_string = tostring(rss, encoding='utf-8')
    reparsed = parseString(rough_string)
    return reparsed.toprettyxml(indent="  ", encoding='utf-8').decode('utf-8')

def main():
    print("=" * 60)
    print("📡 ARIZ PED RSS FEED OLUŞTURUCU BAŞLATILIYOR")
    print("=" * 60)
    
    icerikler = ariz_ped_iceriklerini_yukle()
    print(f"\n📦 {len(icerikler)} içerik bulundu ve işleniyor...")
    
    rss_xml = rss_feed_olustur(icerikler)
    
    os.makedirs(os.path.dirname(RSS_CIKTI_DOSYASI), exist_ok=True)
    with open(RSS_CIKTI_DOSYASI, 'w', encoding='utf-8') as f:
        f.write(rss_xml)
    
    print(f"\n✅ RSS Feed başarıyla oluşturuldu!")
    print(f"📂 Dosya Konumu: {os.path.abspath(RSS_CIKTI_DOSYASI)}")
    
    print("\n💡 SONRAKİ ADIM (Çok Önemli):")
    print("Metricool bulut tabanlı olduğu için 'file://' protokolü yerine 'https://' linki ister.")
    print("Bu XML dosyasını 4 blog sitenizden birinin ana dizinine (FTP veya WordPress Ortam) yükleyin.")
    print("Örnek Link: https://siteniz.com/ariz_ped_rss_feed.xml")

if __name__ == "__main__":
    main()