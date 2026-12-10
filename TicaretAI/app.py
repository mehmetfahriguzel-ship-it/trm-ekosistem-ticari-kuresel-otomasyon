# -*- coding: utf-8 -*-
"""
TicaretAI - AI Destekli Musteri/Satici Avcisi Paneli
TradeCalculus mantigi: firma bul -> AI skorla -> kontak kesfet ->
cok dilli e-posta uret -> gonder/takip -> CRM.
"""
import os, sys, json, csv, io, re
from datetime import datetime
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import veritabani as db
import skor_motoru as sk
import email_motoru as em
import musteri_avcisi as avci
import kaynak_toplayici as kt
import cevirici as cv
import ayarlar as ay
import sozlesme_motoru as sm
import tam_otomasyon as oto

BASE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=BASE, static_url_path="")
CORS(app)

@app.route("/")
def panel():
    return send_file(os.path.join(BASE, "Ticaret_AI_panel.html"))

# ── istatistik / durum ──
@app.route("/api/durum")
def api_durum():
    return jsonify({"saat": datetime.now().strftime("%H:%M:%S"),
                    "avci": avci.durum()})

@app.route("/api/istatistik")
def api_istatistik():
    return jsonify(db.istatistik())

# ── firmalar ──
@app.route("/api/firma/ekle", methods=["POST"])
def api_firma_ekle():
    g = request.json or {}
    if not (g.get("ad") or g.get("firma")):
        return jsonify({"hata": "Firma adi gerekli"}), 400
    fid = db.firma_ekle(**{k: g.get(k, "") for k in
        ("ad","ulke","sehir","sektor","urunler","web","telefon","kaynak","notlar","rol")})
    return jsonify({"basarili": True, "id": fid})

@app.route("/api/firma/listele")
def api_firma_listele():
    return jsonify(db.firma_listele(
        ulke=request.args.get("ulke",""), sektor=request.args.get("sektor",""),
        durum=request.args.get("durum",""), ara=request.args.get("ara",""),
        rol=request.args.get("rol",""),
        limit=int(request.args.get("limit",500))))

@app.route("/api/firma/sil", methods=["POST"])
def api_firma_sil():
    db.firma_sil(int((request.json or {}).get("id",0)))
    return jsonify({"basarili": True})

@app.route("/api/firma/skorla", methods=["POST"])
def api_firma_skorla():
    g = request.json or {}
    kid = int(g.get("kampanya_id",0))
    k = db.kampanya_getir(kid) or {"urun":"","hedef_ulke":"","hedef_sektor":""}
    fid = int(g.get("id",0))
    f = db.firma_getir(fid)
    if not f: return jsonify({"hata":"yok"}),404
    skor, acik = sk.skorla(f, k)
    db.firma_guncelle(fid, skor=skor)
    return jsonify({"skor": skor, "aciklama": acik})

@app.route("/api/firma/toplu_ekle", methods=["POST"])
def api_firma_toplu():
    """JSON liste veya CSV yukleme: [{'ad':..,'ulke':..,...}]"""
    if request.files.get("dosya"):
        icerik = request.files["dosya"].read().decode("utf-8-sig", "replace")
        uz = request.files["dosya"].filename.lower()
        if uz.endswith(".csv"):
            reader = csv.DictReader(io.StringIO(icerik))
            satirlar = [dict(r) for r in reader]
        else:
            satirlar = json.loads(icerik)
    else:
        g = request.json or {}
        satirlar = g.get("firmalar") or g.get("satirlar") or []
    if not isinstance(satirlar, list) or not satirlar:
        return jsonify({"hata": "Firma listesi bos"}), 400
    ids = db.toplu_ekle_satirlar(satirlar[:5000])
    return jsonify({"basarili": True, "eklenen": len(ids)})

