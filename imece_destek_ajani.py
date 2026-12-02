#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""imece_destek_ajani.py — Sosyal İmece katılımcı destek ve iletişim ajanı.

Tamamen YERELDİR: hiçbir ağ çağrısı yapmaz, hiçbir dış LLM/WhatsApp/API'sine
bağlanmaz, hiçbir sır dosyası (.env, 99_Guvenli_Kasa, service-account JSON)
okumaz. Yanıt taslağı (draft_reply) yalnızca bu klasördeki yerel veri
depolardan üretilir; sistem dışına bilgi sızmaz.

Kategoriler (sınıflandırma sözleşmesi — orchestrator_api ve panel bunu kullanır):
    IMECE_PAYI_SORGU               -> temel imece payı / il bazlı destek tutarı
    REFAH_PAYI_SORGU               -> %20 refah payı / refah tabanı
    ZENGINLIK_PAYI_55PLUS_SORGU    -> 55 yaş ve üzeri zenginlik payı
    UYE_KAYIT_BILGI                -> üyelik durumu, kayıt, profil bilgisi
    DIGER                          -> hiçbiri eşleşmezse (ajan yanıt vermez, bilete yazılır)

Kullanım:
    python imece_destek_ajani.py --test            çevrimdışı kendi kendine test
    python imece_destek_ajani.py --sinif "payım ne zaman" 
    python imece_destek_ajani.py --bilet ...       bilet oluştur (yerel kaydet)
    python imece_destek_ajani.py --sayaclar        panel sayaçlarını yazdır
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import unicodedata
import uuid
from datetime import date, datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass

KOK = Path(__file__).resolve().parent
DATA = KOK / "data"
UYE_ARSIVI = DATA / "sosyal_imece_uye_havuzu" / "sosyal_imece_uye_arsivi.json"
ODEME_RAPORU = DATA / "imece_refah_odemeleri" / "imece_refah_odemeleri.json"
DB_YOLU = DATA / "sosyal_imece.db"

BILET_TABLO = "destek_biletleri"
IMECE_TOPLAM_HAVUZ_TL = 1_000_000.0   # rapor yoksa kullanılan varsayım; --havuz ile değişir
KIDEM_YASI = 55

KATEGORILER = ("IMECE_PAYI_SORGU", "REFAH_PAYI_SORGU", "ZENGINLIK_PAYI_55PLUS_SORGU",
               "UYE_KAYIT_BILGI")
ACIKLIK = {
    "IMECE_PAYI_SORGU": "Temel İmece Payı sorgusu",
    "REFAH_PAYI_SORGU": "Refah Payı sorgusu",
    "ZENGINLIK_PAYI_55PLUS_SORGU": "55 yaş üstü Zenginlik Payı sorgusu",
    "UYE_KAYIT_BILGI": "Üyelik / kayıt bilgisi sorgusu",
    "DIGER": "Sınıflandırılamayan talep",
}

# Her kategori bir iletişim ajanına yazılır (roster sabittir, uydurulmaz).
ILETISIM_AJANLARI = {
    "IMECE_PAYI_SORGU": "İmece Payı Ajanı",
    "REFAH_PAYI_SORGU": "Refah Ajanı",
    "ZENGINLIK_PAYI_55PLUS_SORGU": "Kıdemli (55+) Ajanı",
    "UYE_KAYIT_BILGI": "Üyelik Kayıt Ajanı",
    "DIGER": "Genel Destek Ajanı",
}

TURKCE_HARF_KATLAMA = str.maketrans({
    "ı": "i", "İ": "I", "ş": "s", "Ş": "S", "ğ": "g", "Ğ": "G",
    "ü": "u", "Ü": "U", "ö": "o", "Ö": "O", "ç": "c", "Ç": "C",
})


def katla(metin):
    """Türkçe harfleri ASCII'ye katlar; regex kalıpları aksan arama."""
    return unicodedata.normalize("NFC", str(metin or "")).translate(TURKCE_HARF_KATLAMA)


def _des(*kaliplar):
    return [re.compile(p, re.I) for p in kaliplar]


