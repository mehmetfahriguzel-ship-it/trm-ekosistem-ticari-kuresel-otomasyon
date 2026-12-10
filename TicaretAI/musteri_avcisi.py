# -*- coding: utf-8 -*-
"""
Müşteri Avcısı - kampanya motoru.
Akış: kampanya oluştur -> firmaları skorla -> eşik üstü olanlara
kontak bul -> e-posta taslağı üret -> (opsiyonel) gönder -> takip planı.
"""
import os, json, time, threading
from datetime import datetime, timedelta
import veritabani as db
import skor_motoru as sk
import email_motoru as em
import ayarlar

KILIT = threading.Lock()
DURUM = {"aktif": False, "hata": None, "mesaj": "", "kampanya": None, "log": []}

def _log(m):
    with KILIT:
        DURUM["log"].append(f"[{datetime.now():%H:%M:%S}] {m}")
        print(m)
    if len(DURUM["log"]) > 300:
        DURUM["log"] = DURUM["log"][-300:]

def durum():
    return {"aktif": DURUM["aktif"], "hata": DURUM["hata"], "mesaj": DURUM["mesaj"],
            "kampanya": DURUM["kampanya"], "log": DURUM["log"][-30:]}

def kampanya_calistir(kampanya_id, gonder=True, max_firma=200, gonderen=""):
    """Kampanyayi calistirir: skorla -> kontak -> taslak -> gonder."""
    k = db.kampanya_getir(kampanya_id)
    if not k:
        _log("Kampanya bulunamadi"); return
    DURUM.update({"aktif": True, "hata": None, "kampanya": k["ad"], "mesaj": "calisiyor"})
    db.kampanya_guncelle(kampanya_id, durum="calisiyor")
    _log(f"Kampanya basladi: {k['ad']} | urun={k['urun']} ulke={k['hedef_ulke']}")
    try:
        firmalar = db.firma_listele(limit=max_firma)
        esik = float(k.get("hedef_skor") or 50)
        uygun = 0; atlanan = 0
        for i, f in enumerate(firmalar):
            if not DURUM["aktif"]:
                _log("⏹️ Durduruldu"); break
            skor, acik = sk.skorla(f, k)
            if skor < esik:
                atlanan += 1
                continue
            uygun += 1
            db.firma_guncelle(f["id"], skor=skor)
            # kontak bul/uret
            kontaklar = db.kontaklar(f["id"])
            if not kontaklar:
                tahminler = sk.email_tahminleri(f, limit=3)
                for j, ep in enumerate(tahminler):
                    db.kontak_ekle(f["id"], ad="", unvan="Yetkili",
                                   email=ep, kaynak="tahmini" if j == 0 else "tahmini_yedek")
                kontaklar = db.kontaklar(f["id"])
            kid = kontaklar[0]["id"] if kontaklar else None
            email_ad = kontaklar[0]["email"] if kontaklar and kontaklar[0].get("email") else ""
            # e-posta uret
            konu, icerik = em.email_uret(f, k.get("urun",""), gonderen or "Sirketimiz",
                                         asama="ilk", yon=k.get("yon") or "")
            tid = db.taslak_ekle(f["id"], kampanya_id, kid,
                                 sk.firma_dili(f), konu, icerik, "ilk")
            durum_taslak = "taslak"
            if gonder and email_ad:
                # gunluk limit kontrolu
                bugun = datetime.now().strftime("%Y-%m-%d")
                c = db.baglan()
                bugun_gonderilen = c.execute(
                    "SELECT COUNT(*) FROM taslaklar WHERE durum='gonderildi' "
                    "AND olusturma LIKE ?", (bugun + "%",)).fetchone()[0]
                c.close()
                limit = int(ayarlar.deger("gunluk_limit", "200") or 200)
                if bugun_gonderilen >= limit:
                    _log(f"   ⚠️ Gunluk limit doldu ({limit}) - gonderim duraklatildi")
                    db.kampanya_guncelle(kampanya_id, durum="limit")
                    DURUM["mesaj"] = "gunluk limit"
                    DURUM["aktif"] = False
                    return
                ok, msg = em.email_gonder(email_ad, konu, icerik)
                if ok:
                    db.taslak_guncelle(tid, durum="gonderildi")
                    db.aktivite_ekle(f["id"], kampanya_id, "gonderildi",
                                     f"{email_ad} -> {konu[:60]}")
                    durum_taslak = "gonderildi"
                    _log(f"   ✉️ Gönderildi: {f['ad']} <{email_ad}>")
                else:
                    db.taslak_guncelle(tid, durum="taslak")
                    _log(f"   ⚠️ Gönderilemedi ({msg[:50]}): {f['ad']}")
                # gonderim araligi (rate limit)
                try: time.sleep(float(ayarlar.deger("gonderim_araligi_sn", "3") or 3))
                except Exception: time.sleep(3)
            else:
                _log(f"   📝 Taslak: {f['ad']} (skor {skor})")
            time.sleep(0.3)
        ist = {"toplam_firma": len(firmalar), "uygun": uygun, "atlanan": atlanan,
               "tarih": datetime.now().strftime("%d.%m.%Y %H:%M")}
        db.kampanya_guncelle(kampanya_id, durum="tamamlandi",
                             istatistik=json.dumps(ist, ensure_ascii=False))
        _log(f"Kampanya bitti: {uygun} firma islendi, {atlanan} atlandi")
        DURUM["mesaj"] = "tamamlandi"
    except Exception as e:
        DURUM["hata"] = str(e); _log(f"HATA: {e}")
        db.kampanya_guncelle(kampanya_id, durum="hata")
    finally:
        DURUM["aktif"] = False