# ── kampanyalar ──
@app.route("/api/kampanya/olustur", methods=["POST"])
def api_kampanya_olustur():
    g = request.json or {}
    ad = g.get("ad") or f"Kampanya {datetime.now():%d.%m %H:%M}"
    kid = db.kampanya_olustur(ad, urun=g.get("urun",""),
        hedef_ulke=g.get("hedef_ulke",""), hedef_sektor=g.get("hedef_sektor",""),
        hedef_skor=float(g.get("hedef_skor",50)), yon=g.get("yon",""))
    return jsonify({"basarili": True, "id": kid})

@app.route("/api/kampanya/listele")
def api_kampanya_listele():
    return jsonify(db.kampanya_listele())

@app.route("/api/kampanya/calistir", methods=["POST"])
def api_kampanya_calistir():
    g = request.json or {}
    ok, msg = avci.baslat(int(g.get("id",0)),
                          gonder=bool(g.get("gonder", False)),
                          gonderen=g.get("gonderen",""))
    return jsonify({"basladi": ok, "mesaj": msg})

@app.route("/api/kampanya/durdur", methods=["POST"])
def api_kampanya_durdur():
    return jsonify({"durdu": avci.durdur()})

@app.route("/api/kampanya/takip", methods=["POST"])
def api_kampanya_takip():
    g = request.json or {}
    n = avci.takip_planla(kampanya_id=g.get("id") or None,
                          gun=g.get("gun") or 3)
    return jsonify({"basarili": True, "uretilen_takip": n})

# ── kontaklar ──
@app.route("/api/kontak/ekle", methods=["POST"])
def api_kontak_ekle():
    g = request.json or {}
    kid = db.kontak_ekle(int(g.get("firma_id",0)), ad=g.get("ad",""),
        unvan=g.get("unvan",""), email=g.get("email",""),
        telefon=g.get("telefon",""), kaynak=g.get("kaynak","manuel"))
    return jsonify({"basarili": True, "id": kid})

@app.route("/api/kontak/listele")
def api_kontak_listele():
    fid = request.args.get("firma_id")
    return jsonify(db.kontaklar(int(fid) if fid else None))

@app.route("/api/kontak/tahmin", methods=["POST"])
def api_kontak_tahmin():
    g = request.json or {}
    f = db.firma_getir(int(g.get("firma_id",0)))
    if not f: return jsonify({"hata":"yok"}),404
    kid = int(g.get("kontak_id",0)) or None
    kont = None
    if kid:
        for k in db.kontaklar(f["id"]):
            if k["id"] == kid: kont = k
    tahminler = sk.email_tahminleri(f, kont, limit=8)
    return jsonify({"tahminler": tahminler})

# ── taslaklar / e-posta ──
@app.route("/api/taslak/uret", methods=["POST"])
def api_taslak_uret():
    """Tek firma icin e-posta taslagi uret (onizleme)"""
    g = request.json or {}
    f = db.firma_getir(int(g.get("firma_id",0)))
    if not f: return jsonify({"hata":"firma yok"}),404
    kid = int(g.get("kampanya_id",0))
    k = db.kampanya_getir(kid) or {}
    konu, icerik = em.email_uret(f, k.get("urun",""), g.get("gonderen","Sirketimiz"),
                                 dil=g.get("dil") or None, asama=g.get("asama","ilk"),
                                 yon=k.get("yon") or "")
    return jsonify({"konu": konu, "icerik": icerik, "dil": sk.firma_dili(f)})

@app.route("/api/taslak/listele")
def api_taslak_listele():
    return jsonify(db.taslak_listele(durum=request.args.get("durum","")))

@app.route("/api/taslak/gonder", methods=["POST"])
def api_taslak_gonder():
    g = request.json or {}
    t = db.taslak_getir(int(g.get("id",0)))
    if not t: return jsonify({"hata":"taslak yok"}),404
    # aliciyi bul
    c = db.baglan()
    k = c.execute("SELECT email FROM kontaklar WHERE id=?", (t["kontak_id"],)).fetchone()
    c.close()
    alici = (k["email"] if k else "") or g.get("alici","")
    if not alici:
        return jsonify({"hata": "Alici e-posta yok"}), 400
    ok, msg = em.email_gonder(alici, t["konu"], t["icerik"])
    if ok:
        db.taslak_guncelle(t["id"], durum="gonderildi")
        db.aktivite_ekle(t["firma_id"], t["kampanya_id"], "gonderildi",
                         f"{alici} -> {t['konu'][:60]}")
    return jsonify({"gonderildi": ok, "mesaj": msg})

