# -*- coding: utf-8 -*-
"""
TEK TIKLA RSS DÜZELTİCİ
Metricool'daki 'null' ve 'tek kutuda toplanma' sorununu kalıcı olarak çözer.
"""
import os

rss_icerik = """<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0">
  <channel>
    <title>Arız Ped Otomatik Kampanya</title>
    <link>https://trendurunlermarket.com</link>
    <description>Arız Ped için otomatik oluşturulmuş, Muhafız Ajan'dan geçmiş içerikler.</description>
    <lastBuildDate>Tue, 10 Nov 2026 16:00:00 +0000</lastBuildDate>
    <language>tr</language>
    
    <item>
      <title>Doğallıktan İlham Alan Konfor</title>
      <description>🌿 Doğallıktan ilham alan konfor: Ariz Ped, yumuşak ve cilt dostu yüzeyiyle gün boyu ferahlık hissi sunar. Kendinize nazik davranın.&#10;&#10;#ArızPed #DoğalYaşam #CiltDostu #Ferahlık</description>
      <pubDate>Tue, 10 Nov 2026 10:00:00 +0000</pubDate>
    </item>
    <item>
      <title>Cildinize Nazik, Gününüze Ferah</title>
      <description>🌸 Sade ve nazik bir dokunuş. Ariz Ped'in nefes alan yapısıyla günün her anında kendinizi iyi hissedin.&#10;&#10;#ArızPed #DoğalBakım #GünBoyuFerahlık</description>
      <pubDate>Tue, 10 Nov 2026 10:05:00 +0000</pubDate>
    </item>
    <item>
      <title>Sade Konfor, Doğal His</title>
      <description>✨ Doğallığı sevenler için tasarlandı: ince, yumuşak ve göze çarpmayan Ariz Ped ile konforu sadeleştirin. 🌿&#10;&#10;#ArızPed #SadeYaşam #CiltDostuKonfor</description>
      <pubDate>Tue, 10 Nov 2026 10:10:00 +0000</pubDate>
    </item>
    <item>
      <title>Gün Boyu Yumuşak Konfor</title>
      <description>✨ Gün boyu konfor bir lüks değil. Ariz Ped'in yumuşak yüzeyi ve nefes alan yapısıyla her an rahat hissedin. 🌸&#10;&#10;#ArızPed #GünBoyuKonfor #Ferahlık</description>
      <pubDate>Tue, 10 Nov 2026 10:15:00 +0000</pubDate>
    </item>
    <item>
      <title>Hassas Cilde Nazik Dokunuş</title>
      <description>🌸 Hassas cildiniz için nazik bir seçim: Ariz Ped yumuşak temas yüzeyiyle tahriş hissini azaltmaya yardımcı olur.&#10;&#10;#ArızPed #CiltDostu #Konfor</description>
      <pubDate>Tue, 10 Nov 2026 10:20:00 +0000</pubDate>
    </item>
    <item>
      <title>İnce Tasarım, Güvenli Sabitleme</title>
      <description>💫 İnce ama güvenilir. Ariz Ped gün boyu yerinde kalır, hareket özgürlüğünüzü kısıtlamaz. Konforu hissedin.&#10;&#10;#ArızPed #İnceTasarım #GünlükKonfor</description>
      <pubDate>Tue, 10 Nov 2026 10:25:00 +0000</pubDate>
    </item>
    <item>
      <title>Yoğun Tempoya Uyumlu Konfor</title>
      <description>✨ Toplantıdan spora, günün temposuna ayak uydurun. Ariz Ped ince ve göze çarpmayan tasarımıyla işinizi kolaylaştırır. 🌿&#10;&#10;#ArızPed #GençProfesyonel #GünlükKonfor</description>
      <pubDate>Tue, 10 Nov 2026 10:30:00 +0000</pubDate>
    </item>
    <item>
      <title>Pratik, Hijyenik, Taşınabilir</title>
      <description>🌿 Çantanıza atın, gün boyu rahat edin. Tekli paketlenen Ariz Ped hijyenik ve taşınabilir — her anınızda yanınızda.&#10;&#10;#ArızPed #PratikBakım #Ferahlık</description>
      <pubDate>Tue, 10 Nov 2026 10:35:00 +0000</pubDate>
    </item>
    <item>
      <title>Gününüzü Güvenle Planlayın</title>
      <description>💫 Kendinize ayırdığınız küçük konforler büyük fark yaratır. Ariz Ped ile gününüzü güvenle planlayın. ✨&#10;&#10;#ArızPed #KendineİyiBak #Konfor</description>
      <pubDate>Tue, 10 Nov 2026 10:40:00 +0000</pubDate>
    </item>
  </channel>
</rss>
"""

os.makedirs("data", exist_ok=True)
with open("data/ariz_ped_rss_feed.xml", "w", encoding="utf-8") as f:
    f.write(rss_icerik)

print("✅ Mükemmel! RSS dosyası 'data' klasörüne kusursuz formatla kaydedildi.")
print("📂 Konum: C:\\Users\\Habitat\\Desktop\\trm-ekosistem-ticari-kuresel-otomasyon\\data\\ariz_ped_rss_feed.xml")
print("\n💡 SON ADIM: Bu dosyayı alıp GitHub'daki deponuza sürükleyip bırakın ve 'Commit changes' deyin. Hepsi bu!")