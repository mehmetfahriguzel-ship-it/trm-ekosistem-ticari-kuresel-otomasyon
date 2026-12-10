# -*- coding: utf-8 -*-
"""
Gunluk potansiyel musteri toplama — TicaretAI lead generation.
Her gun farkli urun/ulke kombinasyonlariyla yeni firma toplar.
Sonuc: data\\lead_toplama_log.txt dosyasina eklenir.
"""
import json, time, urllib.request, os
from datetime import datetime

API = "http://127.0.0.1:5003/ticaret/api"
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "data", "lead_toplama_log.txt")

# (urun, ulke, rol) — her calismada birkaci islenir
# Kural: alici=perakende/gida ithalatci, tedarikci=ureticici/ihracatci
# Ulkeler: TR->DE ana hat; alici icin EU+UK, tedarikci icin tum dunya
KOMBINASYONLAR = [
    # --- ALICI taraf ( Avrupa ) ---
    ("kuru meyve kuruyemis", "Almanya", "perakende"),
    ("kuru meyve kuruyemis", "Avusturya", "perakende"),
    ("kuru meyve kuruyemis", "Isvicre", "perakende"),
    ("kuru meyve kuruyemis", "Hollanda", "perakende"),
    ("kuru meyve kuruyemis", "Belcika", "perakende"),
    ("kuru meyve kuruyemis", "Fransa", "perakende"),
    ("kuru meyve kuruyemis", "Ingiltere", "perakende"),
    ("kuru meyve kuruyemis", "Polonya", "perakende"),
    ("kuru incir kuru uzum", "Almanya", "perakende"),
    ("findik antep fistigi", "Almanya", "perakende"),
    ("zeytinyagi", "Almanya", "perakende"),
    ("organik gida", "Almanya", "perakende"),
    ("tekstil kumas pamuklu", "Almanya", "perakende"),
    ("tekstil kumas", "Hollanda", "perakende"),
    # --- TEDARIKCI taraf ( dunya capinda ureticiler ) ---
    ("kuru meyve kuruyemis uretici", "Turkiye", "tedarikci"),
    ("findik uretici ihracatci", "Turkiye", "tedarikci"),
    ("kuru meyve kuruyemis ihracat", "Ozbekistan", "tedarikci"),
    ("kuru uzum kayisi uretici", "Ozbekistan", "tedarikci"),
    ("kuruyemis ihracatci", "Iran", "tedarikci"),
    ("kuru meyve ihracat", "Yunanistan", "tedarikci"),
    ("kuruyemis uretici", "ABD", "tedarikci"),
    ("kestane findik uretici", "ABD", "tedarikci"),
    ("pamuklu kumas uretici", "Turkiye", "tedarikci"),
    ("tekstil kumas ihracat", "Cin", "tedarikci"),
    ("pamuk iplik uretici", "Hindistan", "tedarikci"),
    ("zeytinyagi uretici ihracat", "Ispanya", "tedarikci"),
    ("zeytinyagi uretici", "Yunanistan", "tedarikci"),
]


def post(path, body, timeout=120):
    req = urllib.request.Request(API + path,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def main():
    satirlar = [f"\n===== {datetime.now():%d.%m.%Y %H:%M} ====="]
    for urun, ulke, rol in KOMBINASYONLAR:
        try:
            r = post("/kaynak/ara", {
                "urun": urun, "ulke": ulke, "rol": rol,
                "otomatik": True, "limit": 15})
            satirlar.append(
                f"{urun} / {ulke}: bulunan={r.get('bulunan',0)} "
                f"eklenen={r.get('eklenen',0)} atlanan={r.get('atlanan',0)}")
            print(satirlar[-1])
        except Exception as e:
            satirlar.append(f"{urun} / {ulke}: HATA {e}")
            print(satirlar[-1])
        time.sleep(2)

    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")


if __name__ == "__main__":
    main()
