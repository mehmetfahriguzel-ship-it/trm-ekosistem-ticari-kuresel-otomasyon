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

Ben {gonderen}, {urun} alaninda bagimsiz dis ticaret temsilcisi olarak faaliyet gosteriyorum.
Firmanizin faaliyet alanina hitap edebilecegimizi dusunduk ve
is birligi olanaklarini degerlendirmek istedik.

Urunler ve fiyatlandirma hakkinda detayli bilgi
ve numunelerimizi memnuniyetle iletebiliriz.

Uygun bir gorusme zamani icin size donus yapmanizi rica ederiz.

Saygilarimizla,
{gonderen}"""},
"en": {
 "konu": "Business proposal for {urun} - {gonderen}",
 "govde": """Dear Sir/Madam,

I am {gonderen}, an independent trade representative in the field of {urun}.
We believe our products could be relevant to your business
and would like to explore cooperation opportunities.

I would be happy to share detailed product information,
pricing and samples upon your interest.

We look forward to your reply at your convenience.

Best regards,
{gonderen}"""},
"de": {
 "konu": "Angebot zu {urun} - {gonderen}",
 "govde": """Sehr geehrte Damen und Herren,

ich bin {gonderen}, unabhangiger Handelsvertreter im Bereich {urun}.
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

Je suis {gonderen}, representant commercial independant dans le domaine de {urun}.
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

Soy {gonderen}, representante comercial independiente en el sector de {urun}.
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

Sono {gonderen}, rappresentante commerciale indipendente nel settore {urun}.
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

Sou {gonderen}, representante comercial independente no setor de {urun}.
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

ich bin {gonderen}, unabhangiger Handelsvertreter im Bereich {urun}.
Wir suchen zuverlassige Lieferanten fur unsere Produktion.

Wir wurden uns uber Angaben zu Ihrer Produktionskapazitat,
Mindestbestellmengen und Lieferbedingungen freuen.

Konnten Sie uns bitte Ihre Preisliste und Ihren Katalog zusenden?

Mit freundlichen Gruessen,
{gonderen}"""},
"fr": {
 "konu": "Demande de fournisseur - {urun} - {gonderen}",
 "govde": """Madame, Monsieur,

Je suis {gonderen}, representant commercial independant dans le domaine de {urun}.
Nous recherchons des fournisseurs fiables pour notre production.

Nous souhaiterions connaitre votre capacite de production,
vos quantites minimales de commande et vos conditions de livraison.

Pourriez-vous nous envoyer votre liste de prix et votre catalogue ?

Cordialement,
{gonderen}"""},
"es": {
 "konu": "Solicitud de proveedor - {urun} - {gonderen}",
 "govde": """Estimado/a:

Soy {gonderen}, representante comercial independiente en el sector de {urun}.
Buscamos proveedores fiables para nuestra produccion.

Nos gustaria conocer su capacidad de produccion,
cantidades minimas de pedido y condiciones de entrega.

Podria enviarnos su lista de precios y catalogo?

Atentamente,
{gonderen}"""},
"it": {
 "konu": "Richiesta fornitore - {urun} - {gonderen}",
 "govde": """Gentile Cliente,

Sono {gonderen}, rappresentante commerciale indipendente nel settore {urun}.
Stiamo cercando fornitori affidabili per la nostra produzione.

Vorremmo conoscere la Vostra capacita produttiva,
le quantita minime d'ordine e le condizioni di consegna.

Potrebbe inviarci il listino prezzi e il catalogo?

Cordiali saluti,
{gonderen}"""},
"pt": {
 "konu": "Pedido de fornecedor - {urun} - {gonderen}",
 "govde": """Prezado/a Sr/Sra,

Sou {gonderen}, representante comercial independente no setor de {urun}.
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

