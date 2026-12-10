# -*- coding: utf-8 -*-
"""
Metricool Sosyal Paylasim Yayincisi — Volkan is tipine bagli.
Affiliate icerikleri (video caption + link) Metricool uzerinden
kayitli 6 sosyal hesaba zamanlanmis paylasim olarak gonderir.

Kullanim: python metricool_yayinci.py [icerik_metin_dosyasi]
Kimlik: DPAPI kasa (trm_live_config) -> METRICOOL_API_KEY/USER_ID/BLOG_ID
"""
import os, sys, json, glob
from datetime import datetime, timedelta

BASE = os.path.dirname(os.path.abspath(__file__))  # proje koku
TICARET = os.path.join(BASE, "TicaretAI")
AFFILIATE_DIR = os.path.join(TICARET, "data", "affiliate_videolari")

sys.path.insert(0, BASE)
try:
    from trm_live_config import load_trm_environment
    load_trm_environment(BASE)
except Exception:
    pass

import urllib.request


def creds():
    return (os.getenv("METRICOOL_API_KEY", "").strip(),
            os.getenv("METRICOOL_USER_ID", "").strip(),
            os.getenv("METRICOOL_BLOG_ID", "").strip())


def son_icerikler(limit=3):
    """Son uretilen affiliate caption+link dosyalarini dondurur."""
    txtler = sorted(glob.glob(os.path.join(AFFILIATE_DIR, "*.txt")),
                    key=os.path.getmtime, reverse=True)
    out = []
    for p in txtler[:limit]:
        try:
            out.append({"dosya": p, "icerik": open(p, encoding="utf-8").read().strip()})
        except Exception:
            pass
    return out


def metricool_paylas(post_text, platforms=None, saat_sonra=2):
    """Metricool Scheduler API ile zamanlanmis gonderi olusturur.
    Donus: (ok, mesaj)"""
    token, user_id, blog_id = creds()
    if not token or "buraya" in user_id or not user_id:
        return False, "Metricool kimlikleri eksik/placeholder — once gercek API key gerekli"

    params = f"userId={user_id}" + (f"&blogId={blog_id}" if blog_id else "")
    url = f"https://app.metricool.com/api/v2/scheduler?{params}"
    when = (datetime.now() + timedelta(hours=saat_sonra)).strftime("%Y-%m-%d %H:%M")
    body = {
        "text": post_text,
        "publicationDate": {"date": when},
        "providers": platforms or ["instagram", "facebook", "tiktok",
                                   "twitter", "linkedin", "youtube"],
    }
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
        headers={"X-Mc-Auth": token, "Content-Type": "application/json"})
    try:
        r = urllib.request.urlopen(req, timeout=30)
        return True, f"OK {r.status}: {r.read()[:200]}"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}: {e.read()[:200]}"
    except Exception as e:
        return False, str(e)[:200]


def main():
    icerikler = son_icerikler(1)
    if not icerikler:
        print("Icerik yok — once affiliate_video_uret.py calistirilmali")
        return 1
    ok, msg = metricool_paylas(icerikler[0]["icerik"])
    print(("BASARILI" if ok else "HATA"), "->", msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
