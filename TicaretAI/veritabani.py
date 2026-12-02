# -*- coding: utf-8 -*-
"""
TicaretAI - SQLite veritabani
Tablolar: firmalar, kontaklar, kampanyalar, aktiviteler, taslaklar
"""
import os, sqlite3, json
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "data", "ticaret.db")

SEMA = """
CREATE TABLE IF NOT EXISTS firmalar(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ad TEXT NOT NULL,
  ulke TEXT DEFAULT '',
  sehir TEXT DEFAULT '',
  sektor TEXT DEFAULT '',
  urunler TEXT DEFAULT '',
  web TEXT DEFAULT '',
  telefon TEXT DEFAULT '',
  kaynak TEXT DEFAULT 'manuel',
  notlar TEXT DEFAULT '',
  skor REAL DEFAULT 0,
  durum TEXT DEFAULT 'yeni',
  ekleme TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS kontaklar(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  firma_id INTEGER NOT NULL,
  ad TEXT DEFAULT '',
  unvan TEXT DEFAULT '',
  email TEXT DEFAULT '',
  telefon TEXT DEFAULT '',
  kaynak TEXT DEFAULT 'tahmini',
  FOREIGN KEY(firma_id) REFERENCES firmalar(id)
);
CREATE TABLE IF NOT EXISTS kampanyalar(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ad TEXT NOT NULL,
  urun TEXT DEFAULT '',
  hedef_ulke TEXT DEFAULT '',
  hedef_sektor TEXT DEFAULT '',
  hedef_skor REAL DEFAULT 50,
  durum TEXT DEFAULT 'bekliyor',
  olusturma TEXT DEFAULT '',
  istatistik TEXT DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS aktiviteler(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  firma_id INTEGER,
  kampanya_id INTEGER,
  tip TEXT DEFAULT 'not',
  tarih TEXT DEFAULT '',
  icerik TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS taslaklar(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  firma_id INTEGER,
  kampanya_id INTEGER,
  kontak_id INTEGER,
  dil TEXT DEFAULT 'en',
  konu TEXT DEFAULT '',
  icerik TEXT DEFAULT '',
  asama TEXT DEFAULT 'ilk',   -- ilk / takip1 / takip2
  durum TEXT DEFAULT 'taslak',-- taslak / gonderildi / yanit / iptal
  olusturma TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS sozlesmeler(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  firma_id INTEGER NOT NULL,
  urun TEXT DEFAULT '',
  komisyon REAL DEFAULT 10,
  dil TEXT DEFAULT 'tr',
  yon TEXT DEFAULT '',       -- tedarikci / perakende
  konu TEXT DEFAULT '',
  icerik TEXT DEFAULT '',
  durum TEXT DEFAULT 'taslak', -- taslak / gonderildi / onaylandi / reddedildi / aktif / tamamlandi
  olusturma TEXT DEFAULT '',
  guncelleme TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS otomasyon(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ad TEXT DEFAULT '',
  parametreler TEXT DEFAULT '{}',
  durum TEXT DEFAULT 'bekliyor', -- bekliyor / calisiyor / tamamlandi / hata / durdu
  asama TEXT DEFAULT '',
  log TEXT DEFAULT '[]',
  istatistik TEXT DEFAULT '{}',
  baslangic TEXT DEFAULT '',
  bitis TEXT DEFAULT ''
);
"""

def baglan():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.executescript(SEMA)
    _goc(c)
    return c

def _goc(c):
    """Eski veritabanlarina yeni kolonlari ekler (rol, yon)."""
    try:
        cols = [r[1] for r in c.execute("PRAGMA table_info(firmalar)")]
        if "rol" not in cols:
            c.execute("ALTER TABLE firmalar ADD COLUMN rol TEXT DEFAULT ''")
        cols = [r[1] for r in c.execute("PRAGMA table_info(kontaklar)")]
        kcols = [r[1] for r in c.execute("PRAGMA table_info(kampanyalar)")]
        if "yon" not in kcols:
            c.execute("ALTER TABLE kampanyalar ADD COLUMN yon TEXT DEFAULT ''")
        fcols = [r[1] for r in c.execute("PRAGMA table_info(firmalar)")]
        if "pipeline" not in fcols:
            c.execute("ALTER TABLE firmalar ADD COLUMN pipeline TEXT DEFAULT ''")
        c.commit()
    except Exception:
        pass

