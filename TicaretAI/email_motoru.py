# -*- coding: utf-8 -*-
"""
E-posta Motoru - cok dilli satis/tanitim sablonlari + uretim.
Desteklenen diller: tr, en, de, fr, es, it, pt, ru, zh, ja, ar, pl
"""

import os

# Her dil icin: (konu_sablonu, govde_sablonu)
# Degiskenler: {firma}, {urun}, {gonderen}, {sehir}, {web}
SABLONLAR = {
"tr": {
 "konu": "{urun} icin is birligi teklifi - {gonderen}",
 "govde": """Sayin Yetkili,

Firmamiz {gonderen}, {urun} alaninda faaliyet gostermektedir.
Firmanizin faaliyet alanina hitap edebilecegimizi dusunduk ve
is birligi olanaklarini degerlendirmek istedik.

Urunlerimiz ve fiyatlandirmamiz hakkinda detayli bilgi
ve numunelerimizi memnuniyetle iletebiliriz.

Uygun bir gorusme zamani icin size donus yapmanizi rica ederiz.

Saygilarimizla,
{gonderen}"""},
"en": {
 "konu": "Business proposal for {urun} - {gonderen}",
 "govde": """Dear Sir/Madam,

We are {gonderen}, active in the field of {urun}.
We believe our products could be relevant to your business
and would like to explore cooperation opportunities.

We would be happy to share detailed product information,
pricing and samples upon your interest.

We look forward to your reply at your convenience.

Best regards,
{gonderen}"""},
"de": {
 "konu": "Angebot zu {urun} - {gonderen}",
 "govde": """Sehr geehrte Damen und Herren,

wir sind {gonderen} und im Bereich {urun} tatig.
Wir glauben, dass unsere Produkte fuer Ihr Unternehmen
relevant sein konnten und moechten gerne eine
Zusammenarbeit pruefen.

Gerne senden wir Ihnen detaillierte Produktinformationen,
Preise und Muster zu.

Wir freuen uns auf Ihre Rueckmeldung.

Mit freundlichen Gruessen,
{gonderen}"""},
"fr": {
 "konu": "Proposition commerciale - {urun} - {gonderen}",
 "govde": """Madame, Monsieur,

Nous sommes {gonderen}, actifs dans le domaine de {urun}.
Nos produits pourraient correspondre a votre activite
et nous souhaiterions explorer des opportunites de cooperation.

Nous serions heureux de vous transmettre des informations
detaillées, nos prix et des echantillons.

Dans l'attente de votre retour.

Cordialement,
{gonderen}"""},
"es": {
 "konu": "Propuesta comercial - {urun} - {gonderen}",
 "govde": """Estimado/a:

Somos {gonderen}, empresa activa en el sector de {urun}.
Creemos que nuestros productos pueden ser de interes
para su empresa y nos gustaria explorar oportunidades
de colaboracion.

Con gusto le enviaremos informacion detallada,
precios y muestras.

Quedamos a la espera de su respuesta.

Atentamente,
{gonderen}"""},
"it": {
 "konu": "Proposta commerciale - {urun} - {gonderen}",
 "govde": """Gentile Cliente,

Siamo {gonderen}, attivi nel settore {urun}.
I nostri prodotti potrebbero essere di interesse
per la Vostra azienda e desidereremmo esplorare
opportunita di collaborazione.

Saremo lieti di inviarVi informazioni dettagliate,
prezzi e campioni.

Restiamo in attesa di un Vostro gentile riscontro.

Cordiali saluti,
{gonderen}"""},
"pt": {
 "konu": "Proposta comercial - {urun} - {gonderen}",
 "govde": """Prezado/a Sr/Sra,

Somos a {gonderen}, atuando no setor de {urun}.
Acreditamos que nossos produtos podem ser relevantes
para sua empresa e gostaríamos de explorar
oportunidades de cooperacao.

Teremos prazer em enviar informacoes detalhadas,
precos e amostras.

Aguardamos seu retorno.

Atenciosamente,
{gonderen}"""},
"ru": {
 "konu": "  - {urun} - {gonderen}",
 "govde": """ !

 — {gonderen},    {urun}.
 ,      
  ,    
 .

     ,
-  .

   .

 ,
{gonderen}"""},
"zh": {
 "konu": "{urun}  - {gonderen}",
 "govde": """/：

 {gonderen}， {urun} 。
，
。

，、。

。


{gonderen}"""},
"ja": {
 "konu": "{urun}  - {gonderen}",
 "govde": """

 {gonderen} 。{urun} 。
、
。

、・・
。

。


{gonderen}"""},
"ar": {
 "konu": "عرض تجاري - {urun} - {gonderen}",
 "govde": """السادة الكرام،

نحن {gonderen}، نعمل في مجال {urun}.
نعتقد أن منتجاتنا قد تكون مناسبة لنشاطكم
ونود استكشاف فرص التعاون.

يسعدنا إرسال معلومات تفصيلية عن المنتجات
والأسعار والعينات.

ننتظر ردكم الكريم.

مع خالص التحية،
{gonderen}"""},
"pl": {
 "konu": "Propozycja wspolpracy - {urun} - {gonderen}",
 "govde": """Szanowni Panstwo,

jestesmy {gonderen}, dzialamy w branzy {urun}.
Uznajemy, ze nasze produkty moga byc interesujace
dla Panstwa firmy i chcielibysmy omowic
mozliwosci wspolpracy.

Chetnie przeslemy szczegolowe informacje,
cennik i probki.

Czekamy na Panstwa odpowiedz.

Z powazaniem,
{gonderen}"""},
"el": {
 "konu": "Εμπορικη προταση - {urun} - {gonderen}",
 "govde": """Αξιοτιμοι Κυριοι,

ειμαστε η {gonderen}, δραστηριοποιουμαστε στον τομεα {urun}.
Πιστευουμε οτι τα προϊοντα μας μπορει να ενδιαφερουν
την εταιρεια σας και θα ηθελαμε να συζητησουμε
δυνατοτητες συνεργασιας.

Θα χαρουμε να σας στειλουμε λεπτομερη πληροφορια,
τιμες και δειγματα.

Περιμενουμε την απαντηση σας.

Με εκτιμηση,
{gonderen}"""},
}

