# -*- coding: utf-8 -*-
"""
Skor Motoru - firmanin kampanyaya uygunlugunu 0-100 arasi puanlar.
Kural tabanli (hizli, offline) + opsiyonel LLM (GROQ_API_KEY varsa).
"""
import os, re

# sektor eslesme sozlukleri (genisletilebilir)
SEKTOR_ESLESME = {
    "tekstil": ["textile","clothing","apparel","garment","fabric","fashion","giyim","tekstil"],
    "gida":    ["food","grocery","beverage","agro","tarim","gıda","yiyecek"],
    "elektronik":["electronics","electronic","tech","computer","phone","elektronik"],
    "mobilya": ["furniture","wood","mobilya","dekorasyon"],
    "kimya":   ["chemical","plastic","paint","kimya","plastik"],
    "makine":  ["machinery","machine","industrial","makine","endustri"],
    "saglik":  ["pharma","medical","health","cosmetic","kozmetik","saglik"],
    "otomotiv":["automotive","auto","spare","otomotiv","araba"],
    "ambalaj": ["packaging","packaging","ambalaj","karton"],
    "hizmet":  ["service","logistics","shipping","transport","hizmet","lojistik"],
}

# Rol eslesme sozlukleri: firma hangi tarafta?
# tedarikci = urun uretici/toptanci/tedarikci (biz ondan alacagiz)
# perakende = nihai tuketiciye satan magaza/online satici (biz ona satacagiz)
ROL_TEDARIKCI = ["manufacturer","manufacturer","supplier","wholesale","wholesaler",
                 "producer","factory","mill","importer","distributor","exporter",
                 "oem","production","tedarikçi","tedarikci","toptancı","toptanci",
                 "üretici","uretici","imalatçı","imalatci","fabrika","ithalatçı",
                 "ithalatci","ihracatçı","ihracatci","toptan"]
ROL_PERAKENDE = ["retail","retailer","store","shop","boutique","e-commerce",
                 "ecommerce","online store","marketplace","seller","dealer",
                 "perakende","perakendeci","mağaza","magaza","satıcı","satici",
                 "bakkal","market","zincir","showroom","bayi"]

def rol_tahmin(firma):
    """Firma rolunu tahmin eder: 'tedarikci' / 'perakende' / 'genel' / ''"""
    rol = (firma.get("rol") or "").lower().strip()
    if rol in ("tedarikci","tedarikçi","uretici","üretici","supplier","wholesale"):
        return "tedarikci"
    if rol in ("perakende","retail","satici","satıcı","musteri"):
        return "perakende"
    metin = " ".join(str(firma.get(k,"")) for k in
                     ("ad","sektor","urunler","notlar","web")).lower()
    t = sum(1 for k in ROL_TEDARIKCI if k in metin)
    p = sum(1 for k in ROL_PERAKENDE if k in metin)
    if t > p and t > 0: return "tedarikci"
    if p > t and p > 0: return "perakende"
    return "genel"

def rol_puani(firma, yon):
    """Kampanya yonune gore rol uyumu: 0-10 puan.
    yon='tedarikci' -> firma tedarikci tarafinda olmali
    yon='perakende' -> firma perakende/musteri tarafinda olmali
    yon='' -> taraf notr (her iki rol de kabul)"""
    if not yon or yon in ("her_iki", "aracilik", "broker", "komisyoncu"):
        return 5
    # yon eslestirme: alici_taraf -> alici (perakende) firma; tedarikci_taraf -> tedarikci firma
    if yon == "alici_taraf":
        yon_eff = "perakende"
    elif yon == "tedarikci_taraf":
        yon_eff = "tedarikci"
    else:
        yon_eff = yon
    firma_rol = rol_tahmin(firma)
    metin = " ".join(str(firma.get(k,"")) for k in
                     ("ad","sektor","urunler","notlar","web")).lower()
    hedef_kw = ROL_TEDARIKCI if yon_eff == "tedarikci" else ROL_PERAKENDE
    eslesme = sum(1 for k in hedef_kw if k in metin)
    if firma_rol == yon_eff:
        return 10
    if firma_rol == "genel":
        return min(8, 3 + eslesme * 2)
    # zit rol: yine de urunle ilgili olabilir, dusuk puan
    return min(5, eslesme)

# ulke -> e-posta dili eslesmesi
ULKE_DIL = {
    "almanya":"de","avusturya":"de","isvicre":"de","türkiye":"tr","turkey":"tr",
    "ingiltere":"en","abd":"en","abd":"en","amerika":"en","birleşik krallık":"en",
    "fransa":"fr","belçika":"fr","ispanya":"es","italya":"it","portekiz":"pt",
    "hollanda":"en","rusya":"ru","ukrayna":"ru","çin":"zh","cin":"zh",
    "japonya":"ja","güney kore":"ko","brezilya":"pt","arjantin":"es","meksika":"es",
    "kolombiya":"es","şili":"es","peru":"es",
    "misir":"ar","suudi arabistan":"ar","birleşik arap emirlikleri":"ar",
    "baë":"ar","baei":"ar","katar":"ar","kuveyt":"ar","fas":"ar","cezayir":"fr",
    "tunes":"fr","birleşik krallık":"en","birleşik devletler":"en",
    "polonya":"pl","cekya":"cs","romanya":"ro","macaristan":"hu","yunanistan":"el",
}

def _kelime_eslesme(metin, anahtarlar):
    m = (metin or "").lower()
    return sum(1 for k in anahtarlar if k in m)