# Aracilik (broker) sablonlari - uretici ile aliciyi bulusturup komisyon aliyoruz.
# Numune gonderemeyiz; uretici tarafindan koordine edilir.
ARACILIK_SABLONLAR = {
"tr": {
 "konu": "Uretici-Alici Ortakligi Firsati - {urun} - {gonderen}",
 "govde": """Sayin Yetkili,

Ben {gonderen}, {urun} alaninda bagimsiz ticaret temsilcisi /
aracilik hizmeti veren bir danismanim.

Ureticileri dogru alicilarla, alicilari da guvenilir ureticilerle
dogrudan bulusturuyorum. Is birligimiz komisyon esasli olup
numune veya stok gonderimi tarafimizdan yapilmaz; tum islemler
ilgili taraflar arasinda dogrudan ve senetli sekilde yurur.

Eger uretim kapasitenizi degerlendirmek veya alici agimizla
kavusmak istiyorsaniz, kisa bir tanisma gorusmesi planlayabiliriz.

Saygilarimizla,
{gonderen}"""},
"en": {
 "konu": "Manufacturer-Buyer Partnership - {urun} - {gonderen}",
 "govde": """Dear Sir/Madam,

I am {gonderen}, an independent trade representative /
commission agent in {urun}.

I connect manufacturers with the right buyers and buyers with
reliable manufacturers. Our cooperation is commission-based;
we do not ship samples or stock ourselves — all transactions
are handled directly and contractually between the parties.

If you wish to evaluate your production capacity or reach our
buyer network, we would be glad to arrange a short introductory call.

Best regards,
{gonderen}"""},
"de": {
 "konu": "Hersteller-Abnehmer-Vermittlung - {urun} - {gonderen}",
 "govde": """Sehr geehrte Damen und Herren,

ich bin {gonderen}, unabhangiger Handelsvertreter /
Kommissionar im Bereich {urun}.

Ich vermittle Hersteller mit den passenden Abnehmern und
Abnehmer mit zuverlassigen Herstellern. Die Zusammenarbeit
erfolgt provisionsbasiert; Muster oder Ware versenden wir
nicht selbst — alle Transaktionen laufen direkt und
vertraglich zwischen den Parteien.

Wenn Sie Ihre Produktionskapazitat bewerten oder unser
Abnehmernetzwerk nutzen mochten, freuen wir uns uber ein
kurzes Kennenlerngespräch.

Mit freundlichen Gruessen,
{gonderen}"""},
"fr": {
 "konu": "Mise en relation fabricant-acheteur - {urun} - {gonderen}",
 "govde": """Madame, Monsieur,

je suis {gonderen}, representant commercial independant /
agent commissionnaire dans le domaine de {urun}.

Je mets en relation les fabricants avec les bons acheteurs et
les acheteurs avec des fabricants fiables. Notre cooperation
fonctionne a la commission ; nous n'expedions ni echantillons
ni marchandises — toutes les transactions se font directement
et contractuellement entre les parties.

Si vous souhaitez evaluer votre capacite de production ou
acceder a notre reseau d'acheteurs, nous serions ravis
d'organiser un court appel de presentation.

Cordialement,
{gonderen}"""},
"es": {
 "konu": "Puente fabricante-comprador - {urun} - {gonderen}",
 "govde": """Estimado/a:

Soy {gonderen}, representante comercial independiente /
agente de comision en el sector de {urun}.

Pongo en contacto a fabricantes con los compradores adecuados
y a compradores con fabricantes fiables. Nuestra colaboracion
es por comision; no enviamos muestras ni mercancia — todas las
transacciones se gestionan directamente y por contrato entre
las partes.

Si desea evaluar su capacidad de produccion o acceder a
nuestra red de compradores, estariamos encantados de
programar una breve llamada de presentacion.

Atentamente,
{gonderen}"""},
"it": {
 "konu": "Intermediazione produttore-acquirente - {urun} - {gonderen}",
 "govde": """Gentile Cliente,

sono {gonderen}, rappresentante commerciale indipendente /
agente commissionario nel settore {urun}.

Metto in contatto produttori con gli acquirenti giusti e
acquirenti con produttori affidabili. La nostra collaborazione
avviene a commissione; non spediamo campioni o merci — tutte
le transazioni avvengono direttamente e per contratto tra le
parti.

Se desidera valutare la Vostra capacita produttiva o accedere
alla nostra rete di acquirenti, sarei lieto/a di fissare una
breve chiamata introduttiva.

Cordiali saluti,
{gonderen}"""},
}

