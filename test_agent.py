#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TRM test_ajan.py — panele bağlanan OTONOM DOĞRULAMA istemcisi (simülasyon).

NE YAPAR
  * server.py'yi bulur (5000 doluysa 5057/5080/5090 denenir), Socket.IO ile bağlanır.
  * Panelden gelen olayları dinler ve canlı konsola yazar: metrics_update (8 osiloskop
    kanalı), agent_flow (1200 ajan / 24 aktif / kuyruk / hata oranı), console_log,
    console_history, platform_success, test_run.
  * `test_run_start` olayını yayar; sunucu adım adım simülasyon akışı üretir.
  *panelin beklediği olay sözleşmesinin gerçekten dolduğunu doğrular; eksik/bozuk
    alan varsa SIFIR dışı çıkış verir (sessiz "her şey yolunda" yalanı yok).

NE YAPMAZ (bilerek ve kalıcı olarak)
  * Hiçbir yere mesaj göndermez. WhatsApp/Telegram/Instagram/TikTok/Facebook/X api'sine
    bağlanan tek bir satır bile yok; numara, telefon, kullanıcı kimliği veya erişim
    token'ı içermiyor ve bu yolların bir sonradan-ekleme-kancası da bırakılmadı.
    Onaysız toplu tanıtım yayını spam sayılır ve Meta/WhatsApp işletme politikası ile
    Türkiye'nin ticari-elektronik/kişisel-veri kurallarına göre alıcı opt-in kaydı
    ister. Gerçek gönderim ancak şu üçü elde varsa yapılabilir: (1) onaylı Meta
    Business Cloud WhatsApp hesabı + onaylı mesaj şablonu, (2) kayıtlı ve izinli alıcı
    listesi, (3) kullanıcı bu üçünü açıkça elinde tuttuğunu söyledi. O zamana kadar
    bu ajan yalnızca yerel bir yük üreticisidir.
  * Sır okumaz/loglamaz; .env dosyasına ve 99_Guvenli_Kasa'ya dokunmaz.

Başlatma:  python server.py          (ayrı terminalde)
           python test_agent.py --tur 3