def skorla(firma, kampanya):
    """firma: dict, kampanya: dict -> 0-100 skor + aciklama"""
    urun = (kampanya.get("urun") or "").lower()
    ulke_hedef = (kampanya.get("hedef_ulke") or "").lower()
    sektor_hedef = (kampanya.get("hedef_sektor") or "").lower()

    metin = " ".join(str(firma.get(k,"")) for k in
                     ("ad","sektor","urunler","notlar")).lower()

    puan = 20.0  # taban
    aciklama = []

    # 1) sektor eslesmesi (max 35)
    s_puan = 0
    if sektor_hedef:
        for sk, kws in SEKTOR_ESLESME.items():
            if sk in sektor_hedef or any(k in sektor_hedef for k in kws):
                s_puan = max(s_puan, min(35, 10 + 8 * _kelime_eslesme(metin, kws)))
        if s_puan == 0 and sektor_hedef in metin:
            s_puan = 25
    else:
        s_puan = 15
    puan += s_puan
    if s_puan >= 25: aciklama.append(f"sektor uyumu (+{int(s_puan)})")

    # 2) urun eslesmesi (max 30)
    u_puan = 0
    if urun:
        urun_kelimeler = [k.strip() for k in re.split(r"[,;|/]", urun) if k.strip()]
        for uk in urun_kelimeler:
            if uk.lower() in metin:
                u_puan += 15
        u_puan = min(30, u_puan)
    else:
        u_puan = 10
    puan += u_puan
    if u_puan >= 15: aciklama.append(f"urun uyumu (+{u_puan})")

    # 3) ulke eslesmesi (max 20)
    u2 = 0
    firma_ulke = (firma.get("ulke") or "").lower()
    if ulke_hedef:
        if ulke_hedef in firma_ulke or firma_ulke in ulke_hedef:
            u2 = 20; aciklama.append("hedef ulke (+20)")
        elif firma_ulke:
            u2 = 8
    else:
        u2 = 10 if firma_ulke else 0
    puan += u2

    # 4) veri kalitesi (max 15)
    k = 0
    if firma.get("web"):    k += 6
    if firma.get("telefon"):k += 3
    if firma.get("sehir"):  k += 2
    if firma.get("urunler"):k += 4
    puan += k
    if k >= 10: aciklama.append(f"iletisim verisi (+{k})")

    # 5) rol uyumu (max 10) - tedarikci mi ariyoruz, musteri mi
    rp = rol_puani(firma, kampanya.get("yon") or kampanya.get("rol") or "")
    puan += rp
    if rp >= 8:
        aciklama.append(f"rol uyumu ({'tedarikci' if (kampanya.get('yon') or '')=='tedarikci' else 'perakende'} +{rp})")

    return round(min(100, puan), 1), aciklama

def firma_dili(firma):
    """Firmanin ulkesine gore e-posta dili tahmini"""
    ulke = (firma.get("ulke") or "").lower()
    for anahtar, dil in ULKE_DIL.items():
        if anahtar in ulke:
            return dil
    web = (firma.get("web") or "").lower()
    for tld, dil in [(".de","de"),(".fr","fr"),(".es","es"),(".it","it"),(".ru","ru"),
                     (".cn","zh"),(".jp","ja"),(".com.tr","tr"),(".tr","tr")]:
        if tld in web: return dil
    return "en"

def domain_cikar(web):
    """www.ornek.com.tr -> ornek.com.tr ; http(s) ve path temizler"""
    if not web: return ""
    w = web.strip().lower()
    w = re.sub(r"^https?://", "", w)
    w = w.split("/")[0].split("?")[0]
    w = w.replace("www.", "")
    return w

def email_tahmin_et(firma, kontak=None):
    """Sirket domain'inden tipik e-posta kaliplarini uretir (dogrulanmamis)."""
    dom = domain_cikar(firma.get("web"))
    if not dom: return ""
    adaylar = []
    if kontak and kontak.get("ad"):
        parcalar = [p for p in re.split(r"\s+", kontak["ad"].strip()) if p]
        if parcalar:
            ilk = parcalar[0].lower(); son = parcalar[-1].lower()
            # turkce karakter temizle
            tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
            ilk = ilk.translate(tr); son = son.translate(tr)
            adaylar += [f"{ilk}.{son}@{dom}", f"{ilk}{son[0]}@{dom}",
                        f"{ilk}@{dom}", f"{son}@{dom}", f"info@{dom}",
                        f"export@{dom}", f"sales@{dom}"]
    if not adaylar:
        adaylar = [f"info@{dom}", f"export@{dom}", f"sales@{dom}", f"contact@{dom}"]
    # tekil liste
    gorulen = set(); sonuc = []
    for a in adaylar:
        if a not in gorulen:
            gorulen.add(a); sonuc.append(a)
    return sonuc[0]  # birincil tahmin; digerleri icin email_tahminleri()

def email_tahminleri(firma, kontak=None, limit=5):
    dom = domain_cikar(firma.get("web"))
    if not dom: return []
    adaylar = []
    if kontak and kontak.get("ad"):
        parcalar = [p for p in re.split(r"\s+", kontak["ad"].strip()) if p]
        if parcalar:
            tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
            isimler = [p.lower().translate(tr) for p in parcalar]
            ilk, son = isimler[0], isimler[-1]
            adaylar += [f"{ilk}.{son}@{dom}", f"{ilk}{son[0]}@{dom}",
                        f"{ilk}@{dom}", f"{son}@{dom}"]
    adaylar += [f"info@{dom}", f"export@{dom}", f"sales@{dom}", f"contact@{dom}",
                f"purchasing@{dom}", f"import@{dom}"]
    gorulen = set(); sonuc = []
    for a in adaylar:
        if a not in gorulen:
            gorulen.add(a); sonuc.append(a)
        if len(sonuc) >= limit: break
    return sonuc