# Aliciya giden sablon: "size guvenilir uretici/tedarikci bulurum"
ALICI_SABLONLAR = {
"tr": {
 "konu": "{urun} icin guvenilir tedarikci bulma - {gonderen}",
 "govde": """Sayin Yetkili,

Ben {gonderen}, bagimsiz dis ticaret aracisi / komisyon
temsilcisiyim. Turkiye'deki guvenilir ureticileri
Almanya'daki alicilarla bulusturuyorum.

{urun} alimi yapiyorsaniz, ihtiyaciniza uygun ureticileri
arastirip size sunabilirim. Is birligimiz komisyon esaslidir;
numune veya on odeme tarafimizdan yapilmaz, tum islemler
senetli sekilde taraflar arasinda yurur.

Kisa bir tanisma gorusmesi planlamak ister misiniz?

Saygilarimizla,
{gonderen}"""},
"en": {
 "konu": "Reliable {urun} suppliers for you - {gonderen}",
 "govde": """Dear Sir/Madam,

I am {gonderen}, an independent foreign trade broker /
commission agent. I connect reliable manufacturers in
Turkey with buyers in Germany.

If you are sourcing {urun}, I can research and present
suppliers that fit your requirements. Our cooperation is
commission-based; we do not handle samples or prepayment —
all transactions run contractually between the parties.

Would you be open to a short introductory call?

Best regards,
{gonderen}"""},
"de": {
 "konu": "Zuverlassige {urun}-Lieferanten fur Sie - {gonderen}",
 "govde": """Sehr geehrte Damen und Herren,

ich bin {gonderen}, unabhangiger Aubenhandelsmakler /
Kommissionar. Ich vermittle zuverlassige Hersteller in der
Turkei mit Abnehmern in Deutschland.

Wenn Sie {urun} einkaufen, kann ich passende Lieferanten
fur Sie recherchieren und vorstellen. Die Zusammenarbeit
erfolgt provisionsbasiert; Muster oder Vorauszahlungen
ubernehmen wir nicht — alle Transaktionen laufen
vertraglich zwischen den Parteien.

Hatten Sie Interesse an einem kurzen Kennenlerngespräch?

Mit freundlichen Gruessen,
{gonderen}"""},
"fr": {
 "konu": "Fournisseurs {urun} fiables pour vous - {gonderen}",
 "govde": """Madame, Monsieur,

je suis {gonderen}, courtier en commerce exterior independant /
agent commissionnaire. Je mets en relation des fabricants
fiables en Turquie avec des acheteurs en Allemagne.

Si vous achetez des {urun}, je peux rechercher et vous
presenter des fournisseurs adaptes a vos besoins. Notre
cooperation est a la commission ; nous ne gereons ni
echantillons ni prepaiements — toutes les transactions se
font contractuellement entre les parties.

Seriez-vous ouvert a un court appel de presentation ?

Cordialement,
{gonderen}"""},
"es": {
 "konu": "Proveedores de {urun} fiables para usted - {gonderen}",
 "govde": """Estimado/a:

Soy {gonderen}, agente intermediario de comercio exterior
independiente / comisionista. Pongo en contacto fabricantes
fiables en Turquia con compradores en Alemania.

Si adquiere {urun}, puedo investigar y presentarle
proveedores adecuados a sus necesidades. Nuestra colaboracion
es por comision; no gestionamos muestras ni pagos
anticipados — todas las transacciones se realizan
contractualmente entre las partes.

Le gustaria una breve llamada de presentacion?

Atentamente,
{gonderen}"""},
}

