# -*- coding: utf-8 -*-
"""
Kaynak Toplayici - web aramasi ile firma/lead toplar.
DuckDuckGo HTML uzerinden (API anahtari gerektirmez) firma
isimleri + web sitelerini cikarip veritabanina ekler.

Kullanim: sorgu = "pamuklu kumas tedarikcisi Almanya" gibi
Sonuclar firmalar tablosuna 'web_arama' kaynagiyla duser.
"""
import re, json, urllib.parse
from html.parser import HTMLParser
import requests

import veritabani as db
import skor_motoru as sk

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TicaretAI/1.0"}
ATLA_DOMAIN = ("duckduckgo.com", "wikipedia.org", "youtube.com", "facebook.com",
               "linkedin.com", "instagram.com", "twitter.com", "x.com",
               "pinterest.", "amazon.", "ebay.", "alibaba.com", "globalsources",
               "tradeindia", "indiamart", "made-in-china", "ec21", "go4worldbusiness",
               # B2B dizin/aggregator siteleri (firma degil, liste sayfasi)
               "f6s.com", "aeroleads.com", "ensun.io", "inven.ai",
               "listofcompaniesin.com", "kompass.", "europages.",
               "thomasnet.com", "exportgenius", "volza.com", "seair.co.in",
               "sustainableindustries", "revenuebase",
               "companylist", "dnb.com", "zoominfo", "apollo.io", "lusha.com",
               "rocketreach", "signalhire", "kaspr.io", "getprospect",
               "manta.com", "buzzfile", "chamberofcommerce", "yelp.",
               "crunchbase", "pitchbook", "cbinsights", "tradedata.pro",
               "importgenius", "importkey", "panjiva", "44gtc.com")

class _LinkParser(HTMLParser):
    """DDG sonuc sayfasindaki <a> etiketlerini toplar."""
    def __init__(self):
        super().__init__()
        self.sonuc = []          # (href, metin)
        self._aktif = None       # toplanan a etiketi
        self._metin = []
        self._href = ""
        self._class = ""

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        d = dict(attrs)
        cls = d.get("class", "")
        href = d.get("href", "")
        # DDG html: result__a ; lite: result-link
        if ("result__a" in cls) or ("result-link" in cls) or href.startswith("//duckduckgo.com/l/"):
            self._aktif = True
            self._href = href
            self._class = cls
            self._metin = []

    def handle_data(self, data):
        if self._aktif:
            self._metin.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._aktif:
            self.sonuc.append((self._href, "".join(self._metin).strip()))
            self._aktif = None

def _url_coz(href):
    """DDG yonlendirme linkini gercek URL'ye cevirir."""
    if not href:
        return ""
    if href.startswith("//"):
        href = "https:" + href
    # //duckduckgo.com/l/?uddg=... formatindaki gercek adresi cikar
    m = re.search(r"uddg=([^&]+)", href)
    if m:
        return urllib.parse.unquote(m.group(1))
    if "duckduckgo.com/l/" in href:
        return ""
    return href

def _atla_mi(url):
    u = url.lower()
    return any(d in u for d in ATLA_DOMAIN)

def _ad_temizle(metin, url):
    """Sonuc basligini firma adına çevirir."""
    ad = re.sub(r"\s+[-–|].*$", "", metin or "").strip()  # " - Site Adi" kirp
    ad = re.sub(r"\s{2,}", " ", ad)
    if len(ad) < 3 or len(ad) > 80:
        return ""
    # baslik tamamen genel bir seyse atla
    if ad.lower() in ("home", "index", "login", "contact"):
        return ""
    # "Top 100 Companies", "List of Suppliers" gibi dizin sayfalarini ele
    if re.match(r"(?i)\s*(top\s+\d+|list of|best)\b.*\b(compan|supplier|"
                r"manufacturer|firm|business|importer|exporter|distributor)\b", ad):
        return ""
    return ad

def ddg_ara(sorgu, limit=10):
    """DuckDuckGo'da arar -> [{'ad','web','url','baslik'}] listesi"""
    bulunan = []
    gorulen = set()
    for endpoint in ("https://html.duckduckgo.com/html/?q=",
                     "https://lite.duckduckgo.com/lite/?q="):
        try:
            r = requests.get(endpoint + urllib.parse.quote(sorgu),
                             headers=UA, timeout=15)
            if r.status_code != 200 or len(r.text) < 500:
                continue
            p = _LinkParser()
            p.feed(r.text)
            for href, metin in p.sonuc:
                url = _url_coz(href)
                if not url or _atla_mi(url):
                    continue
                dom = sk.domain_cikar(url)
                if not dom or dom in gorulen:
                    continue
                gorulen.add(dom)
                ad = _ad_temizle(metin, url) or dom
                bulunan.append({"ad": ad, "web": dom, "url": url,
                                "baslik": metin[:120]})
                if len(bulunan) >= limit:
                    return bulunan
            if bulunan:
                return bulunan
        except Exception:
            continue
    return bulunan