@app.route("/api/taslak/yanit", methods=["POST"])
def api_taslak_yanit():
    t = db.taslak_getir(int((request.json or {}).get("id",0)))
    if not t: return jsonify({"hata":"yok"}),404
    db.taslak_guncelle(t["id"], durum="yanit")
    db.firma_guncelle(t["firma_id"], durum="ilgi")
    db.aktivite_ekle(t["firma_id"], t["kampanya_id"], "yanit",
                     "Musteri e-posta ile yanit verdi")
    return jsonify({"basarili": True})

# ── CRM / aktiviteler ──
@app.route("/api/aktivite/listele")
def api_aktivite():
    return jsonify(db.aktiviteler(
        firma_id=request.args.get("firma_id") or None,
        kampanya_id=request.args.get("kampanya_id") or None))

@app.route("/api/firma/durum", methods=["POST"])
def api_firma_durum():
    g = request.json or {}
    db.firma_guncelle(int(g.get("id",0)), durum=g.get("durum","yeni"))
    return jsonify({"basarili": True})

# ── web kaynak toplama ──
@app.route("/api/kaynak/ara", methods=["POST"])
def api_kaynak_ara():
    """Web aramasi ile firma topla.
    {sorgu:"pamuklu kumas Almanya", ulke:"", sektor:"", limit:10}
    veya {urun:"pamuklu kumas", ulke:"Almanya", otomatik:true} -> coklu sorgu"""
    g = request.json or {}
    limit = min(int(g.get("limit", 10)), 25)
    rol = g.get("rol", "")
    if g.get("otomatik") and g.get("urun"):
        toplam = {"bulunan":0,"eklenen":0,"atlanan":0,"firmalar":[],"sorgular":[]}
        for s in kt.sektor_sorgulari(g["urun"], g.get("ulke",""), rol=rol):
            r = kt.topla(s, ulke=g.get("ulke",""), sektor=g.get("sektor",""),
                         limit=limit, rol=rol)
            toplam["bulunan"] += r["bulunan"]; toplam["eklenen"] += r["eklenen"]
            toplam["atlanan"] += r["atlanan"]; toplam["firmalar"] += r["firmalar"]
            toplam["sorgular"].append(s)
            if toplam["eklenen"] >= limit: break
        return jsonify(toplam)
    sorgu = (g.get("sorgu") or "").strip()
    if not sorgu:
        return jsonify({"hata": "sorgu veya urun gerekli"}), 400
    r = kt.topla(sorgu, ulke=g.get("ulke",""), sektor=g.get("sektor",""),
                 limit=limit, rol=rol)
    r["sorgular"] = [sorgu]
    return jsonify(r)

# ── ayarlar / SMTP ──
@app.route("/api/ayar")
def api_ayar():
    a = ay.yukle()
    a["smtp_pass"] = "***" if a.get("smtp_pass") else ""   # sifreyi gosterme
    a["smtp_kurulu"] = bool(ay.deger("smtp_host") and ay.deger("smtp_user"))
    return jsonify(a)

@app.route("/api/ayar", methods=["POST"])
def api_ayar_kaydet():
    g = request.json or {}
    # sifre "***" gelirse mevcut sifreyi koru
    if g.get("smtp_pass") == "***":
        g.pop("smtp_pass", None)
    ay.kaydet(g)
    return jsonify({"basarili": True})