# Takip (follow-up) sablonlari - "ilk" ile ayni yapida, kisa
# yon='tedarikci' sablonlari: biz urun ureticisi/toptanci ariyoruz
TEDARIK_SABLONLAR = {
"tr": {
 "konu": "Tedarik talebi: {urun} - {gonderen}",
 "govde": """Sayin Yetkili,

Firmamiz {gonderen} olup {urun} alaninda faaliyet gostermekteyiz.
Uretimimiz icin guvenilir tedarikcilerinizi arastiriyoruz.

Firmanizin uretim kapasitesi, minimum siparis miktari ve
teslimat kosullari hakkinda bilgi almak isteriz.

Fiyat listesi ve katalog gonderebilir misiniz?

Saygilarimizla,
{gonderen}"""},
"en": {
 "konu": "Supply inquiry: {urun} - {gonderen}",
 "govde": """Dear Sir/Madam,

We are {gonderen}, active in {urun}.
We are currently looking for reliable suppliers for our production.

We would appreciate information about your production capacity,
minimum order quantities and delivery terms.

Could you please send us your price list and catalog?

Best regards,
{gonderen}"""},
"de": {
 "konu": "Anfrage zu {urun} - {gonderen}",
 "govde": """Sehr geehrte Damen und Herren,

wir sind {gonderen} und im Bereich {urun} tatig.
Wir suchen zuverlassige Lieferanten fur unsere Produktion.

Wir wurden uns uber Angaben zu Ihrer Produktionskapazitat,
Mindestbestellmengen und Lieferbedingungen freuen.

Konnten Sie uns bitte Ihre Preisliste und Ihren Katalog zusenden?

Mit freundlichen Gruessen,
{gonderen}"""},
"fr": {
 "konu": "Demande de fournisseur - {urun} - {gonderen}",
 "govde": """Madame, Monsieur,

Nous sommes {gonderen}, actifs dans le domaine de {urun}.
Nous recherchons des fournisseurs fiables pour notre production.

Nous souhaiterions connaitre votre capacite de production,
vos quantites minimales de commande et vos conditions de livraison.

Pourriez-vous nous envoyer votre liste de prix et votre catalogue ?

Cordialement,
{gonderen}"""},
"es": {
 "konu": "Solicitud de proveedor - {urun} - {gonderen}",
 "govde": """Estimado/a:

Somos {gonderen}, empresa activa en el sector de {urun}.
Buscamos proveedores fiables para nuestra produccion.

Nos gustaria conocer su capacidad de produccion,
cantidades minimas de pedido y condiciones de entrega.

Podria enviarnos su lista de precios y catalogo?

Atentamente,
{gonderen}"""},
"it": {
 "konu": "Richiesta fornitore - {urun} - {gonderen}",
 "govde": """Gentile Cliente,

Siamo {gonderen}, attivi nel settore {urun}.
Stiamo cercando fornitori affidabili per la nostra produzione.

Vorremmo conoscere la Vostra capacita produttiva,
le quantita minime d'ordine e le condizioni di consegna.

Potrebbe inviarci il listino prezzi e il catalogo?

Cordiali saluti,
{gonderen}"""},
"pt": {
 "konu": "Pedido de fornecedor - {urun} - {gonderen}",
 "govde": """Prezado/a Sr/Sra,

Somos a {gonderen}, atuando no setor de {urun}.
Procuramos fornecedores confiaveis para nossa producao.

Gostariamos de conhecer sua capacidade de producao,
quantidades minimas de pedido e condicoes de entrega.

Poderia nos enviar sua lista de precos e catalogo?

Atenciosamente,
{gonderen}"""},
"ru": {
 "konu": "  - {urun} - {gonderen}",
 "govde": """ ,

 — {gonderen},    {urun}.
      .

      
,      .

     -  ?

 ,
{gonderen}"""},
"zh": {
 "konu": " - {urun} - {gonderen}",
 "govde": """/：

 {gonderen}， {urun} 。
。

、。

？


{gonderen}"""},
"ja": {
 "konu": " - {urun} - {gonderen}",
 "govde": """

{gonderen}。{urun}。
。

、、
。

。


{gonderen}"""},
"ar": {
 "konu": "طلب مورد - {urun} - {gonderen}",
 "govde": """السادة الكرام،

نحن {gonderen}، نعمل في مجال {urun}.
نبحث عن موردين موثوقين لإنتاجنا.

نود معرفة طاقتك الإنتاجية والحد الأدنى للطلب
وشروط التسليم.

هل يمكنكم إرسال قائمة الأسعار والكتالوج؟

مع خالص التحية،
{gonderen}"""},
"pl": {
 "konu": "Zapytanie o dostawcę - {urun} - {gonderen}",
 "govde": """Szanowni Panstwo,

jestesmy {gonderen}, dzialamy w branzy {urun}.
Szukamy niezawodnych dostawcow dla naszej produkcji.

Chcielibysmy poznac Panstwa moce produkcyjne,
minimalne ilosci zamowien i warunki dostawy.

Czy moglibyscie Panstwo przeslac cennik i katalog?

Z powazaniem,
{gonderen}"""},
"el": {
 "konu": "Αιτημα προμηθευτη - {urun} - {gonderen}",
 "govde": """Αξιοτιμοι Κυριοι,

ειμαστε η {gonderen}, δραστηριοποιουμαστε στον τομεα {urun}.
Αναζητουμε αξιοπιστημους προμηθευτες για την παραγωγη μας.

Θα ηθελαμε να γνωρισουμε τη παραγωγικη σας δυναμικοτητα,
τις ελαχιστες ποσοτητες παραγγελιας και τους ορους παραδοσης.

Μπορειτε να μας στειλετε τιμοκαταλογο και καταλογο;

Με εκτιμηση,
{gonderen}"""},
}