def _bing_url_coz(href):
    """Bing /ck/a redirect linklerini gercek URL'ye cevirir."""
    if "bing.com/ck/a" not in href:
        return href
    try:
        href = href.replace("&amp;", "&")
        u = urllib.parse.parse_qs(urllib.parse.urlparse(href).query).get("u", [""])[0]
        if u.startswith("a1"):
            import base64
            pad = "=" * (-len(u[2:]) % 4)
            return base64.urlsafe_b64decode(u[2:] + pad).decode("utf-8", "ignore")
    except Exception:
        pass
    return ""

def bing_ara(sorgu, limit=10):
    """Bing uzerinden arama (DDG engellenirse yedek)."""
    bulunan = []
    gorulen = set()
    try:
        r = requests.get("https://www.bing.com/search?q=" + urllib.parse.quote(sorgu)
                         + "&count=30&setlang=en-US", headers=UA, timeout=15)
        if r.status_code != 200 or len(r.text) < 2000:
            return bulunan
        for m in re.finditer(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
                             r.text, re.S):
            url = _bing_url_coz(m.group(1)).strip()
            if not url or _atla_mi(url):
                continue
            if not url.startswith("http"):
                url = "https:" + url
            dom = sk.domain_cikar(url)
            if not dom or dom in gorulen:
                continue
            gorulen.add(dom)
            baslik = re.sub(r"<[^>]+>", "", m.group(2))
            baslik = baslik.replace("&amp;", "&").strip()
            ad = _ad_temizle(baslik, url) or dom
            bulunan.append({"ad": ad, "web": dom, "url": url,
                            "baslik": baslik[:120]})
            if len(bulunan) >= limit:
                return bulunan
    except Exception:
        pass
    return bulunan

def topla(sorgu, ulke="", sektor="", limit=10, rol=""):
    """Sorgu calistirir, sonuclari firmalar tablosuna ekler.
    rol: 'tedarikci' / 'perakende' / '' (firmaya rol etiketi)
    Donus: {'bulunan': n, 'eklenen': n, 'atlanan': n, 'firmalar': [...]}"""
    sonuclar = ddg_ara(sorgu, limit=limit * 2)  # biraz fazla cek, eler
    eklenen = 0; atlanan = 0; eklenenler = []
    c = db.baglan()
    for s in sonuclar:
        # ayni web'e sahip firma var mi?
        var = c.execute(
            "SELECT id FROM firmalar WHERE web=? OR web=?",
            (s["web"], "www." + s["web"])).fetchone()
        if var:
            atlanan += 1; continue
        fid = db.firma_ekle(
            ad=s["ad"], ulke=ulke, sektor=sektor, web=s["web"],
            notlar=f"Web arama: {sorgu} | {s['baslik']}",
            kaynak="web_arama", rol=rol)
        eklenen += 1
        eklenenler.append({"id": fid, "ad": s["ad"], "web": s["web"]})
        if len(eklenenler) >= limit:
            break
    c.close()
    return {"bulunan": len(sonuclar), "eklenen": eklenen,
            "atlanan": atlanan, "firmalar": eklenenler}

def sektor_sorgulari(urun, ulke="", rol=""):
    """Urun + ulke + role gore alternatif arama sorgulari uretir.
    rol='tedarikci' -> uretici/toptanci/tedarikci arar
    rol='perakende' -> magaza/perakende satici arar
    rol='' -> her ikisi karisik"""
    sorgular = []
    if rol == "tedarikci":
        terimler = ["manufacturer", "wholesale supplier", "factory",
                    "tedarikçi", "toptancı", "üretici"]
    elif rol == "perakende":
        terimler = ["retail store", "online shop", "e-commerce",
                    "perakende mağaza", "satıcı"]
    else:
        terimler = ["company", "supplier", "retail", "store"]
    for t in terimler[:3]:
        if ulke:
            sorgular.append(f"{urun} {t} {ulke}")
        sorgular.append(f"{urun} {t}")
    if ulke:
        sorgular.append(f"{urun} wholesalers {ulke}")
        sorgular.append(f"{urun} retailers {ulke}")
    sorgular.append(f"{urun} directory")
    return sorgular