def baslat(kampanya_id, **kw):
    if DURUM["aktif"]:
        return False, "Zaten calisan kampanya var"
    threading.Thread(target=kampanya_calistir, args=(kampanya_id,),
                     kwargs=kw, daemon=True).start()
    return True, "baslatildi"

def durdur():
    DURUM["aktif"] = False
    return True

# ── Takip (follow-up) planlayici ──
def takip_planla(kampanya_id=None, gun=3):
    """'gonderildi' durumundaki ve 'gun' gunden eski taslaklar icin takip e-postasi uretir."""
    c = db.baglan()
    q = """SELECT t.*, f.ad AS firma_ad, f.ulke, f.sehir, f.web, f.sektor, f.urunler,
                  k.ad AS kontak_ad, k.email AS kontak_email
           FROM taslaklar t
           LEFT JOIN firmalar f ON f.id=t.firma_id
           LEFT JOIN kontaklar k ON k.id=t.kontak_id
           WHERE t.durum='gonderildi'"""
    par = []
    if kampanya_id:
        q += " AND t.kampanya_id=?"; par.append(kampanya_id)
    if gun and int(gun) > 0:
        sinir = (datetime.now() - timedelta(days=int(gun))).strftime("%Y-%m-%d %H:%M:%S")
        q += " AND t.olusturma <= ?"; par.append(sinir)
    rows = [dict(r) for r in c.execute(q, par).fetchall()]
    uretilen = 0
    gonderen = ayarlar.deger("smtp_ad", "") or "Sirketimiz"
    for r in rows:
        # ayni firma+asama2 taslak var mi kontrol
        var = c.execute(
            "SELECT COUNT(*) FROM taslaklar WHERE firma_id=? AND asama='takip1'",
            (r["firma_id"],)).fetchone()[0]
        if var: continue
        firma = {"ad": r["firma_ad"], "ulke": r["ulke"], "sehir": r["sehir"],
                 "web": r["web"], "sektor": r["sektor"], "urunler": r["urunler"]}
        kamp = db.kampanya_getir(r["kampanya_id"]) or {}
        konu, icerik = em.email_uret(firma, kamp.get("urun",""), gonderen,
                                     dil=r["dil"], asama="takip1")
        db.taslak_ekle(r["firma_id"], r["kampanya_id"], r["kontak_id"],
                       r["dil"], konu, icerik, "takip1")
        db.aktivite_ekle(r["firma_id"], r["kampanya_id"], "takip_planlandi",
                         f"Takip e-postasi hazir (taslak id olustu)")
        uretilen += 1
    return uretilen