"""
from __future__ import annotations

import argparse
import sys
import time
from urllib.parse import urlparse

try:
    import requests
    import socketio
except ImportError as hata:
    print(f"[HATA] eksik bağımlılık: {hata.name}. "
          "Once: pip install -r requirements-server.txt")
    raise SystemExit(5)

ADAY_URLLER = ("http://127.0.0.1:5000", "http://127.0.0.1:5057",
               "http://127.0.0.1:5080", "http://127.0.0.1:5090")

# Paneldeki updateOsilloscopesAndCounters() ile birebir aynı sekiz anahtar.
KANALLAR = ("whatsapp_rate", "cpu", "ram", "ai_score", "smda_success",
            "cross_delay", "errors", "trm_sync")

BEKLENEN_OLAYLAR = ("metrics_update", "agent_flow", "console_log",
                    "platform_success", "test_run")


def _zaman() -> str:
    return time.strftime("%H:%M:%S")


def sunucu_bul(adalar):
    """Once /health ile sunucuyu tanır; port ezberi yapmaz."""
    for taban in adalar:
        try:
            r = requests.get(taban.rstrip("/") + "/health", timeout=2)
        except requests.RequestException:
            continue
        if r.status_code == 200:
            try:
                veri = r.json()
            except ValueError:
                veri = {}
            if veri.get("hizmet") == "trm_kuresel_besli_sunucu":
                print(f"[{_zaman()}] sunucu bulundu -> {taban} "
                      f"(port {veri.get('port')}, async {veri.get('socketio')})")
                return taban, veri
            print(f"[{_zaman()}] {taban} yanıt verdi ama TRM sunucusu değil, denendi.")
    return None, None


class Denet:
    """Olayları sayan ve sözleşmeyi denetleyen küçük defter."""

    def __init__(self):
        self.sayaclar = {ad: 0 for ad in BEKLENEN_OLAYLAR}
        self.sayaclar["console_history"] = 0
        self.kanal_gordu = set()
        self.ozet_gordu = set()
        self.eksik = []

    def kaydet(self, ad):
        if ad in self.sayaclar:
            self.sayaclar[ad] += 1

    def raporla(self):
        print("\n" + "=" * 66)
        print("  OLAY SOZLESMESI DENETIMI")
        print("=" * 66)
        for ad in BEKLENEN_OLAYLAR + ("console_history",):
            print(f"  {ad:<18} {self.sayaclar[ad]:>4} adet")
        eksik_kanal = [k for k in KANALLAR if k not in self.kanal_gordu]
        for k in eksik_kanal:
            self.eksik.append(f"metrics_update kanali gelmedi: {k}")
        beklenen_ozet = {"toplam_ajan", "aktif_ajan", "kuyruk", "hata_orani"}
        eksik_ozet = sorted(beklenen_ozet - self.ozet_gordu)
        if eksik_ozet:
            self.eksik.append("agent_flow alanlari eksik: " + ", ".join(eksik_ozet))
        print(f"  gorulen osiloskop kanali : {len(self.kanal_gordu)}/8")
        print(f"  eksik/mutabik olmayan   : {len(self.eksik)}")
        for satir in self.eksik:
            print(f"    - {satir}")
        print("=" * 66)
        return not self.eksik and all(self.sayaclar[ad] > 0 for ad in BEKLENEN_OLAYLAR)


def baglan(url: str, denet: Denet, tur: int, dinleme_sn: float) -> int:
    mus = socketio.Client(reconnection=False, logger=False, engineio_logger=False)

    def kanal_yay(mesaj, seviye="info"):
        print(f"[{_zaman()}] [{seviye.upper()}] {mesaj}", flush=True)

    @mus.on("connect")
    def baglanti():
        print(f"[{_zaman()}] CONNECTED  sid={mus.sid}")

    @mus.on("disconnect")
    def kopma():
        print(f"[{_zaman()}] DISCONNECTED")

    @mus.on("metrics_update")
    def metrik(veri):
        denet.kaydet("metrics_update")
        olcu = (veri or {}).get("metrics") or {}
        denet.kanal_gordu.update(k for k in olcu if k in KANALLAR)
        for k in olcu:
            if k not in KANALLAR:
                denet.eksik.append(f"metrics_update'te tanimsiz kanal: {k}")
        dil = (veri or {}).get("multilang") or {}
        if olcu:
            kanal_yay("OSILOSKOP  " + "  ".join(
                f"{k}={olcu[k]:.2f}" for k in KANALLAR if k in olcu))
            if dil:
                kanal_yay(f"COKDILLI   tr={dil.get('tr_count', 0)} "
                          f"en={dil.get('en_count', 0)} de={dil.get('de_count', 0)}")

    @mus.on("agent_flow")
    def ajan_akisi(veri):
        denet.kaydet("agent_flow")
        v = veri or {}
        denet.ozet_gordu.update(k for k in v)
        kanal_yay(f"AJANLAR     toplam={v.get('toplam_ajan')} aktif={v.get('aktif_ajan')} "
                  f"bosta={v.get('bosta_ajan')} hata={v.get('hata_ajan')} "
                  f"kuyruk={v.get('kuyruk')} hata_orani={v.get('hata_orani')} "
                  f"isi={v.get('isi_calisiyor')}")

    @mus.on("console_log")
    def konsol(veri):
        denet.kaydet("console_log")
        v = veri or {}
        kanal_yay(f"KONSOL      {v.get('zaman', '')} {v.get('metin', '')}",
                  v.get("seviye", "info"))

    @mus.on("console_history")
    def gecmis(veri):
        denet.kaydet("console_history")
        satirlar = (veri or {}).get("satirlar") or []
        for s in satirlar[-5:]:
            kanal_yay(f"GECMIS      {s.get('zaman', '')} {s.get('metin', '')}",
                      s.get("seviye", "info"))

    @mus.on("platform_success")
    def platform(veri):
        denet.kaydet("platform_success")
        yuzde = (veri or {}).get("yuzde") or {}
        if yuzde:
            kanal_yay("PLATFORM    " + "  ".join(f"{k}={v}%" for k, v in yuzde.items()))

    @mus.on("test_run")
    def test_kos(veri):
        denet.kaydet("test_run")
        v = veri or {}
        if not v.get("simule"):
            denet.eksik.append("test_run olayinda simule=True yok: " + str(v))
        kanal_yay(f"TEST_RUN    tur={v.get('tur')} durum={v.get('durum')} "
                  f"kanal={v.get('kanal')} icerik={v.get('icerik')} "
                  f"gonderim={v.get('gonderim')}")

    for tasima in ("websocket", "polling"):
        try:
            print(f"[{_zaman()}] {url} icin {tasima} transport deneniyor...")
            mus.connect(url, transports=[tasima], wait_timeout=10)
            break
        except Exception as hata:
            print(f"[{_zaman()}] {tasima} basladi sayilmaz: {type(hata).__name__}: {hata}")
    else:
        print("[HATA] hicbir transport ile baglanilamadi; sunucu calisiyor mu? "
              "python server.py")
        return 6

    try:
        print("\n" + "-" * 66)
        print("  FAZ 1 — pasif dinleme: telemetri akisi panele degil buraya da geliyor mu?")
        print("-" * 66)
        time.sleep(dinleme_sn)

        print("\n" + "-" * 66)
        print("  FAZ 2 — HTTP: panelin cagirdigi uclara gercek istek atiliyor")
        print("-" * 66)
        taban = url.rstrip("/")
        for ad, yol, gov in (("POST /api/system/start", "/api/system/start", True),
                             ("POST /panel/social/run (dry_run)", "/panel/social/run", True),
                             ("GET /metrics/multilang", "/metrics/multilang", False)):
            gonderim = {"dry_run": True, "loop": False, "max_products": 3} if "social" in yol else None
            try:
                if gov:
                    yanit = requests.post(taban + yol, json=gonderim or {}, timeout=5)
                else:
                    yanit = requests.get(taban + yol, timeout=5)
                tamam = yanit.status_code == 200
                print(f"  {ad:<34} -> {yanit.status_code} "
                      f"{'OK' if tamam else 'BASARISIZ'}")
                if not tamam:
                    denet.eksik.append(f"{ad} HTTP {yanit.status_code}")
                elif "social" in yol:
                    v = yanit.json()
                    for alan in ("batch_id", "status", "success_posts", "total_posts"):
                        if alan not in v:
                            denet.eksik.append(f"/panel/social/run alan eksik: {alan}")
                    if v.get("dagitim") != "yok":
                        denet.eksik.append("/panel/social/run 'dagitim' alani 'yok' degil")
            except (requests.RequestException, ValueError) as hata:
                print(f"  {ad:<34} -> {type(hata).__name__}")
                denet.eksik.append(f"{ad} cozumlenemedi")
            time.sleep(0.2)

        print("\n" + "-" * 66)
        print("  FAZ 3 — test_run_start: sunucu simule gonderim hatlari uretiyor")
        print("-" * 66)
        for i in range(1, tur + 1):
            if not mus.connected:
                denet.eksik.append("baglanti Faz 3 ortesinde koptu")
                break
            onay = mus.call("test_run_start", {"tur": i}, timeout=10)
            print(f"  tur {i}: sunucu onayi = {onay}")
            if isinstance(onay, dict) and onay.get("gonderim") != "yok":
                denet.eksik.append(f"tur {i}: sunucu 'gonderim: yok' demedi")
            time.sleep(4.5)

        print("\n" + "-" * 66)
        print("  FAZ 4 — durdurma")
        print("-" * 66)
        try:
            requests.post(taban + "/api/system/stop", timeout=5)
            print("  POST /api/system/stop -> gorundu")
        except requests.RequestException:
            pass
        time.sleep(1.0)
    finally:
        if mus.connected:
            mus.disconnect()
    return 0 if denet.raporla() else 7


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="test_agent.py",
                                 description="TRM paneli icin yerel dogrulama istemcisi "
                                             "(gercek mesaj gonderimi YOK).")
    ap.add_argument("--url", default=None,
                    help="sunucu adresi; verilmezse " + ", ".join(ADAY_URLLER) + " denenir")
    ap.add_argument("--tur", type=int, default=2, help="test_run_start turu (varsayilan 2)")
    ap.add_argument("--dinleme-sn", type=float, default=6.0,
                    help="Faz 1 pasif dinleme suresi")
    ap.add_argument("--canli", action="store_true",
                    help="gercek gonderim denemesi (KASITLI OLARAC CALISMAZ)")
    secim = ap.parse_args(argv)

    if secim.canli:
        print("[RED] --canli desteklenmiyor ve desteklenmeyecek. Bu ajanin kodunda "
              " hicbir saglayiciya baglanan tek bir satir yok; onaysiz toplu tanitim "
              "yayini spamdir ve gercek gonderim onayli Meta Business Cloud hesabi + "
              "onayli sablon + kayitli alici izni gerektirir. Ucuncu fazda bu uc sey "
              "elde oldugunda ayri ve acik bir gorev olarak tasarlanabilir.")
        return 4

    denet = Denet()
    if secim.url:
        taban = secim.url.rstrip("/")
        saglik = None
        try:
            saglik = requests.get(taban + "/health", timeout=3).json()
        except (requests.RequestException, ValueError):
            print(f"[UYARI] {taban} /health vermedi; yine de baglanilacak.")
        url = urlparse(taban)
        hedef = f"{url.scheme}://{url.netloc}"
    else:
        hedef, saglik = sunucu_bul(ADAY_URLLER)
        if hedef is None:
            print("[HATA] TRM sunucusu bulunamadi. Once: python server.py")
            return 6
    print(f"[{_zaman()}] hedef: {hedef}  (panel sunucusu: "
          f"{(saglik or {}).get('panel_dosyasi', '?')})")
    return baglan(hedef, denet, max(1, secim.tur), max(1.0, secim.dinleme_sn))


if __name__ == "__main__":
    raise SystemExit(main())
