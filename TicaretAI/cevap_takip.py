# -*- coding: utf-8 -*-
"""
Cevap Takip Robotu — TicaretAI kampanya maillerine gelen cevaplari otomatik isaretler.
Her gun calisir: Gmail IMAP uzerinden son 10 gunun maillerini tarar,
kampanya alicilarindan gelenleri bulur, ilgili taslagi 'yanit' olarak isaretler.
Sonuc: Desktop\CEVAPLAR_DURUMU.txt dosyasina yazar.
"""
import imaplib, email, json, sqlite3, sys, os
from email.header import decode_header
from datetime import datetime, timedelta

sys.stdout.reconfigure(encoding='utf-8')
BASE = r"C:\Users\Habitat\Desktop\sosyal_imece_kuresel_ekosistem\TicaretAI"
sys.path.insert(0, BASE)
import ayarlar

DB = os.path.join(BASE, "data", "ticaret.db")
API = "http://127.0.0.1:5003/ticaret/api"
GUN = 10


def decode_str(s):
    if not s: return ""
    try:
        parts = decode_header(s)
        return "".join(p.decode(enc or "utf-8", "replace") if isinstance(p, bytes) else p
                       for p, enc in parts)
    except Exception:
        return str(s)


def alici_mailleri():
    """DB'den gonderilmis tum taslaklarin alici e-postalarini cek."""
    c = sqlite3.connect(DB)
    rows = c.execute("""
        SELECT DISTINCT LOWER(k.email) AS ep, t.id AS tid, t.firma_id, t.durum
        FROM taslaklar t JOIN kontaklar k ON k.id=t.kontak_id
        WHERE k.email IS NOT NULL AND k.email != ''""").fetchall()
    c.close()
    return {r[0]: {"tid": r[1], "firma_id": r[2], "durum": r[3]} for r in rows}


def imap_ara(gonderen_adresleri):
    """Son GUN gun icindeki mailleri tarar, gonderen->konu listesi dondurur."""
    m = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    m.login(ayarlar.deger("smtp_user", ""), ayarlar.deger("smtp_pass", ""))
    m.select("INBOX")
    gun_once = (datetime.now() - timedelta(days=GUN)).strftime("%d-%b-%Y")
    typ, data = m.search(None, f'(SINCE "{gun_once}")')
    ids = data[0].split() if data and data[0] else []
    bulunan = []
    for mid in ids[-400:]:  # son 400 maili tara (performans)
        typ, msg_data = m.fetch(mid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
        if typ != "OK" or not msg_data or not msg_data[0]:
            continue
        msg = email.message_from_bytes(msg_data[0][1])
        frm = decode_str(msg.get("From", "")).lower()
        # From: "Isim" <eposta@domain> -> e-posta kismini cikar
        ep = ""
        if "<" in frm and ">" in frm:
            ep = frm.split("<")[1].split(">")[0].strip()
        elif "@" in frm:
            ep = frm.strip()
        if ep in gonderen_adresleri:
            bulunan.append({
                "eposta": ep,
                "konu": decode_str(msg.get("Subject", "")),
                "tarih": decode_str(msg.get("Date", "")),
            })
    m.logout()
    return bulunan


def yanit_isaretle(tid):
    import urllib.request
    req = urllib.request.Request(API + "/taslak/yanit",
        data=json.dumps({"id": tid}).encode(),
        headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=10)
        return True
    except Exception:
        return False


def main():
    harita = alici_mailleri()          # ep -> taslak bilgisi
    gelenler = imap_ara(set(harita.keys()))

    yeni_isaretlenen = []
    zaten = []
    for g in gelenler:
        info = harita.get(g["eposta"])
        if not info:
            continue
        if info["durum"] == "gonderildi":
            if yanit_isaretle(info["tid"]):
                yeni_isaretlenen.append(g)
                info["durum"] = "yanit"
        elif info["durum"] == "yanit":
            zaten.append(g)

    # rapor dosyasi
    simdi = datetime.now().strftime("%d.%m.%Y %H:%M")
    rapor = f"CEVAP TAKIP RAPORU — {simdi}\n{'='*55}\n\n"
    rapor += f"Taranan alici: {len(harita)} | Bulunan cevap: {len(gelenler)}\n"
    rapor += f"Yeni isaretlenen: {len(yeni_isaretlenen)} | Onceki: {len(zaten)}\n\n"
    for g in gelenler:
        durum = "YENI" if g in yeni_isaretlenen else ("eski" if g in zaten else "-")
        rapor += f"[{durum}] {g['eposta']}\n   Konu: {g['konu'][:90]}\n   Tarih: {g['tarih'][:40]}\n\n"
    if not gelenler:
        rapor += "Henuz kampanya alicilarindan cevap yok.\n"

    out = r"C:\Users\Habitat\Desktop\CEVAPLAR_DURUMU.txt"
    open(out, "w", encoding="utf-8").write(rapor)
    print(rapor)


if __name__ == "__main__":
    main()