@app.route("/api/smtp/test", methods=["POST"])
def api_smtp_test():
    """Test maili gonderir {alici} - ayarlarin calistigini dogrular."""
    g = request.json or {}
    alici = g.get("alici", "")
    if not alici:
        return jsonify({"hata": "alici e-posta gerekli"}), 400
    if not ay.deger("smtp_host") or not ay.deger("smtp_user"):
        return jsonify({"gonderildi": False,
                        "mesaj": "SMTP ayarlanmamis - once Ayarlar'dan kaydet"})
    ok, msg = em.email_gonder(alici,
        "TicaretAI SMTP Test",
        "Bu bir TicaretAI test e-postasidir. SMTP ayarlariniz calisiyor.")
    return jsonify({"gonderildi": ok, "mesaj": msg})

# ── ceviri (130+ dil) ──
@app.route("/api/ceviri/diller")
def api_ceviri_diller():
    return jsonify(cv.dilleri_listele())

@app.route("/api/ceviri/cevir", methods=["POST"])
def api_ceviri_cevir():
    g = request.json or {}
    r = cv.cevir(g.get("metin",""), g.get("hedef","en"),
                 g.get("kaynak","auto"))
    return jsonify(r)

@app.route("/api/taslak/cevir", methods=["POST"])
def api_taslak_cevir():
    """Taslagi baska dile cevirip YENI taslak olarak kaydeder."""
    g = request.json or {}
    t = db.taslak_getir(int(g.get("id",0)))
    if not t: return jsonify({"hata":"taslak yok"}),404
    hedef = g.get("dil","en")
    konu = cv.cevir(t["konu"], hedef, "auto")["sonuc"]
    icerik = cv.cevir(t["icerik"], hedef, "auto")["sonuc"]
    tid = db.taslak_ekle(t["firma_id"], t["kampanya_id"], t["kontak_id"],
                         hedef, konu, icerik, t.get("asama","ilk"))
    db.aktivite_ekle(t["firma_id"], t["kampanya_id"], "ceviri",
                     f"Taslak #{t['id']} -> {hedef} diline cevrildi (yeni taslak #{tid})")
    return jsonify({"basarili": True, "yeni_id": tid,
                    "konu": konu, "icerik": icerik[:300]})

# ── tedarikci <-> perakende eslestirme ──
@app.route("/api/eslestir")
def api_eslestir():
    """Urun icin iki grubu eslestirir: tedarikciler vs perakendeciler.
    ?urun=pamuklu+kumas&limit=50"""
    urun = (request.args.get("urun") or "").lower()
    limit = min(int(request.args.get("limit", 50)), 200)
    if not urun:
        return jsonify({"hata": "urun gerekli"}), 400
    firmalar = db.firma_listele(limit=5000)
    tedarikciler, perakendeciler, diger = [], [], []
    for f in firmalar:
        metin = " ".join(str(f.get(k,"")) for k in
                         ("ad","sektor","urunler","notlar","web")).lower()
        # urunle ilgili mi?
        urun_kelimeler = [k.strip() for k in re.split(r"[,;|/]", urun) if k.strip()]
        if not any(uk in metin for uk in urun_kelimeler):
            continue
        rol = sk.rol_tahmin(f)
        kayit = {"id":f["id"],"ad":f["ad"],"ulke":f["ulke"],"web":f["web"],
                 "skor":f["skor"],"rol":rol}
        if rol == "tedarikci": tedarikciler.append(kayit)
        elif rol == "perakende": perakendeciler.append(kayit)
        else: diger.append(kayit)
        if len(tedarikciler)+len(perakendeciler)+len(diger) >= limit: break
    return jsonify({"urun":urun,
                    "tedarikciler":tedarikciler[:limit],
                    "perakendeciler":perakendeciler[:limit],
                    "belirsiz":diger[:limit],
                    "ozet":{"tedarikci":len(tedarikciler),
                           "perakende":len(perakendeciler),
                           "belirsiz":len(diger)}})