# Kategori kalıpları: eşleşen desen başına 1 puan, en yüksek puan kazanır.
SINIF_KALIPLARI = {
    "IMECE_PAYI_SORGU": _des(
        r"\bimece\s+pay", r"\bpay(?:im|ımı|ım|ımız)\b", r"\bhak\s+edis",
        r"\bdestek\s+(?:tutari|parasi|yatti|geldi)\b", r"\bne\s+zaman\s+(?:yatar|odeme|öde)",
        r"\bbanka(?:miza)?\s+(?:hesap|havale|para)\b", r"\bpara\s+(?:yatti|geldi|nerede)\b",
    ),
    "REFAH_PAYI_SORGU": _des(
        r"\brefah\s+pay", r"\brefah\b", r"\byoksulluk\s+siniri", r"\bsosyal\s+destek\b",
        r"\b%?\s*20\s+refah\b",
    ),
    "ZENGINLIK_PAYI_55PLUS_SORGU": _des(
        r"\bzenginlik\s+pay", r"\bzenginlik\b", r"\b55\s*(?:\+|yas\s+ustu|yasindan|üstü)",
        r"\bkidemli\s+pay", r"\bemekli\s+(?:aylik|destek|pay)\b", r"\byas\s*>=?\s*55\b",
    ),
    "UYE_KAYIT_BILGI": _des(
        r"\buyel(?:ik|im)\b", r"\bkayit(?:larim|ım|li|imi)?\b", r"\bstatu(?:muz|m)?\b",
        r"\baktif\s+mi\b", r"\baskida\b", r"\bprofill(?:erim|im)?\b",
        r"\b(?:ad\s+soyad|telefon|e[-\s]?posta)\s*(?:degis|guncell|yanlis)",
        r"\bnasil\s+uye\s+ol",
    ),
}


def siniflandir(metin):
    """Metni dört Sosyal İmece kategorisinden birine (ya da DIGER) atar.

    Tamamen yerel, deterministik bir kural motorudur: makine öğrenmesi modeli
    çağrılmaz, ağa çıkılmaz. Bu, 8 GB RAM / NVIDIA'suz bu makinede bilerek
    seçilmiştir; aynı arayüz later bir yerel modele bağlanabilir.
    """
    ham = str(metin or "").strip()
    if not ham:
        return {"kategori": "DIGER", "guven": 0.0, "eslesen": [], "durum": "bos_girdi"}

    duz = katla(ham)
    puanlar, eslesen = {}, {}
    for kategori, kaliplar in SINIF_KALIPLARI.items():
        for desen in kaliplar:
            m = desen.search(duz)
            if m:
                puanlar[kategori] = puanlar.get(kategori, 0) + 1
                eslesen.setdefault(kategori, []).append(m.group(0)[:40])

    if not puanlar:
        return {"kategori": "DIGER", "guven": 0.0, "eslesen": [], "durum": "eslesmedi"}

    kazanin = max(puanlar.items(), key=lambda kv: (kv[1], kv[0] != "DIGER"))
    toplam = sum(puanlar.values())
    guven = round(min(1.0, kazanin[1] / max(1, toplam) + 0.25 * (kazanin[1] >= 2)), 3)
    return {"kategori": kazanin[0], "guven": guven,
            "eslesen": eslesen[kazanin[0]], "durum": "siniflandi"}


