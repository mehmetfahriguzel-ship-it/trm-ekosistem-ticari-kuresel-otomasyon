# -*- coding: utf-8 -*-
"""
Sözleşme Motoru — ürün-komisyon sözleşmesi taslak üretici.
Tedarikçi↔perakende eşleşmesi için TR/EN/DE hazır şablonlar.
"""
import veritabani as db
import skor_motoru as sk


def sozlesme_uret(firma, urun="", komisyon=10.0, tutar="", alici="",
                  satici="", dil=None, yon=""):
    """Firma + ürün + komisyon oranına göre sözleşme metni üretir.
    yon: 'tedarikci' ise alıcı biz oluruz (tedarik sözleşmesi);
         'perakende' ise satıcı biz oluruz (satış komisyon sözleşmesi)."""
    dil = dil or sk.firma_dili(firma)
    komisyon = float(komisyon or 10)
    alici = alici or "[ALICI FİRMA]"
    satici = satici or "[SATICI FİRMA]"
    tutar = tutar or "[TUTAR]"
    tarih = "[TARİH]"
    ulke = firma.get("ulke", "")

    if dil == "tr":
        return _tr(urun, komisyon, tutar, alici, satici, tarih, yon, ulke)
    if dil == "de":
        return _de(urun, komisyon, tutar, alici, satici, tarih, yon, ulke)
    return _en(urun, komisyon, tutar, alici, satici, tarih, yon, ulke)


def _tr(urun, komisyon, tutar, alici, satici, tarih, yon, ulke):
    if yon == "tedarikci":
        return f"""ÜRÜN TEDARİK SÖZLEŞMESİ

Sözleşme Tarihi: {tarih}
Taraflar:
  ALICI (Tedarik Eden): {satici}
  SATICI (Tedarik Eden Taraf): {alici}

KONU: {urun or '[ÜRÜN]'} ürününün tedariki ve satışı.

MADDE 1 — TARAFLAR
İşbu sözleşme, yukarıda unvanları yazılı taraflar arasında,
{urun or '[ÜRÜN]'} ürününün tedariki, komisyonculuk ve satışı
kapsamında akdedilmiştir.

MADDE 2 — KOMİSYON
Satış bedelinin %{komisyon} kadarı komisyon olarak taraflar
arasında paylaştırılır. Komisyon, tahsil edilen net satış
bedeli üzerinden hesaplanır.

MADDE 3 — SÜRE
İşbu sözleşme {tarih} tarihinden itibaren 1 (bir) yıl süreyle
yürürlükte olup, taraflardan biri yazılı bildirimde bulunmadıkça
automatik olarak 1 (bir) yıl daha uzar.

MADDE 4 — FESİH
Taraflar, 30 (otuz) gün önceden yazılı bildirim ile sözleşmeyi
feshedebilir.

MADDE 5 — ÖDEME
Komisyon ödemesi, tarafça bildirilen IBAN / banka hesap
numarasına, fatura veya yazarın ibraz ettiği satış hasılatına
istinaden yapılır. Ödeme gününde geçerli TCMB döviz kuru
kullanılır.

MADDE 6 — UYUŞMAZLIK
İşbu sözleşmeden doğan uyuşmazlıklarda {ulke or 'ilgili ülke'}
mahkemeleri ve icra daireleri yetkilidir.

İMZALAR:

{alici}
Adı Soyadı / Kaşe:

{satici}
Adı Soyadı / Kaşe:"""
    return f"""ÜRÜN SATIŞ KOMİSYON SÖZLEŞMESİ

Sözleşme Tarihi: {tarih}
Taraflar:
  SATICI (Ürün Tedarik Eden): {satici}
  KOMİSYONCU (Satışı Yapan): {alici}

KONU: {urun or '[ÜRÜN]'} ürününün komisyon karşılığı satışı.

MADDE 1 — KAPSAM
SATICI, KOMİSYONCU'ya {urun or '[ÜRÜN]'} ürününü satması için
toptan bedelle devreder. KOMİSYONCU, ürünü kendi belirleyeceği
perakende fiyat üzerinden satar.

MADDE 2 — KOMİSYON
Satış hasılatının %{komisyon} kadarı SATICI'ya komisyon/hasılat
payı olarak ödenir. Ödeme, satış gerçekleşmesinden itibaren
15 (on beş) gün içinde yapılır.

MADDE 3 — SÜRE
İşbu sözleşme 1 (bir) yıl süreyle yürürlüktedir.

MADDE 4 — FESİH
Taraflar 30 (otuz) gün önceden yazılı bildirimle feshedebilir.

MADDE 5 — UYUŞMAZLIK
Uyuşmazlıklarda {ulke or 'ilgili ülke'} mahkemeleri yetkilidir.

İMZALAR:

{satici}
Adı Soyadı / Kaşe:

{alici}
Adı Soyadı / Kaşe:"""


