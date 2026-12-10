# -*- coding: utf-8 -*-
"""
Freelance/Remote is ilani toplayici — her gun calisir.
RemoteOK API + WeWorkRemotely RSS'ten python/otomasyon/web scraping
ile ilgili ilanlari ceker, Desktop\\IS_ILANLARI.txt dosyasina yazar.
"""
import json, urllib.request, re, sys
from datetime import datetime
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')
OUT = r"C:\Users\Habitat\Desktop\IS_ILANLARI.txt"

KEYWORDS = ["python", "automation", "scraping", "web scraping", "ai agent",
            "chatbot", "selenium", "playwright", "data extraction",
            "django", "flask", "api integration", "workflow automation",
            "no-code", "make.com", "zapier", "n8n"]


def remoteok():
    try:
        req = urllib.request.Request("https://remoteok.com/api",
            headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=20).read())
        out = []
        for j in data[1:]:  # ilk eleman legal notice
            text = " ".join(str(j.get(k, "")) for k in
                            ("position", "description", "tags")).lower()
            if any(k in text for k in KEYWORDS):
                out.append({
                    "kaynak": "RemoteOK",
                    "baslik": j.get("position", ""),
                    "sirket": j.get("company", ""),
                    "url": j.get("url", ""),
                    "maas": j.get("salary_min", "") or "",
                })
        return out[:30]
    except Exception as e:
        print("remoteok hata:", e); return []


def wwr():
    try:
        req = urllib.request.Request(
            "https://weworkremotely.com/categories/remote-programming-jobs.rss",
            headers={"User-Agent": "Mozilla/5.0"})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
        out = []
        for item in root.iter("item"):
            title = item.findtext("title", "")
            link = item.findtext("link", "")
            desc = item.findtext("description", "") or ""
            text = (title + " " + desc).lower()
            if any(k in text for k in KEYWORDS):
                out.append({"kaynak": "WWR", "baslik": title,
                            "sirket": "", "url": link, "maas": ""})
        return out[:30]
    except Exception as e:
        print("wwr hata:", e); return []


def main():
    ilanlar = remoteok() + wwr()
    simdi = datetime.now().strftime("%d.%m.%Y %H:%M")
    rapor = f"IS ILANLARI — {simdi} ({len(ilanlar)} ilan)\n{'='*60}\n\n"
    for i, j in enumerate(ilanlar, 1):
        rapor += f"{i}. [{j['kaynak']}] {j['baslik']}\n"
        if j['sirket']: rapor += f"   Sirket: {j['sirket']}\n"
        if j['maas']:   rapor += f"   Maas: {j['maas']}\n"
        rapor += f"   {j['url']}\n\n"
    open(OUT, "w", encoding="utf-8").write(rapor)
    print(f"{len(ilanlar)} ilan -> {OUT}")


if __name__ == "__main__":
    main()