# ---------------------------------------------------------------------------
# yerel veri erişimi (salt okunur)
# ---------------------------------------------------------------------------
def _json_oku(yol, varsayilan):
    try:
        with open(yol, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return varsayilan


def numara_normalize(deger):
    """Yalnızca rakam; 90/0 ülke öneklerini atar. 10 hane ve 5'le başlamıyorsa None."""
    rakam = re.sub(r"\D", "", str(deger or ""))
    if rakam.startswith("90") and len(rakam) == 12:
        rakam = rakam[2:]
    elif rakam.startswith("0") and len(rakam) == 11:
        rakam = rakam[1:]
    if len(rakam) == 10 and rakam.startswith("5"):
        return rakam
    return rakam if len(rakam) >= 10 else None


def eposta_normalize(deger):
    metin = str(deger or "").strip().lower()
    return metin if re.match(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", metin) else None


def maskele(deger, tip):
    """Kişisel veriyi bilete/günlüğe ham yazmayız: yalnızca ilk ve son karakter."""
    if not deger:
        return "-"
    s = str(deger)
    if tip == "eposta":
        ad, ayric, alan = s.partition("@")
        return ad[:1] + "***@" + alan[-6:] if ad and ayric else "***"
    n = numara_normalize(s) or re.sub(r"\D", "", s)
    return (n[:3] + " *** ** **" + n[-2:]) if len(n) >= 6 else "***"


def yas_hesapla(dogum):
    try:
        d = datetime.strptime(str(dogum).strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
    bugun = date.today()
    return bugun.year - d.year - ((bugun.month, bugun.day) < (d.month, d.day))


def uyeleri_oku():
    kayitlar = _json_oku(UYE_ARSIVI, [])
    if not isinstance(kayitlar, list):
        return []
    cikti = []
    for k in kayitlar:
        if not isinstance(k, dict):
            continue
        ad = str(k.get("Ad", "")).strip()
        soyad = str(k.get("Soyad", "")).strip()
        uye = {
            "uye_id": k.get("uye_id"),
            "ad_soyad": (ad + " " + soyad).strip(),
            "yas": yas_hesapla(k.get("Dogum_Tarihi")),
            "il": str(k.get("Il", "")).strip(),
            "ilce": str(k.get("Ilce", "")).strip(),
            "uye_turu": str(k.get("Uye_Turu", "")).strip(),
            "durum": str(k.get("Durum", "")).strip(),
            "_tel": numara_normalize(k.get("Telefon")),
            "_eposta": eposta_normalize(k.get("E_Posta")),
        }
        cikti.append(uye)
    return cikti


def uyeleri_tekille(kayitlar=None):
    """Arşiv aynı kişiyi 3'e kadar tekrar ediyor (farklı uye_id zaman damgası).

    Telefon/e-posta/ad-soyad birincil anahtarıyla gruplar; grubun içinden
      1) doğum tarihi ÇÖZÜLEBİLİR olan, 2) en yeni uye_id'li kayıt seçilir.
    Seçilen kayda "tekrar" sayacı yazılır, böylece yanıtta veri kirliliği saklanmaz.
    """
    gruplar = {}
    for u in (kayitlar if kayitlar is not None else uyeleri_oku()):
        anahtar = u.get("_tel") or u.get("_eposta") or katla(u.get("ad_soyad", "")).lower()
        if not anahtar:
            continue
        gruplar.setdefault(anahtar, []).append(u)

    cikti = []
    for grup in gruplar.values():
        def tercih(u):
            return (u.get("yas") is not None, str(u.get("uye_id") or ""))
        kazanan = max(grup, key=tercih)
        kazanan["tekrar"] = len(grup)
        cikti.append(kazanan)
    return cikti


def uye_bul(telefon=None, eposta=None):
    """Telefon VEYA e-posta ile tekil eşleştirme; hâlâ belirsizse None döner."""
    tel = numara_normalize(telefon)
    ep = eposta_normalize(eposta)
    if not tel and not ep:
        return None, "girdi_yok"
    adaylar = []
    for u in uyeleri_tekille():
        if tel and u["_tel"] == tel:
            adaylar.append(u)
        elif ep and u["_eposta"] == ep:
            adaylar.append(u)
    if len(adaylar) == 1:
        return adaylar[0], "bulundu"
    if len(adaylar) > 1:
        return None, "coklu_eslesme"
    return None, "uye_yok"


def odeme_raporu_oku():
    raporlar = _json_oku(ODEME_RAPORU, [])
    if not isinstance(raporlar, list) or not raporlar:
        return None
    son = raporlar[-1]
    return son if isinstance(son, dict) else None


def hak_edis_oku(uye, havuz_tl=IMECE_TOPLAM_HAVUZ_TL):
    """Bilet sahibi üyenin hak edişini yerel kayıtlardan oku.

    1) Tercih: yayımlanmış ödeme raporu (odemeler[kullanici_id|ad_soyad]).
    2) Yoksa: imece_dagitim_motoru.py kuralının salt-okunur yeniden hesabı
       (%80 temel+refah eşit, %20 zenginlik payı yalnız 55+). Motor kendisi
       çağrılmaz çünkü denetim dosyasına yazar.
    """
    kaynak, tutarlar = "yok", {}
    rapor = odeme_raporu_oku()
    if rapor:
        for odeme in rapor.get("odemeler") or []:
            if not isinstance(odeme, dict):
                continue
            if uye and (str(odeme.get("kullanici_id")) == str(uye.get("uye_id"))
                        or str(odeme.get("ad_soyad", "")).strip().lower()
                        == str(uye.get("ad_soyad", "")).strip().lower()):
                tutarlar = {"net_destek": odeme.get("net_destek"),
                            "refah_tabani": odeme.get("refah_tabani")}
                kaynak = "odeme_raporu"
                break

    if kaynak != "odeme_raporu" and uye:
        aktif = [u for u in uyeleri_tekille()
                 if katla(u.get("durum", "")).lower() in ("aktif", "onayli")]
        n = len(aktif) or 1
        n_kidemli = sum(1 for u in aktif if (u.get("yas") or 0) >= KIDEM_YASI) or 1
        temel_refah = round(havuz_tl * 0.80 / n, 2)
        # Motor kuralı: ödenen tutar = temel + temelin %20 refahı, yani refah payı
        # toplamın 1/6'sıdır; ayrı bir kalem değildir.
        refah = round(temel_refah * (0.20 / 1.20), 2)
        zenginlik = round(havuz_tl * 0.20 / n_kidemli, 2) if (uye.get("yas") or 0) >= KIDEM_YASI else 0.0
        tutarlar = {"net_destek": temel_refah,
                    "refah_tabani": refah,
                    "zenginlik_payi": zenginlik,
                    "toplam": round(temel_refah + zenginlik, 2)}
        kaynak = "kural_hesabi"

    return {"kaynak": kaynak, "tutarlar": tutarlar,
            "rapor_donemi": (f"{rapor.get('ay')}/{rapor.get('yil')}" if rapor else None)}


# ---------------------------------------------------------------------------
# taslak yanıt (draft_reply) — 55+ paydaş için kısa, sıcak, saygılı
# ---------------------------------------------------------------------------
def taslak_olustur(kategori, uye, hak, isimlek):
    ad = (uye.get("ad_soyad", "").split() or ["değerli paydaşımız"])[0] if uye else "değerli paydaşımız"
    t = hak.get("tutarlar") or {}
    tahmini = hak.get("kaynak") == "kural_hesabi"
    kaynak_notu = ("" if not tahmini else
                   " (Bu sayılar güncel havuz varsayımıyla yapılmış ön hesaplamadır; resmî "
                   "ödeme kaydınıza işlenmiş tutar değildir.)")

    def tl(deger):
        try:
            return f"{float(deger):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " TL"
        except (TypeError, ValueError):
            return "bilgi yok"

    if kategori == "IMECE_PAYI_SORGU":
        if tahmini:
            govde = (f"Merhaba {ad}, dönem havuzu dağılımına göre temel imece payınız yaklaşık "
                     f"{tl(t.get('net_destek'))} olarak hesaplanıyor "
                     f"({hak.get('rapor_donemi') or 'güncel dönem'})."
                     f"{kaynak_notu} Hesaba aktarım dönemsel toplu ödeme takviminde yapılır.")
        else:
            govde = (f"Merhaba {ad}, temel imece payınız {tl(t.get('net_destek'))} olarak "
                     f"kaydınıza girmiştir ({hak.get('rapor_donemi') or 'güncel dönem'}). "
                     f"Hesaba aktarım dönemsel toplu ödeme takviminde yapılır.")
    elif kategori == "REFAH_PAYI_SORGU":
        govde = (f"Merhaba {ad}, refah payınız temel imece desteğinin %20'si olarak hesaplanır; "
                 f"bu dönem refah tabanınız {tl(t.get('refah_tabani'))}, toplam yansıyan destek "
                 f"{tl(t.get('net_destek'))}.{kaynak_notu}")
    elif kategori == "ZENGINLIK_PAYI_55PLUS_SORGU":
        yas = (uye or {}).get("yas")
        if yas is None:
            govde = (f"Merhaba {ad}, 55 yaş üstü zenginlik payı sorgunuz alındı; doğum tarihi "
                     f"bilginiz eksik görünüyor, üyelik kaydınızı güncellediğimizde net tutarı bildiririz.")
        elif yas >= KIDEM_YASI:
            govde = (f"Merhaba {ad}, {yas} yaşınızla 55+ kuralına dahilsiniz; bu dönem zenginlik "
                     f"payınız {tl(t.get('zenginlik_payi'))}, toplam hesabınıza yansıyan "
                     f"{tl(t.get('toplam'))}.{kaynak_notu}")
        else:
            govde = (f"Merhaba {ad}, {yas} yaşındasınız; zenginlik payı 55 yaş ve üzeri paydaşlara "
                     f"verilir, siz temel imece + refah payı kapsamındasınız.")
    elif kategori == "UYE_KAYIT_BILGI":
        if uye:
            il_bilgi = uye.get("il") or "-"
            if uye.get("ilce"):
                il_bilgi += " / " + uye["ilce"]
            govde = (f"Merhaba {ad}, üyelik durumunuz: {uye.get('durum') or '-'}. Kayıt türünüz "
                     f"{uye.get('uye_turu') or '-'}, iliniz {il_bilgi}. Başka bir değişiklik "
                     f"isterseniz buradayız.")
        else:
            govde = (f"Merhaba{(' ' + isimlek) if isimlek else ''}, verilen telefon/e-posta ile bir "
                     f"üyelik kaydı bulamadım. İmece kayıt masasından size yardımcı olmam için "
                     f"adı-soyad ve ilginizi de yazabilir misiniz?")
    else:
        govde = (f"Merhaba {ad}, talebiniz İnsan Destek Kuyruğu'na iletildi; bir arkadaşımız en "
                 f"kısa sürede size dönecek. Sosyal İmece payları (imece, refah, 55+ zenginlik "
                 f"payı) hakkında sorularınızı doğrudan yanıtlayabiliyorum.")

    ajan = ILETISIM_AJANLARI.get(kategori, ILETISIM_AJANLARI["DIGER"])
    return govde.strip(), ajan


# ---------------------------------------------------------------------------
# bilet deposu (yalnızca bu klasördeki SQLite)
# ---------------------------------------------------------------------------
def baglanti():
    DATA.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_YOLU), timeout=10)
    conn.row_factory = sqlite3.Row
    # Panel + API aynı anda yazabilir; kilitte hemen hata verme, bekle.
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def sema_kur(conn):
    conn.execute(f"""CREATE TABLE IF NOT EXISTS {BILET_TABLO} (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bilet_no TEXT UNIQUE,
        kategori TEXT NOT NULL,
        ajan TEXT,
        durum TEXT NOT NULL,
        guven REAL,
        mesaj_ozeti TEXT,
        uye_id TEXT,
        ad TEXT,
        telefon_maske TEXT,
        eposta_maske TEXT,
        draft_reply TEXT,
        olusturma TEXT,
        cozulme TEXT
    )""")
    conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{BILET_TABLO}_durum ON {BILET_TABLO}(durum)")
    conn.commit()


def bilet_ac(metin, telefon=None, eposta=None, ad=None):
    """Gelmiş mesajı sınıflandırır, yerel veriden okuyup taslak üretir, bilete yazar."""
    sinif = siniflandir(metin)
    kategori = sinif["kategori"]
    uye, eslesme = uye_bul(telefon, eposta)
    hak = hak_edis_oku(uye)
    taslak, ajan = taslak_olustur(kategori, uye, hak, ad)

    bilet_no = "IMECE-" + datetime.now().strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:8].upper()
    ozet = re.sub(r"\s+", " ", str(metin or ""))[:140]
    simdi = datetime.now().isoformat(timespec="seconds")

    conn = baglanti()
    try:
        sema_kur(conn)
        conn.execute(
            f"INSERT INTO {BILET_TABLO} (bilet_no, kategori, ajan, durum, guven, mesaj_ozeti, "
            "uye_id, ad, telefon_maske, eposta_maske, draft_reply, olusturma) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (bilet_no, kategori, ajan, "ACIK", sinif["guven"], ozet,
             uye.get("uye_id") if uye else None,
             ad or (uye.get("ad_soyad") if uye else None),
             maskele(telefon, "tel"), maskele(eposta, "eposta"), taslak, simdi))
        conn.commit()
    finally:
        conn.close()

    return {"bilet_no": bilet_no, "kategori": kategori, "guven": sinif["guven"],
            "ajan": ajan, "uyusma": eslesme, "durum": "ACIK",
            "hak_edis": hak, "draft_reply": taslak,
            "sinif_eslesen": sinif["eslesen"]}