TAKIP_EK = {
"tr": "\n\nNot: Bu mesajimiz takip niteligindedir. Detayli bilgi icin tesekkur ederiz.",
"en": "\n\nNote: This is a follow-up to our previous message. Thank you for your time.",
"de": "\n\nHinweis: Dies ist eine Nachfassnachricht zu unserer vorherigen E-Mail.",
"fr": "\n\nNote : Ceci est un message de suivi suite a notre precedent e-mail.",
"es": "\n\nNota: Este es un mensaje de seguimiento de nuestro correo anterior.",
"default": "\n\nNote: This is a follow-up message.",
}

def _doldur(sablon, firma, urun, gonderen):
    sehir = firma.get("sehir") or ""
    return (sablon.replace("{firma}", firma.get("ad","") or "Sir/Madam")
                    .replace("{urun}", urun or "our products")
                    .replace("{gonderen}", gonderen or "our company")
                    .replace("{sehir}", sehir)
                    .replace("{web}", firma.get("web","") or ""))

def email_uret(firma, urun, gonderen, dil=None, asama="ilk", yon=None):
    """Firma icin dil + asamaya gore e-posta uretir -> (konu, icerik)
    yon='tedarikci' ise tedarik talebi sablonu kullanilir."""
    if not dil:
        try:
            from skor_motoru import firma_dili
            dil = firma_dili(firma)
        except Exception:
            dil = "en"
    if asama == "ilk" and yon == "tedarikci":
        sablon = TEDARIK_SABLONLAR.get(dil, TEDARIK_SABLONLAR["en"])
    else:
        sablon = SABLONLAR.get(dil, SABLONLAR["en"])
    konu = _doldur(sablon["konu"], firma, urun, gonderen)
    icerik = _doldur(sablon["govde"], firma, urun, gonderen)
    if asama != "ilk":
        icerik += TAKIP_EK.get(dil, TAKIP_EK["default"])
    return konu, icerik