# Tedarikciye giden sablon: "size alici/musteri agi getiririm"
TEDARIKCI_BULUCU_SABLONLAR = {
"tr": {
 "konu": "{urun} icin Almania alici agi - {gonderen}",
 "govde": """Sayin Yetkili,

Ben {gonderen}, bagimsiz dis ticaret aracisi / komisyon
temsilcisiyim. Turkiye'deki ureticileri Almanya'daki
alicilarla bulusturuyorum.

{urun} uretiyor veya ihracat yapabiliyorsaniz, Almanya
pazarindaki alici agima ulasmanizi saglayabilirim.
Is birligimiz komisyon esaslidir; teslimatta odeme
prosedurunu birlikte belirleriz.

Kisa bir tanisma gorusmesi planlamak ister misiniz?

Saygilarimizla,
{gonderen}"""},
"en": {
 "konu": "Germany buyer network for your {urun} - {gonderen}",
 "govde": """Dear Sir/Madam,

I am {gonderen}, an independent foreign trade broker /
commission agent. I connect manufacturers in Turkey with
buyers in Germany.

If you produce or can export {urun}, I can give you access
to my buyer network in the German market. Our cooperation
is commission-based; we agree the payment procedure at
delivery together.

Would you be open to a short introductory call?

Best regards,
{gonderen}"""},
"de": {
 "konu": "Abnehmernetzwerk Deutschland fur {urun} - {gonderen}",
 "govde": """Sehr geehrte Damen und Herren,

ich bin {gonderen}, unabhangiger Aubenhandelsmakler /
Kommissionar. Ich vermittle Hersteller in der Turkei mit
Abnehmern in Deutschland.

Wenn Sie {urun} herstellen oder exportieren konnen, kann
ich Ihnen Zugang zu meinem Abnehmernetzwerk im deutschen
Markt ermoglichen. Die Zusammenarbeit erfolgt
provisionsbasiert; das Zahlungsprocedere bei Lieferung
vereinbaren wir gemeinsam.

Hatten Sie Interesse an einem kurzen Kennenlerngespräch?

Mit freundlichen Gruessen,
{gonderen}"""},
"fr": {
 "konu": "Reseau d'acheteurs Allemagne pour {urun} - {gonderen}",
 "govde": """Madame, Monsieur,

je suis {gonderen}, courtier en commerce exterior independant /
agent commissionnaire. Je mets en relation des fabricants
turcs avec des acheteurs en Allemagne.

Si vous produisez ou pouvez exporter des {urun}, je peux
vous donner acces a mon reseau d'acheteurs sur le marche
allemand. Notre cooperation est a la commission ; la
procedure de paiement a la livraison est definie ensemble.

Seriez-vous ouvert a un court appel de presentation ?

Cordialement,
{gonderen}"""},
"es": {
 "konu": "Red de compradores en Alemania para {urun} - {gonderen}",
 "govde": """Estimado/a:

Soy {gonderen}, agente intermediario de comercio exterior
independiente / comisionista. Pongo en contacto fabricantes
turcos con compradores en Alemania.

Si produce o puede exportar {urun}, puedo darle acceso a mi
red de compradores en el mercado aleman. Nuestra colaboracion
es por comision; el procedimiento de pago a la entrega se
define conjuntamente.

Le gustaria una breve llamada de presentacion?

Atentamente,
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

# Urun adi -> dile gore karsilik (sablonda dogal gorunsun diye)
URUN_TERIM = {
    "kuru meyve": {
        "tr": "kuru meyve ve kuruyemiş", "de": "Trockenfrüchte und Nüsse",
        "en": "dried fruits and nuts", "fr": "fruits secs et fruits à coque",
        "es": "frutos secos", "it": "frutta secca e frutta in guscio",
        "pt": "frutos secos", "ru": "  ",
    },
}

def _urun_l10n(urun, dil):
    """Urun adini alici diline cevirir; eslesme yoksa oldugu gibi birakir."""
    k = (urun or "").lower().strip()
    for anahtar, ceviriler in URUN_TERIM.items():
        if anahtar in k:
            return ceviriler.get(dil, ceviriler.get("en", urun))
    return urun or "our products"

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
    elif asama == "ilk" and yon == "alici_taraf":
        sablon = ALICI_SABLONLAR.get(dil, ALICI_SABLONLAR["en"])
    elif asama == "ilk" and yon == "tedarikci_taraf":
        sablon = TEDARIKCI_BULUCU_SABLONLAR.get(dil, TEDARIKCI_BULUCU_SABLONLAR["en"])
    elif asama == "ilk" and yon in ("aracilik", "broker", "komisyoncu"):
        sablon = ARACILIK_SABLONLAR.get(dil, ARACILIK_SABLONLAR["en"])
    else:
        sablon = SABLONLAR.get(dil, SABLONLAR["en"])
    urun_gosterim = _urun_l10n(urun, dil)
    konu = _doldur(sablon["konu"], firma, urun_gosterim, gonderen)
    icerik = _doldur(sablon["govde"], firma, urun_gosterim, gonderen)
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