# ── ornek veri (demo) ──
@app.route("/api/ornek_veri", methods=["POST"])
def api_ornek():
    """Demo icin ornek firma seti yukler (test amacli)."""
    ornekler = [
        {"ad":"Müller Textil GmbH","ulke":"Almanya","sehir":"Münster","sektor":"tekstil",
         "urunler":"pamuklu kumaş, triko üretici","web":"mueller-textil.de","telefon":"+49 251 000","rol":"tedarikci"},
        {"ad":"TexFrance SAS","ulke":"Fransa","sehir":"Lyon","sektor":"tekstil",
         "urunler":"textile wholesaler","web":"texfrance.fr","telefon":"+33 4 00 00","rol":"tedarikci"},
        {"ad":"Istanbul Tekstil A.Ş.","ulke":"Türkiye","sehir":"İstanbul","sektor":"tekstil",
         "urunler":"tekstil ihracatçı","web":"istanbultekstil.com.tr","telefon":"+90 212 000","rol":"tedarikci"},
        {"ad":"Acme Foods Inc","ulke":"ABD","sehir":"Chicago","sektor":"gıda",
         "urunler":"food processing, grocery store","web":"acmefoods.com","telefon":"+1 312 000","rol":"perakende"},
        {"ad":"Nordic Furniture Store","ulke":"Finlandiya","sehir":"Helsinki","sektor":"mobilya",
         "urunler":"mobilya perakende satış","web":"nordicfurniture.fi","telefon":"+358 9 000","rol":"perakende"},
        {"ad":"Polski Chem Sp. z o.o.","ulke":"Polonya","sehir":"Warszawa","sektor":"kimya",
         "urunler":"chemicals manufacturer","web":"polskichem.pl","telefon":"+48 22 000","rol":"tedarikci"},
        {"ad":"Bella Moda Store","ulke":"İtalya","sehir":"Milan","sektor":"tekstil",
         "urunler":"fashion retail, mağaza","web":"bellamoda.it","telefon":"+39 02 000","rol":"perakende"},
        {"ad":"Importadora Sur SAS","ulke":"Kolombiya","sehir":"Bogotá","sektor":"ithalat",
         "urunler":"import, wholesale distributor","web":"importadorasur.com.co","telefon":"+57 1 000","rol":"tedarikci"},
        {"ad":"Dubai Trading LLC","ulke":"BAE","sehir":"Dubai","sektor":"ticaret",
         "urunler":"trading, import export","web":"dubaitrading.ae","telefon":"+971 4 000","rol":"tedarikci"},
        {"ad":"Mekanik Sanayi A.Ş.","ulke":"Türkiye","sehir":"Kocaeli","sektor":"makine",
         "urunler":"makine imalatçı","web":"mekanik.com.tr","telefon":"+90 262 000","rol":"tedarikci"},
        {"ad":"EvDekorasyon Market","ulke":"Türkiye","sehir":"İzmir","sektor":"ev",
         "urunler":"perakende ev ürünleri mağazası","web":"evdekorasyon.com.tr","telefon":"+90 232 000","rol":"perakende"},
        {"ad":"TextilGross GmbH","ulke":"Avusturya","sehir":"Wien","sektor":"tekstil",
         "urunler":"textile wholesaler, toptan kumaş","web":"textilgross.at","telefon":"+43 1 000","rol":"tedarikci"},
        {"ad":"ModeShop Online","ulke":"Hollanda","sehir":"Amsterdam","sektor":"tekstil",
         "urunler":"online fashion store, e-ticaret","web":"modeshop.nl","telefon":"+31 20 000","rol":"perakende"},
    ]
    ids = db.toplu_ekle_satirlar(ornekler)
    return jsonify({"basarili": True, "eklenen": len(ids)})

# ── disari aktarma ──
@app.route("/api/firma/disa_aktar")
def api_disa_aktar():
    """Firmalari CSV olarak indir"""
    firmalar = db.firma_listele(limit=10000)
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(["id","ad","ulke","sehir","sektor","urunler","web","telefon","skor","durum"])
    for f in firmalar:
        w.writerow([f["id"],f["ad"],f["ulke"],f["sehir"],f["sektor"],f["urunler"],
                    f["web"],f["telefon"],f["skor"],f["durum"]])
    out.seek(0)
    return send_file(io.BytesIO(out.getvalue().encode("utf-8-sig")),
                     mimetype="text/csv", as_attachment=True,
                     download_name="firmalar.csv")