def simdi(): return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ── firmalar ──
def firma_ekle(ad, ulke="", sehir="", sektor="", urunler="", web="",
               telefon="", kaynak="manuel", notlar="", rol=""):
    c = baglan()
    cur = c.execute(
        "INSERT INTO firmalar(ad,ulke,sehir,sektor,urunler,web,telefon,kaynak,notlar,rol,ekleme)"
        " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (ad, ulke, sehir, sektor, urunler, web, telefon, kaynak, notlar, rol, simdi()))
    c.commit(); fid = cur.lastrowid; c.close()
    return fid

def firma_listele(ulke="", sektor="", durum="", ara="", rol="", limit=500):
    c = baglan()
    q = "SELECT * FROM firmalar WHERE 1=1"
    par = []
    if ulke:   q += " AND ulke=?";   par.append(ulke)
    if sektor: q += " AND sektor=?"; par.append(sektor)
    if durum:  q += " AND durum=?";  par.append(durum)
    if rol:    q += " AND rol=?";    par.append(rol)
    if ara:
        q += " AND (ad LIKE ? OR urunler LIKE ? OR sektor LIKE ?)"
        par += [f"%{ara}%"]*3
    q += " ORDER BY skor DESC, ekleme DESC LIMIT ?"
    par.append(limit)
    rows = [dict(r) for r in c.execute(q, par).fetchall()]
    c.close(); return rows

def firma_getir(fid):
    c = baglan(); r = c.execute("SELECT * FROM firmalar WHERE id=?", (fid,)).fetchone()
    c.close(); return dict(r) if r else None

def firma_guncelle(fid, **kw):
    c = baglan()
    alanlar = ",".join(f"{k}=?" for k in kw)
    c.execute(f"UPDATE firmalar SET {alanlar} WHERE id=?", (*kw.values(), fid))
    c.commit(); c.close()

def firma_sil(fid):
    c = baglan()
    c.execute("DELETE FROM kontaklar WHERE firma_id=?", (fid,))
    c.execute("DELETE FROM taslaklar WHERE firma_id=?", (fid,))
    c.execute("DELETE FROM aktiviteler WHERE firma_id=?", (fid,))
    c.execute("DELETE FROM firmalar WHERE id=?", (fid,))
    c.commit(); c.close()

# ── kontaklar ──
def kontak_ekle(firma_id, ad="", unvan="", email="", telefon="", kaynak="manuel"):
    c = baglan()
    cur = c.execute("INSERT INTO kontaklar(firma_id,ad,unvan,email,telefon,kaynak) VALUES(?,?,?,?,?,?)",
                    (firma_id, ad, unvan, email, telefon, kaynak))
    c.commit(); kid = cur.lastrowid; c.close(); return kid

def kontaklar(firma_id=None):
    c = baglan()
    if firma_id:
        rows = [dict(r) for r in c.execute("SELECT * FROM kontaklar WHERE firma_id=?", (firma_id,))]
    else:
        rows = [dict(r) for r in c.execute("SELECT * FROM kontaklar")]
    c.close(); return rows

# ── kampanyalar ──
def kampanya_olustur(ad, urun="", hedef_ulke="", hedef_sektor="", hedef_skor=50, yon=""):
    c = baglan()
    cur = c.execute("INSERT INTO kampanyalar(ad,urun,hedef_ulke,hedef_sektor,hedef_skor,yon,olusturma)"
                    " VALUES(?,?,?,?,?,?,?)", (ad, urun, hedef_ulke, hedef_sektor, hedef_skor, yon, simdi()))
    c.commit(); kid = cur.lastrowid; c.close(); return kid

def kampanya_listele():
    c = baglan()
    rows = [dict(r) for r in c.execute("SELECT * FROM kampanyalar ORDER BY id DESC")]
    c.close(); return rows

def kampanya_getir(kid):
    c = baglan(); r = c.execute("SELECT * FROM kampanyalar WHERE id=?", (kid,)).fetchone()
    c.close(); return dict(r) if r else None

def kampanya_guncelle(kid, **kw):
    c = baglan()
    alanlar = ",".join(f"{k}=?" for k in kw)
    c.execute(f"UPDATE kampanyalar SET {alanlar} WHERE id=?", (*kw.values(), kid))
    c.commit(); c.close()

# ── aktiviteler ──
def aktivite_ekle(firma_id=None, kampanya_id=None, tip="not", icerik=""):
    c = baglan()
    c.execute("INSERT INTO aktiviteler(firma_id,kampanya_id,tip,tarih,icerik) VALUES(?,?,?,?,?)",
              (firma_id, kampanya_id, tip, simdi(), icerik))
    c.commit(); c.close()

def aktiviteler(firma_id=None, kampanya_id=None, limit=100):
    c = baglan()
    q = "SELECT * FROM aktiviteler WHERE 1=1"; par = []
    if firma_id:    q += " AND firma_id=?";    par.append(firma_id)
    if kampanya_id: q += " AND kampanya_id=?"; par.append(kampanya_id)
    q += " ORDER BY id DESC LIMIT ?"; par.append(limit)
    rows = [dict(r) for r in c.execute(q, par).fetchall()]
    c.close(); return rows

# ── taslaklar ──
def taslak_ekle(firma_id, kampanya_id, kontak_id, dil, konu, icerik, asama="ilk"):
    c = baglan()
    cur = c.execute("INSERT INTO taslaklar(firma_id,kampanya_id,kontak_id,dil,konu,icerik,asama,olusturma)"
                    " VALUES(?,?,?,?,?,?,?,?)",
                    (firma_id, kampanya_id, kontak_id, dil, konu, icerik, asama, simdi()))
    c.commit(); tid = cur.lastrowid; c.close(); return tid

def taslak_listele(durum="", limit=200):
    c = baglan()
    q = "SELECT t.*, f.ad AS firma_ad, k.ad AS kontak_ad, k.email AS kontak_email " \
        "FROM taslaklar t LEFT JOIN firmalar f ON f.id=t.firma_id " \
        "LEFT JOIN kontaklar k ON k.id=t.kontak_id"
    par = []
    if durum: q += " WHERE t.durum=?"; par.append(durum)
    q += " ORDER BY t.id DESC LIMIT ?"; par.append(limit)
    rows = [dict(r) for r in c.execute(q, par).fetchall()]
    c.close(); return rows

def taslak_getir(tid):
    c = baglan(); r = c.execute("SELECT * FROM taslaklar WHERE id=?", (tid,)).fetchone()
    c.close(); return dict(r) if r else None

def taslak_guncelle(tid, **kw):
    c = baglan()
    alanlar = ",".join(f"{k}=?" for k in kw)
    c.execute(f"UPDATE taslaklar SET {alanlar} WHERE id=?", (*kw.values(), tid))
    c.commit(); c.close()

# ── istatistikler ──
def istatistik():
    c = baglan()
    def say(q, par=()): return c.execute(q, par).fetchone()[0]
    d = {
        "firma": say("SELECT COUNT(*) FROM firmalar"),
        "kontak": say("SELECT COUNT(*) FROM kontaklar"),
        "kampanya": say("SELECT COUNT(*) FROM kampanyalar"),
        "taslak": say("SELECT COUNT(*) FROM taslaklar"),
        "gonderilen": say("SELECT COUNT(*) FROM taslaklar WHERE durum='gonderildi'"),
        "yanit": say("SELECT COUNT(*) FROM taslaklar WHERE durum='yanit'"),
        "yuksek_skor": say("SELECT COUNT(*) FROM firmalar WHERE skor>=70"),
        "ulke_sayisi": say("SELECT COUNT(DISTINCT ulke) FROM firmalar WHERE ulke!=''"),
    }
    c.close(); return d

# ── CSV/Excel benzeri iceri aktarma (JSON satirlari) ──
def toplu_ekle_satirlar(satirlar):
    """satirlar: [{'ad':..,'ulke':..,'sektor':..,'web':..,'urunler':..,'telefon':..}]
    Ayni web sitesine sahip firma zaten varsa atlanir (dedupe)."""
    c = baglan()
    var_olanlar = {r[0] for r in c.execute("SELECT web FROM firmalar WHERE web!=''")}
    c.close()
    ids = []
    for s in satirlar:
        web = s.get("web") or s.get("website") or ""
        if web and web in var_olanlar:
            continue
        if web:
            var_olanlar.add(web)
        ids.append(firma_ekle(
            ad=s.get("ad") or s.get("firma") or s.get("company") or "?",
            ulke=s.get("ulke") or s.get("country") or "",
            sehir=s.get("sehir") or s.get("city") or "",
            sektor=s.get("sektor") or s.get("sector") or "",
            urunler=s.get("urunler") or s.get("products") or "",
            web=s.get("web") or s.get("website") or "",
            telefon=s.get("telefon") or s.get("phone") or "",
            kaynak=s.get("kaynak", "ice_aktarma"),
            rol=s.get("rol", "")))
    return ids

# ── sozlesmeler ──
def sozlesme_ekle(firma_id, urun="", komisyon=10, dil="tr", yon="",
                  konu="", icerik=""):
    c = baglan()
    cur = c.execute(
        "INSERT INTO sozlesmeler(firma_id,urun,komisyon,dil,yon,konu,icerik,olusturma,guncelleme)"
        " VALUES(?,?,?,?,?,?,?,?,?)",
        (firma_id, urun, komisyon, dil, yon, konu, icerik, simdi(), simdi()))
    c.commit(); sid = cur.lastrowid; c.close()
    return sid

def sozlesme_listele(durum="", firma_id=None):
    c = baglan()
    q = ("SELECT s.*, f.ad AS firma_ad, f.ulke, f.web, f.rol "
         "FROM sozlesmeler s LEFT JOIN firmalar f ON f.id=s.firma_id WHERE 1=1")
    par = []
    if durum: q += " AND s.durum=?"; par.append(durum)
    if firma_id: q += " AND s.firma_id=?"; par.append(firma_id)
    q += " ORDER BY s.id DESC LIMIT 500"
    rows = [dict(r) for r in c.execute(q, par).fetchall()]
    c.close(); return rows

def sozlesme_getir(sid):
    c = baglan()
    r = c.execute("SELECT * FROM sozlesmeler WHERE id=?", (sid,)).fetchone()
    c.close(); return dict(r) if r else None

def sozlesme_guncelle(sid, **kw):
    kw["guncelleme"] = simdi()
    c = baglan()
    alanlar = ",".join(f"{k}=?" for k in kw)
    c.execute(f"UPDATE sozlesmeler SET {alanlar} WHERE id=?", (*kw.values(), sid))
    c.commit(); c.close()

def sozlesme_sil(sid):
    c = baglan()
    c.execute("DELETE FROM sozlesmeler WHERE id=?", (sid,))
    c.commit(); c.close()

# ── otomasyon surecleri ──
def otomasyon_olustur(ad, parametreler):
    c = baglan()
    cur = c.execute(
        "INSERT INTO otomasyon(ad,parametreler,durum,asama,baslangic)"
        " VALUES(?,?,?,?,?)",
        (ad, json.dumps(parametreler, ensure_ascii=False),
         "calisiyor", "basladi", simdi()))
    c.commit(); oid = cur.lastrowid; c.close()
    return oid

def otomasyon_guncelle(oid, **kw):
    c = baglan()
    alanlar = ",".join(f"{k}=?" for k in kw)
    c.execute(f"UPDATE otomasyon SET {alanlar} WHERE id=?", (*kw.values(), oid))
    c.commit(); c.close()

def otomasyon_log_ekle(oid, mesaj, seviye="bilgi"):
    c = baglan()
    r = c.execute("SELECT log FROM otomasyon WHERE id=?", (oid,)).fetchone()
    log = json.loads(r[0]) if r and r[0] else []
    log.append({"t": simdi(), "m": mesaj, "s": seviye})
    c.execute("UPDATE otomasyon SET log=? WHERE id=?",
              (json.dumps(log[-500:], ensure_ascii=False), oid))
    c.commit(); c.close()

def otomasyon_listele(limit=20):
    c = baglan()
    rows = [dict(r) for r in c.execute(
        "SELECT * FROM otomasyon ORDER BY id DESC LIMIT ?", (limit,)).fetchall()]
    c.close()
    for r in rows:
        try: r["log"] = json.loads(r.get("log") or "[]")
        except Exception: r["log"] = []
        try: r["parametreler"] = json.loads(r.get("parametreler") or "{}")
        except Exception: r["parametreler"] = {}
        try: r["istatistik"] = json.loads(r.get("istatistik") or "{}")
        except Exception: r["istatistik"] = {}
    return rows

def otomasyon_getir(oid):
    rows = otomasyon_listele(200)
    for r in rows:
        if r["id"] == oid: return r
    return None

def firma_pipeline_guncelle(fid, asama):
    firma_guncelle(fid, pipeline=asama)