def _en(urun, komisyon, tutar, alici, satici, tarih, yon, ulke):
    if yon == "tedarikci":
        return f"""PRODUCT SUPPLY AGREEMENT

Date: {tarih}
Parties:
  BUYER: {satici}
  SUPPLIER: {alici}

SUBJECT: Supply and sale of {urun or '[PRODUCT]'}.

1. PARTIES — This agreement is made between the parties above
   regarding the supply and commission-based sale of
   {urun or '[PRODUCT]'}.

2. COMMISSION — {komisyon}% of the net sales proceeds shall be
   shared as commission between the parties.

3. TERM — This agreement is valid for 1 (one) year from the
   date of signature and renews automatically unless terminated.

4. TERMINATION — Either party may terminate with 30 days'
   written notice.

5. GOVERNING LAW — Disputes shall be resolved by the courts of
   {ulke or 'the relevant jurisdiction'}.

SIGNATURES:

{alici}
Name / Stamp:

{satici}
Name / Stamp:"""
    return f"""PRODUCT SALES COMMISSION AGREEMENT

Date: {tarih}
Parties:
  SUPPLIER: {satici}
  AGENT (Sales Partner): {alici}

SUBJECT: Commission-based sale of {urun or '[PRODUCT]'}.

1. SCOPE — SUPPLIER delivers {urun or '[PRODUCT]'} to AGENT at
   wholesale price. AGENT sells at its own retail price.

2. COMMISSION — {komisyon}% of sales proceeds is payable to
   SUPPLIER as commission/revenue share, within 15 days of sale.

3. TERM — This agreement is valid for 1 (one) year.

4. TERMINATION — Either party may terminate with 30 days'
   written notice.

5. GOVERNING LAW — Disputes resolved by courts of
   {ulke or 'the relevant jurisdiction'}.

SIGNATURES:

{satici}
Name / Stamp:

{alici}
Name / Stamp:"""


def _de(urun, komisyon, tutar, alici, satici, tarih, yon, ulke):
    if yon == "tedarikci":
        return f"""PRODUKT-LIEFERVERTRAG

Vertragsdatum: {tarih}
Parteien:
  KÄUFER: {satici}
  LIEFERANT: {alici}

GEGENSTAND: Lieferung und Verkauf von {urun or '[PRODUKT]'}.

1. PARTEIEN — Dieser Vertrag wird zwischen den oben genannten
   Parteien über die Lieferung und den provisionsbasierten Verkauf
   von {urun or '[PRODUKT]'} geschlossen.

2. PROVISION — {komisyon}% des Nettoverkaufserlöses werden als
   Provision zwischen den Parteien aufgeteilt.

3. LAUFZEIT — Dieser Vertrag gilt für 1 (ein) Jahr ab
   Unterzeichnung und verlängert sich automatisch.

4. KÜNDIGUNG — Jede Partei kann mit 30 Tagen schriftlicher
   Frist kündigen.

5. ANWENDBARES RECHT — Streitigkeiten werden von den Gerichten
   in {ulke or 'der zuständigen Jurisdiktion'} beigelegt.

UNTERSCHRIFTEN:

{alici}
Name / Stempel:

{satici}
Name / Stempel:"""
    return f"""PRODUKT-VERKAUFSPROVISIONVERTRAG

Vertragsdatum: {tarih}
Parteien:
  LIEFERANT: {satici}
  VERTRIEBSPARTNER: {alici}

GEGENSTAND: Provisionsbasierter Verkauf von {urun or '[PRODUKT]'}.

1. UMFANG — LIEFERANT liefert {urun or '[PRODUKT]'} zu
   Großhandelspreisen an VERTRIEBSPARTNER, der zu eigenen
   Einzelhandelspreisen verkauft.

2. PROVISION — {komisyon}% des Verkaufserlöses wird innerhalb
   von 15 Tagen nach Verkauf an LIEFERANT gezahlt.

3. LAUFZEIT — Dieser Vertrag gilt für 1 (ein) Jahr.

4. KÜNDIGUNG — Kündigung mit 30 Tagen Frist möglich.

5. ANWENDBARES RECHT — Gerichte in {ulke or 'der zuständigen Jurisdiktion'}.

UNTERSCHRIFTEN:

{satici}
Name / Stempel:

{alici}
Name / Stempel:"""