# ── SMTP gonderimi (ayarlar.py: panel > data/ayarlar.json > .env) ──
def smtp_ayarlarini_getir():
    import ayarlar
    a = ayarlar.yukle()
    return {
        "host": a["smtp_host"],
        "port": int(a["smtp_port"] or 587),
        "kullanici": a["smtp_user"],
        "sifre": a["smtp_pass"],
        "gonderen_ad": a["smtp_ad"] or "TicaretAI",
    }

def email_gonder(alici, konu, icerik, cc=None):
    """SMTP ile gonderir. Ayar yoksa False + mesaj doner."""
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    a = smtp_ayarlarini_getir()
    if not a["host"] or not a["kullanici"]:
        return False, "SMTP ayarlanmamis (.env: SMTP_HOST, SMTP_USER, SMTP_PASS)"
    try:
        msg = MIMEMultipart()
        msg["From"] = f"{a['gonderen_ad']} <{a['kullanici']}>"
        msg["To"] = alici
        if cc: msg["Cc"] = cc
        msg["Subject"] = konu
        msg.attach(MIMEText(icerik, "plain", "utf-8"))
        with smtplib.SMTP(a["host"], a["port"], timeout=30) as s:
            s.starttls()
            s.login(a["kullanici"], a["sifre"])
            alicilar = [alici] + ([cc] if cc else [])
            s.sendmail(a["kullanici"], alicilar, msg.as_string())
        return True, "gonderildi"
    except Exception as e:
        return False, str(e)[:200]