# ── TAM OTOMASYON (tek tıkla pipeline) ──
@app.route("/api/otomasyon/baslat", methods=["POST"])
def api_otomasyon_baslat():
    g = request.json or {}
    urun = (g.get("urun") or "").strip()
    if not urun:
        return jsonify({"hata": "Ürün gerekli"}), 400
    ok, msg, oid = oto.baslat(
        urun=urun, ulke=g.get("ulke", ""), sektor=g.get("sektor", ""),
        limit=int(g.get("limit", 8) or 8), komisyon=float(g.get("komisyon", 10) or 10),
        yonler=g.get("yonler") or ["tedarikci", "perakende"],
        gonder=bool(g.get("gonder", False)), gonderen=g.get("gonderen", ""))
    return jsonify({"basladi": ok, "mesaj": msg, "id": oid})

@app.route("/api/otomasyon/durum")
def api_otomasyon_durum():
    oid = request.args.get("id")
    if oid:
        return jsonify(db.otomasyon_getir(int(oid)) or {"hata": "yok"})
    return jsonify(db.otomasyon_listele())

@app.route("/api/otomasyon/durdur", methods=["POST"])
def api_otomasyon_durdur():
    oid = (request.json or {}).get("id")
    return jsonify({"durdu": oto.durdur(int(oid) if oid else None)})

# ── SÖZLEŞMELER ──
@app.route("/api/sozlesme/listele")
def api_sozlesme_listele():
    return jsonify(db.sozlesme_listele(
        durum=request.args.get("durum", ""),
        firma_id=int(request.args.get("firma_id", 0)) or None))

@app.route("/api/sozlesme/uret", methods=["POST"])
def api_sozlesme_uret():
    g = request.json or {}
    f = db.firma_getir(int(g.get("firma_id", 0)))
    if not f:
        return jsonify({"hata": "firma yok"}), 404
    urun = g.get("urun", "")
    komisyon = float(g.get("komisyon", 10) or 10)
    yon = g.get("yon") or f.get("rol") or "perakende"
    icerik = sm.sozlesme_uret(f, urun=urun, komisyon=komisyon,
                              alici=g.get("alici", ""), satici=g.get("satici", ""),
                              dil=g.get("dil"), yon=yon)
    sid = db.sozlesme_ekle(f["id"], urun=urun, komisyon=komisyon,
                           dil=sk.firma_dili(f), yon=yon,
                           konu=f"{urun or 'Ürün'} — Komisyon Sözleşmesi",
                           icerik=icerik)
    db.firma_pipeline_guncelle(f["id"], "sozlesme")
    db.aktivite_ekle(f["id"], None, "sozlesme_taslak",
                     f"Sözleşme taslağı #{sid} (%{komisyon})")
    return jsonify({"basarili": True, "id": sid, "icerik": icerik,
                    "dil": sk.firma_dili(f)})

@app.route("/api/sozlesme/durum", methods=["POST"])
def api_sozlesme_durum():
    g = request.json or {}
    sid = int(g.get("id", 0))
    durum = g.get("durum", "")
    if durum not in ("taslak", "gonderildi", "onaylandi", "reddedildi",
                     "aktif", "tamamlandi"):
        return jsonify({"hata": "geçersiz durum"}), 400
    db.sozlesme_guncelle(sid, durum=durum)
    s = db.sozlesme_getir(sid)
    if s:
        # pipeline yansıt
        pmap = {"onaylandi": "sozlesme", "aktif": "satis", "tamamlandi": "komisyon",
                "reddedildi": "ulasilan"}
        if durum in pmap:
            db.firma_pipeline_guncelle(s["firma_id"], pmap[durum])
        db.aktivite_ekle(s["firma_id"], None, "sozlesme_" + durum,
                         f"Sözleşme #{sid} → {durum}")
    return jsonify({"basarili": True})

