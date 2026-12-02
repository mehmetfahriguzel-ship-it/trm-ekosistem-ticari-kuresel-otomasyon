# -*- coding: utf-8 -*-
"""
Cevirici - 130+ dilde metin cevirisi.
Birincil: Google Translate ucretsiz endpoint (anahtar gerektirmez).
Yedek: MyMemory API.
"""
import requests, json, urllib.parse

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

# code -> Turkce dil adi (Google Translate kodlari)
DILLER = {
"tr":"Türkçe","en":"İngilizce","de":"Almanca","fr":"Fransızca","es":"İspanyolca",
"it":"İtalyanca","pt":"Portekizce","pt-BR":"Portekizce (Brezilya)","ru":"Rusça",
"zh-CN":"Çince (Basitleştirilmiş)","zh-TW":"Çince (Geleneksel)","ja":"Japonca",
"ko":"Korece","ar":"Arapça","pl":"Lehçe","el":"Yunanca","nl":"Flemenkçe",
"sv":"İsveççe","no":"Norveççe","da":"Danca","fi":"Fince","is":"İzlandaca",
"cs":"Çekçe","sk":"Slovakça","hu":"Macarca","ro":"Rumence","bg":"Bulgarca",
"hr":"Hırvatça","sl":"Slovence","sr":"Sırpça","bs":"Boşnakça","mk":"Makedonca",
"sq":"Arnavutça","et":"Estonca","lv":"Letonca","lt":"Litvanca","uk":"Ukraynaca",
"be":"Belarusça","ka":"Gürcüce","hy":"Ermenice","az":"Azerice","kk":"Kazakça",
"uz":"Özbekçe","tk":"Türkmence","ky":"Kırgızca","mn":"Moğolca","tg":"Tacikçe",
"af":"Afrikaanca","sw":"Svahili","am":"Amharca","ha":"Hausa","yo":"Yoruba",
"ig":"İgbo","zu":"Zulu","xh":"Xhosa","st":"Sesotho","sn":"Shona","ny":"Nyanja",
"mg":"Malgaşça","so":"Somalice","ti":"Tigrinya","om":"Oromo","rw":"Kinyarwanda",
"lg":"Luganda","ak":"Akan","ee":"Ewe","tw":"Twi",
"hi":"Hintçe","bn":"Bengalce","ta":"Tamilce","te":"Teluguca","mr":"Marathi",
"gu":"Guceratça","pa":"Pencapça","ur":"Urduca","ne":"Nepalce","si":"Sinhalece",
"my":"Burmaca","km":"Khmerce","lo":"Laoca","th":"Tayca","vi":"Vietnamca",
"id":"Endonezce","ms":"Malayca","tl":"Filipince","jv":"Cavaca","su":"Sudanca",
"fa":"Farsça","ps":"Peştuca","ku":"Kürtçe","yi":"Yidişçe","he":"İbranice",
"ca":"Katalanca","eu":"Baskça","gl":"Galiçyaca","ast":"Asturyaca","oc":"Oksitanca",
"co":"Korsikaca","sc":"Sardunyaca","rm":"Romanşça","mt":"Maltaca","lb":"Lüksemburgca",
"fy":"Frizce","ga":"İrlandaca","cy":"Galce","gd":"İskoç Galcesi","kw":"Kernevekçe",
"br":"Bretonca","eo":"Esperanto","ia":"Interlingua","io":"Ido","vo":"Volapükçe",
"la":"Latince","haw":"Hawaii dili","mi":"Maori","sm":"Samoaca","to":"Tongaca",
"fj":"Fijice","ht":"Haitice","pap":"Papiamento",
"ceb":"Sebuanoca","ilo":"Ilokoca","war":"Visaya","hmn":"Hmongca",
# ek diller (Google Translate genisletilmis liste)
"as":"Assamca","ay":"Aymara","bm":"Bambara","bho":"Bhojpuri",
"doi":"Dogri","fo":"Faroece","gn":"Guarani","kri":"Krio",
"kmr":"Kürmançi","lij":"Liguryaca","mai":"Maithili",
"mni":"Manipuri","nso":"Kuzey Sotho","pag":"Pangasinanca",
"rn":"Rundi","sa":"Sanskritçe","sat":"Santali","scn":"Sicilyaca",
"ss":"Swati","tet":"Tetumca","ts":"Tsonga","tzm":"Berberi",
"wo":"Volozca","crs":"Seyşelce","raj":"Rajasthani","awa":"Awadhi",
"mag":"Magahi","hne":"Chhattisgarhi","gom":"Konkani","sck":"Sadri",
"brx":"Bodo","new":"Nepal Bhasa","tcy":"Tulu","gvr":"Gurung",
"dty":"Dotyeli","npi":"Nepalce (yeni)","kfb":"Karfuri","xnr":"Kangri",
}

def dilleri_listele():
    """[(kod, ad)] listesi, ada gore sirali"""
    return sorted(DILLER.items(), key=lambda x: x[1])

def _google_cevir(metin, hedef, kaynak="auto"):
    """Google Translate ucretsiz gtx endpoint.
    Donus: (ceviri_metni, algilanan_kaynak_kodu)"""
    url = ("https://translate.googleapis.com/translate_a/single"
           f"?client=gtx&sl={kaynak}&tl={hedef}&dt=t&q={urllib.parse.quote(metin)}")
    r = requests.get(url, headers=UA, timeout=20)
    r.raise_for_status()
    veri = r.json()
    # veri[0] = [[parca, ...], ...]
    parcalar = []
    for seg in veri[0]:
        if seg and seg[0]:
            parcalar.append(seg[0])
    algilanan = veri[2] if len(veri) > 2 and isinstance(veri[2], str) else kaynak
    return "".join(parcalar), algilanan

def _mymemory_cevir(metin, hedef, kaynak="en"):
    """MyMemory yedek ceviri."""
    if kaynak == "auto": kaynak = "en"
    url = ("https://api.mymemory.translated.net/get"
           f"?q={urllib.parse.quote(metin)}&langpair={kaynak}|{hedef}")
    r = requests.get(url, headers=UA, timeout=20)
    r.raise_for_status()
    veri = r.json()
    return veri["responseData"]["translatedText"]

def cevir(metin, hedef, kaynak="auto"):
    """Metni hedef dile cevirir. Donus: {sonuc, kaynak_dil, motor}"""
    metin = (metin or "").strip()
    if not metin:
        return {"sonuc": "", "kaynak_dil": kaynak, "motor": "yok"}
    if hedef == kaynak or (kaynak != "auto" and hedef == kaynak):
        return {"sonuc": metin, "kaynak_dil": kaynak, "motor": "ayni"}
    # uzun metinleri 4500 karakterlik parcalara bol (gtx siniri)
    parcalar = [metin[i:i+4000] for i in range(0, len(metin), 4000)] or [metin]
    sonuclar = []
    motor = ""
    algilanan = kaynak
    for p in parcalar:
        try:
            s, alg = _google_cevir(p, hedef, kaynak if kaynak != "auto" else "auto")
            sonuclar.append(s); motor = "google"
            if alg and alg != "auto": algilanan = alg
        except Exception:
            try:
                s = _mymemory_cevir(p, hedef, kaynak)
                sonuclar.append(s); motor = "mymemory"
            except Exception as e:
                sonuclar.append(p)
                motor = motor or f"hata:{str(e)[:60]}"
    return {"sonuc": "".join(sonuclar), "kaynak_dil": algilanan, "motor": motor}
