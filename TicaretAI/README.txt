============================================================
 TICARETAI - AI Destekli Musteri/Satici Avcisi
============================================================

TradeCalculus mantiginda, tamamen yerel calisan sistem.

KURULUM:
  1) baslat.bat'a cift tikla  (veya: python app.py)
  2) Tarayicida http://localhost:5000 acilir

KULLANIM AKISI:
  1) Firmalar: elle ekle, "Ornek Veri Yukle" veya CSV/JSON ice aktar
     (kolonlar: ad, ulke, sehir, sektor, urunler, web, telefon)
  2) "Kampanya Olustur": urun + hedef ulke + sektor + min skor
  3) "Calistir": sistem her firmayi 0-100 skorlar, esik ustunu
     kontak e-postasi tahmin eder (info@, satis@, ad.soyad@domain)
     ve firmanin ulkesine gore dogru dilde e-posta taslagi uretir
     (12 dil: TR, EN, DE, FR, ES, IT, PT, RU, ZH, JA, AR, PL, EL)
  4) Taslaklar sekmesinden onizle / gonder / "yanit" isaretle
  5) "Takip Planla": gonderilenlere 3. gun icin takip e-postasi
  6) Aktivite Akisi = mini CRM (kim, ne zaman, ne oldu)

E-POSTA GONDERIMI (gercek SMTP):
  Ortam degiskenleri ile .env veya sistem env'e ekle:
    SMTP_HOST=smtp.gmail.com
    SMTP_PORT=587
    SMTP_USER=senin@mail.com
    SMTP_PASS=uygulama_sifresi
    SMTP_AD=TicaretAI
  Ayarlanmazsa taslaklar "taslak" olarak kalir, panelden kopyalayip
  kendi mail programinla gonderebilirsin.

VERITABANI: data/ticaret.db (SQLite - sifir kurulum)

NOT: Bu sistem TradeCalculus'in yerel/ozel versiyonudur.
Firma bulma icin halihazirda dis veri kaynagi bagli degil;
CSV/JSON ile kendi lead listeni yukle.


WEB'DEN FIRMA TOPLAMA (yeni):
  Panelde "Web'den Firma Ara" butonu -> urun + ulke + limit gir
  -> sistem DuckDuckGo'da arar, dizin sitelerini eler,
  gercek firma domain'lerini firmalar tablosuna ekler.
  "otomatik" modda urun+ulkeden 5 farkli sorgu dener.
  API: POST /api/kaynak/ara {sorgu|urun+otomatik, ulke, sektor, limit}