def bilet_coz(bilet_no, not_metni=None):
    conn = baglanti()
    try:
        sema_kur(conn)
        simdi = datetime.now().isoformat(timespec="seconds")
        imlecin = conn.execute(
            f"UPDATE {BILET_TABLO} SET durum='COZULDU', cozulme=? WHERE bilet_no=? AND durum<>'COZULDU'",
            (simdi, bilet_no))
        conn.commit()
        degisen = imlecin.rowcount
    finally:
        conn.close()
    return {"bilet_no": bilet_no, "durum": "COZULDU" if degisen else "degismedi",
            "not_uzunlugu": len(not_metni or "")}


SECILEN_ALANLAR = ("bilet_no, kategori, ajan, durum, guven, mesaj_ozeti, uye_id, ad, "
                   "telefon_maske, eposta_maske, olusturma, cozulme")


def bilet_liste(limit=20, durum=None):
    """Panel/kuyruk görünümü: maskelenmiş iletişim + kategori + taslak."""
    limit = max(1, min(int(limit or 20), 200))
    conn = baglanti()
    try:
        sema_kur(conn)
        sorgu = f"SELECT {SECILEN_ALANLAR} FROM {BILET_TABLO}"
        if durum:
            satirlar = conn.execute(sorgu + " WHERE durum=? ORDER BY id DESC LIMIT ?",
                                    (durum, limit)).fetchall()
        else:
            satirlar = conn.execute(sorgu + " ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    finally:
        conn.close()
    return [dict(s) for s in satirlar]


def sayaclar():
    """Panel kartlarının okuduğu canlı sayaçlar."""
    conn = baglanti()
    try:
        sema_kur(conn)

        def tek(sorgu):
            return int(conn.execute(sorgu).fetchone()[0] or 0)

        toplam = tek(f"SELECT COUNT(*) FROM {BILET_TABLO}")
        acik = tek(f"SELECT COUNT(*) FROM {BILET_TABLO} WHERE durum='ACIK'")
        cozulen = tek(f"SELECT COUNT(*) FROM {BILET_TABLO} WHERE durum='COZULDU'")
        satirlar = conn.execute(
            f"SELECT kategori, durum, COUNT(*) AS adet FROM {BILET_TABLO} GROUP BY kategori, durum"
        ).fetchall()
    finally:
        conn.close()

    kategori_dagilimi = {k: 0 for k in tuple(KATEGORILER) + ("DIGER",)}
    agir_ajanlar = set()
    for satir in satirlar:
        kategori_dagilimi[satir["kategori"]] = kategori_dagilimi.get(satir["kategori"], 0) + satir["adet"]
        if satir["durum"] == "ACIK":
            agir_ajanlar.add(ILETISIM_AJANLARI.get(satir["kategori"], ILETISIM_AJANLARI["DIGER"]))

    return {"gelen_imece_talepleri": toplam,
            "acik_bilet": acik,
            "cozulen_destek_biletleri": cozulen,
            "aktif_iletisim_ajanlari": len(agir_ajanlar),
            "toplam_iletisim_ajani": len(ILETISIM_AJANLARI),
            "cozulme_orani": round(cozulen / toplam * 100, 1) if toplam else 0.0,
            "kategori_dagilimi": kategori_dagilimi,
            "ajan_rosteri": dict(ILETISIM_AJANLARI),
            "veri_kaynagi": BILET_TABLO,
            "timestamp": datetime.now().isoformat(timespec="seconds")}


# ---------------------------------------------------------------------------
# çevrimdışı kendi kendine test
# ---------------------------------------------------------------------------
KENDINE_TEST = [
    ("Bu ayki imece payım ne zaman hesabıma yatar?", "IMECE_PAYI_SORGU"),
    ("refah payı yüzde kaç olarak hesaplanıyor", "REFAH_PAYI_SORGU"),
    ("Annem 62 yaşında, 55 üstü zenginlik payını alabiliyor mu?", "ZENGINLIK_PAYI_55PLUS_SORGU"),
    ("Üyelik durumum askıda mı, kaydım aktif mi?", "UYE_KAYIT_BILGI"),
    ("Şifremi sıfırlamak istiyorum", "DIGER"),
]


def kendine_test_kos():
    basarili = 0
    for metin, beklenen in KENDINE_TEST:
        sonuc = siniflandir(metin)
        tamam = sonuc["kategori"] == beklenen
        basarili += tamam
        print(f"  [{'OK ' if tamam else 'HALA'}] {beklenen:<28} -> {sonuc['kategori']:<28} "
              f"guven={sonuc['guven']}")
    uye, eslesme = uye_bul(eposta="ahmet@example.com")
    print(f"  [{'OK ' if eslesme == 'bulundu' else 'HALA'}] e-posta eşleştirme -> {eslesme}; "
          f"yas={(uye or {}).get('yas')}; 55+={(uye or {}).get('yas', 0) >= KIDEM_YASI}")
    print(f"  [{'OK ' if uye_bul(telefon='555 123 45 67')[1] == 'bulundu' else 'HALA'}] "
          f"telefon eşleştirme (0/90 önek toleransı)")
    print(f"  [{'OK ' if maskele('5551234567', 'tel').startswith('555') and '5551234567' not in maskele('5551234567', 'tel') else 'HALA'}] "
          f"telefon maskeleme -> {maskele('5551234567', 'tel')}")
    print(f"\n{basarili}/{len(KENDINE_TEST)} sınıflandırma doğru")
    return 0 if basarili == len(KENDINE_TEST) else 7


def main(argv=None):
    p = argparse.ArgumentParser(description="Sosyal İmece katılımcı destek ajanı (tamamen yerel)")
    p.add_argument("--test", action="store_true", help="çevrimdışı kendi kendine test")
    p.add_argument("--sinif", metavar="METIN", help="metni sınıflandır")
    p.add_argument("--bilet", action="store_true", help="bilet oluştur (yerel SQLite)")
    p.add_argument("--coz", metavar="BILET_NO", help="bileti ÇÖZÜLDÜ işaretle")
    p.add_argument("--sayaclar", action="store_true", help="panel sayaçlarını yazdır")
    p.add_argument("--metin", default="", help="--sinif/--bilet için mesaj metni")
    p.add_argument("--telefon", default=None)
    p.add_argument("--eposta", default=None)
    p.add_argument("--ad", default=None)
    p.add_argument("--havuz", type=float, default=IMECE_TOPLAM_HAVUZ_TL,
                   help="kural yeniden hesabında kullanılan toplam havuz (TL)")
    secim = p.parse_args(argv)

    if secim.test:
        return kendine_test_kos()
    if secim.sinif:
        print(json.dumps(siniflandir(secim.sinif), ensure_ascii=False, indent=2))
        return 0
    if secim.coz:
        print(json.dumps(bilet_coz(secim.coz), ensure_ascii=False))
        return 0
    if secim.bilet:
        sonuc = bilet_ac(secim.metin or "(boş mesaj)", secim.telefon, secim.eposta, secim.ad)
        print(json.dumps(sonuc, ensure_ascii=False, indent=2))
        return 0
    if secim.sayaclar:
        print(json.dumps(sayaclar(), ensure_ascii=False, indent=2))
        return 0
    p.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