@app.route("/api/sozlesme/indir")
def api_sozlesme_indir():
    s = db.sozlesme_getir(int(request.args.get("id", 0)))
    if not s:
        return jsonify({"hata": "yok"}), 404
    return send_file(io.BytesIO(s["icerik"].encode("utf-8")),
                     mimetype="text/plain", as_attachment=True,
                     download_name=f"sozlesme_{s['id']}_{s['urun'][:20]}.txt")

@app.route("/api/pipeline/ozet")
def api_pipeline_ozet():
    """Firma pipeline aşamalarına göre sayım."""
    c = db.baglan()
    rows = c.execute(
        "SELECT COALESCE(NULLIF(pipeline,''),'bekliyor') AS asama, COUNT(*) n "
        "FROM firmalar GROUP BY asama").fetchall()
    c.close()
    return jsonify({r["asama"]: r["n"] for r in rows})

@app.route("/api/firma/pipeline", methods=["POST"])
def api_firma_pipeline():
    g = request.json or {}
    fid = int(g.get("id", 0))
    asama = g.get("asama", "")
    if asama and asama not in oto.PIPELINE_ASAMALAR + ["bekliyor"]:
        return jsonify({"hata": "geçersiz aşama"}), 400
    db.firma_pipeline_guncelle(fid, asama)
    return jsonify({"basarili": True})


# ── panel arsivleme / kalici sifirlama ──
PANEL_TABLOLAR = {
    "firma":     ("firmalar",    "firma"),
    "taslak":    ("taslaklar",   "taslak"),
    "sozlesme":  ("sozlesmeler", "sozlesme"),
    "aktivite":  ("aktiviteler", "aktivite"),
    "kampanya":  ("kampanyalar", "kampanya"),
    "kontak":    ("kontaklar",   "kontak"),
    "otomasyon": ("otomasyon",   "otomasyon"),
}

def _panel_kayitlari(hedef):
    tablo, _ = PANEL_TABLOLAR[hedef]
    c = db.baglan()
    rows = [dict(r) for r in c.execute("SELECT * FROM " + tablo).fetchall()]
    c.close()
    return rows

@app.route("/api/panel_arsivle", methods=["POST"])
def api_panel_arsivle():
    """Paneldeki kayitlari JSON dosyasina arsivler (DB'ye dokunmaz)."""
    g = request.json or {}
    hedef = g.get("hedef", "")
    if hedef not in PANEL_TABLOLAR:
        return jsonify({"hata": "Gecersiz panel"}), 400
    rows = _panel_kayitlari(hedef)
    arsiv_dizin = os.path.join(BASE, "arsiv")
    os.makedirs(arsiv_dizin, exist_ok=True)
    simdi = datetime.now()
    ad = hedef + "_" + simdi.strftime("%Y%m%d_%H%M%S") + ".json"
    yol = os.path.join(arsiv_dizin, ad)
    icerik = {"panel": hedef, "kayit_sayisi": len(rows),
              "arsiv_tarihi": simdi.strftime("%Y-%m-%d %H:%M:%S"),
              "kayitlar": rows}
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(icerik, f, ensure_ascii=False, indent=2)
    return jsonify({"basarili": True, "dosya": "arsiv/" + ad,
                    "kayit": len(rows)})

@app.route("/api/panel_sifirla", methods=["POST"])
def api_panel_sifirla():
    """Paneldeki TUM kayitlari DB'den KALICI olarak siler."""
    g = request.json or {}
    hedef = g.get("hedef", "")
    if hedef not in PANEL_TABLOLAR:
        return jsonify({"hata": "Gecersiz panel"}), 400
    tablo, _ = PANEL_TABLOLAR[hedef]
    c = db.baglan()
    n = c.execute("SELECT COUNT(*) FROM " + tablo).fetchone()[0]
    c.execute("DELETE FROM " + tablo)
    c.commit(); c.close()
    return jsonify({"basarili": True, "silinen": n})

if __name__ == "__main__":
    print("="*60)
    print("TicaretAI - AI Musteri Avcisi")
    print("http://localhost:5002")
    print("="*60)
    app.run(host="127.0.0.1", port=5002, threaded=True)
