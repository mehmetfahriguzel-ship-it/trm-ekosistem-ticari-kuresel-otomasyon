# -*- coding: utf-8 -*-
"""
Takip maili otomasyonu.
Her gun calisir: kampanya 4 (Almanya alici) ve 5 (Turkiye tedarikci)
icin 4+ gun once gonderilmis, hala 'gonderildi' durumunda olanlara
takip1 taslagi uretir ve gonderir. Yanit verenler ('yanit') ve
zaten takip almis olanlar otomatik atlanir.
"""
import json, time, urllib.request

API = "http://127.0.0.1:5003/ticaret/api"
KAMPANYALAR = [4, 5]
GUN = 4          # ilk mailden kac gun sonra takip
ARALIK_SN = 3    # gonderimler arasi bekleme

def post(path, body):
    req = urllib.request.Request(API + path,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=20).read())

def get(path):
    return json.loads(urllib.request.urlopen(API + path, timeout=15).read())

def main():
    for kid in KAMPANYALAR:
        try:
            r = post("/kampanya/takip", {"id": kid, "gun": GUN})
            print(f"kampanya {kid}: {r.get('uretilen_takip',0)} takip taslagi")
        except Exception as e:
            print(f"kampanya {kid} hata: {e}")

    # bekleyen takip1 taslaklarini gonder
    items = get("/taslak/listele")
    bekleyen = [t for t in items
                if t.get("asama") == "takip1" and t.get("durum") == "taslak"]
    print(f"gonderilecek takip: {len(bekleyen)}")
    for t in bekleyen:
        try:
            r = post("/taslak/gonder", {"id": t["id"]})
            print("OK", t.get("firma_ad"), "->", t.get("kontak_email"))
        except Exception as e:
            print("ERR", t.get("firma_ad"), e)
        time.sleep(ARALIK_SN)

if __name__ == "__main__":
    main()
