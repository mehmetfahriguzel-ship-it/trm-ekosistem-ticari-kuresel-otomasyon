#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TRM Ekosistemi — Küresel Beşli Kontrol Paneli yerel sunucusu.

NE YAPAR
  * Flask + Flask-SocketIO ile http://127.0.0.1:<port> ayaklandırır (varsayılan 5000).
  * Panoyu `/` ve `/panel` üzerinden kendisi servis eder; böylece panel ile API aynı
    origin'dir, file:// CORS dertleri ve gömili port ezberi ortadan kalkar.
  * Panelin ZATEN beklediği uçları verir: /health, /metrics/realtime,
    /metrics/multilang, /api/system/start, /api/system/stop, /panel/social/run.
  * Panelin ZATEN dinlediği `metrics_update` olayını 8 kanallık osiloskop verisiyle
    yayar; yeni dinleyiciler için `agent_flow`, `console_log`, `platform_success`,
    `test_run` olaylarını üretir (BÖLÜM 1'in "tam uyumlu tetiklenme" isteği budur).
  * 1200 ajan / 24 aktif / kuyruk / hata oranı akışını gerçekçi ama YEREL üretir.

NE YAPMAZ (bilerek)
  * SMDA ve panel dağıtım düğmeleri simülasyondur: /panel/social/run ve test_run
    olayları Telegram, Instagram, TikTok vb. hiçbir sağlayıcıya paket göndermez.
  * WhatsApp tek istisnadır ve o da KAPALI doğar. gonderim_whatsapp.py resmî Meta
    Cloud API'sini kullanır; yalnızca APPROVED bir şablon ve opt-in defterindeki
    tek bir numara için çalışır. Çift anahtar görmeden (gövdeden dry_run=false VE
    ortamda TRM_WHATSAPP_GONDERIM_IZNI=ACIK) dışarı tek bayrak çıkmaz. Toplu
    gönderim tasarımında yoktur; sahte insan gecikmesi, tikelleme, tarayıcı
    taklidi veya oturum döndürme de yoktur.
  * Sırları okumaz, taşımaz, loglamaz; sadece alan adını, uzunluğunu ve sha256
    önekini söyler. Token yalnızca Authorization başlığında Meta'ya gider.
  * Ağı açmak açık onay ister: --host 0.0.0.0 varsayılan olarak [RED] ile çıkar 2;
    --disa-acik verilmeden bağlanmaz. Bu sunucuda sır yok ama düğme de yok.

Başlatma:  python server.py
           python server.py --port 5057          # 5000 doluysa
"""
from __future__ import annotations

import argparse
import random
import socket
import threading
import time
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request, send_file
from flask_socketio import SocketIO

# Resmî WhatsApp Cloud API göndericisi. Modül yüklenemezse sunucu yine çalışır;
# üç WhatsApp ucu 503 döner (fail-closed), başka hiçbir uç bundan etkilenmez.
try:
    from gonderim_whatsapp import (ALAN_IZIN, IZIN_DEGERI, GonderimHatasi,
                                   WhatsAppGonderici, opt_in_defteri, opt_in_ekle)
    WA_ACTIVE = True
    WA_HATA = ""
except Exception as _wa_hata:
    ALAN_IZIN, IZIN_DEGERI = "TRM_WHATSAPP_GONDERIM_IZNI", "ACIK"
    GonderimHatasi = None
    WhatsAppGonderici = None
    opt_in_defteri = None
    opt_in_ekle = None
    WA_ACTIVE = False
    WA_HATA = "%s: %s" % (type(_wa_hata).__name__, _wa_hata)

KOK = Path(__file__).resolve().parent
PANEL_AD = "TRM_EKOSISTEM_TICARI_KURESEL_BESLİ_KONTROL_PANELI.html"
VARSAYILAN_PORT = 5000
PORT_YEDEKLERI = (5000, 5001, 5057, 5080, 5090, 8080)
PORT_DOSYASI = "sunucu_portu.txt"     # secilen port buradan okunur; port ezberi kaldirildi
LOOPBACK = ("127.0.0.1", "localhost", "::1")
HIZMET = "trm_kuresel_besli_sunucu"
ASYNC_MODE = "threading"   # eventlet/gevent kurulu olsun diye beklemiyoruz

# Osiloskopun 8 kanalı — paneldeki updateOsilloscopesAndCounters anahtarlarıdır,
# adları değişirse panel sessizce demo veriye düşer.
KANALLAR = ("whatsapp_rate", "cpu", "ram", "ai_score", "smda_success",
            "cross_delay", "errors", "trm_sync")

AJAN_TOPLAM = 1200
AJAN_AKTIF = 24


def _simdi() -> str:
    return datetime.now().strftime("%H:%M:%S")


def panel_yolu() -> Path:
    """Panoyu adından bulur; masaüstü taşınrsa bile göreceli kalır."""
    dogrudan = KOK / PANEL_AD
    if dogrudan.is_file():
        return dogrudan
    adaylar = sorted(KOK.rglob("*BESL*KONTROL_PANELI*.html"))
    if adaylar:
        return adaylar[0]
    raise FileNotFoundError(f"Panel bulunamadı: {dogrudan}")


def port_bos_mu(host: str, port: int) -> bool:
    deneme = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        deneme.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
        deneme.bind((host, port))
        return True
    except OSError:
        return False
    finally:
        deneme.close()


# ---------------------------------------------------------------------------
# durum motoru — tek gerçek kaynak, hem HTTP hem Socket.IO buradan okur
# ---------------------------------------------------------------------------
class Durum:
    def __init__(self):
        self.kilit = threading.Lock()
        self.calisiyor = False
        self.baslangic = None
        self.tur = 0
        self.ajanlar = self._tohum_ajan()
        self.istek = 0
        self.basarisiz = 0
        self.kuyruk = []
        self.platformlar = {
            "whatsapp": {"basari": 0, "toplam": 0},
            "instagram": {"basari": 0, "toplam": 0},
            "tiktok": {"basari": 0, "toplam": 0},
            "facebook": {"basari": 0, "toplam": 0},
            "x": {"basari": 0, "toplam": 0},
        }
        self.diller = {"tr": 0, "en": 0, "de": 0}

    def _tohum_ajan(self):
        # 1200 ajan: 24'i aktif, kalanı bekleme/hata karışımı. Kimlik üretmiyoruz;
        # yalnızca sayısal durum, çünkü panelin istediği de bu.
        durum = {"aktif": AJAN_AKTIF, "bosta": AJAN_TOPLAM - AJAN_AKTIF - 37,
                 "hata": 25, "kuyruk": 12, "uretilen": 0, "tuketilen": 0}
        return durum

    def kanal_olculum(self):
        with self.kilit:
            self.tur += 1
            hata_orani = self.ajanlar["hata"] / max(1, AJAN_TOPLAM)
            olcu = {
                "whatsapp_rate": round(18 + random.random() * 26, 2),   # simule mesaj/h
                "cpu": round(22 + random.random() * 34, 2),
                "ram": round(31 + random.random() * 28, 2),
                "ai_score": round(78 + random.random() * 19, 2),
                "smda_success": round(88 - hata_orani * 100 + random.random() * 8, 2),
                "cross_delay": round(1.4 + random.random() * 4.2, 2),
                "errors": round(self.basarisiz + hata_orani * 30, 2),
                "trm_sync": round(62 + random.random() * 35, 2),
            }
            self.diller["tr"] += random.randint(3, 14)
            self.diller["en"] += random.randint(1, 6)
            self.diller["de"] += random.randint(0, 3)
            for ad, p in self.platformlar.items():
                ates = random.random()
                if ates > 0.12:
                    p["basari"] += 1
                p["toplam"] += 1
            self.ajanlar["uretilen"] += random.randint(2, 9)
            self.ajanlar["tuketilen"] += random.randint(1, 8)
            if set(olcu) != set(KANALLAR):
                raise RuntimeError("osiloskop kanallari panel sozlesmesinden sapti")
            return {k: float(olcu[k]) for k in KANALLAR}

    def ozet(self):
        with self.kilit:
            toplam = self.ajanlar["uretilen"] + self.ajanlar["tuketilen"]
            return {
                "toplam_ajan": AJAN_TOPLAM,
                "aktif_ajan": self.ajanlar["aktif"],
                "bosta_ajan": self.ajanlar["bosta"],
                "hata_ajan": self.ajanlar["hata"],
                "kuyruk": self.ajanlar["kuyruk"],
                "uretilen": self.ajanlar["uretilen"],
                "tuketilen": self.ajanlar["tuketilen"],
                "istek": self.istek,
                "basarisiz": self.basarisiz,
                "hata_orani": round(self.basarisiz / max(1, self.istek + toplam), 4),
                "isi_calisiyor": self.calisiyor,
                "tur": self.tur,
                "calisma_sn": round(time.time() - self.baslangic, 1) if self.baslangic else 0,
            }

    def platform_yuzde(self):
        with self.kilit:
            return {ad: round(100.0 * p["basari"] / max(1, p["toplam"]), 2)
                    for ad, p in self.platformlar.items()}


DURUM = Durum()
UYGULAMA = Flask(__name__, static_folder=None)
SOKET = SocketIO(UYGULAMA, async_mode=ASYNC_MODE, cors_allowed_origins="*",
                 logger=False, engineio_logger=False)
LOG_TAMPO = []          # son N satır; yeni bağlanan istemci bunları alır
LOG_KILIT = threading.Lock()
CLIENT_COUNT = 0        # connect/disconnect ile tutulan kendi sayacımız
CLIENT_KILIT = threading.Lock()


def client_sayisi(degisim=0):
    global CLIENT_COUNT
    with CLIENT_KILIT:
        CLIENT_COUNT = max(0, CLIENT_COUNT + degisim)
        return CLIENT_COUNT


def logla(mesaj: str, seviye: str = "info") -> str:
    satir = f"[{_simdi()}] [{seviye.upper()}] {mesaj}"
    with LOG_KILIT:
        LOG_TAMPO.append({"zaman": _simdi(), "seviye": seviye, "metin": mesaj})
        del LOG_TAMPO[:-200]
    print(satir, flush=True)
    SOKET.emit("console_log", {"zaman": _simdi(), "seviye": seviye, "metin": mesaj})
    return satir


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
@UYGULAMA.after_request
def _basliklar(yanit):
    # file:// ile açılan panel de erişebilsin; Credentials gönderilmiyor, cookie yok.
    yanit.headers["Access-Control-Allow-Origin"] = request.headers.get("Origin", "*")
    yanit.headers["Access-Control-Allow-Headers"] = "Content-Type"
    yanit.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    yanit.headers["Cache-Control"] = "no-store"
    return yanit


@UYGULAMA.get("/")
@UYGULAMA.get("/panel")
def panel():
    try:
        return send_file(str(panel_yolu()), mimetype="text/html; charset=utf-8")
    except FileNotFoundError as hata:
        return jsonify({"ok": False, "hata": str(hata)}), 404


@UYGULAMA.get("/health")
def saglik():
    ozet = DURUM.ozet()
    return jsonify({"ok": True, "hizmet": HIZMET, "surum": "1.0",
                    "socketio": ASYNC_MODE, "bagli_istemci": client_sayisi(),
                    "panel_dosyasi": panel_yolu().name, "port": UYGULAMA.config.get("TRM_PORT"),
                    **{k: ozet[k] for k in ("aktif_ajan", "toplam_ajan", "kuyruk", "isi_calisiyor")}})


@UYGULAMA.get("/metrics/realtime")
def metrik_gercekzamanli():
    return jsonify({"ok": True, "zaman": _simdi(),
                    "metrics": DURUM.kanal_olculum(), "ozet": DURUM.ozet()})


@UYGULAMA.get("/metrics/multilang")
def metrik_cokdilli():
    with DURUM.kilit:
        sayilar = dict(DURUM.diller)
    return jsonify({"ok": True, "counts": {"tr_count": sayilar["tr"], "en_count": sayilar["en"],
                                           "de_count": sayilar["de"]},
                    "metrics": DURUM.kanal_olculum()})


@UYGULAMA.post("/api/system/start")
def sistem_ac():
    with DURUM.kilit:
        ilk = not DURUM.calisiyor
        DURUM.calisiyor = True
        DURUM.baslangic = DURUM.baslangic or time.time()
    if ilk:
        logla("Volkan 001 ajanı başlatıldı: 1200 ajan sıraya girdi (24 aktif).", "ok")
    return jsonify({"ok": True, "durum": "calisiyor", "ilk": ilk, **DURUM.ozet()})


@UYGULAMA.post("/api/system/stop")
def sistem_kapat():
    with DURUM.kilit:
        DURUM.calisiyor = False
    logla("Sistem durduruldu; ajan kuyruğu donduruldu, dışarı hiçbir şey gönderilmedi.", "warn")
    return jsonify({"ok": True, "durum": "durduruldu", **DURUM.ozet()})


@UYGULAMA.post("/panel/social/run")
def sosyal_ko():
    """Panelin SMDA düğmesi. BİLİNÇLİ olarak yalnızca simülasyon: hiçbir sağlayıcıya
    bağlanmaz, hiçbir numara/kullanıcıya hiçbir şey göndermez. Yanıt biçimi panelin
    beklediğiyle aynıdır (success_posts/total_posts/batch_id/errors)."""
    veri = request.get_json(silent=True) or {}
    kuru = bool(veri.get("dry_run", True))
    adet = max(1, min(int(veri.get("max_products") or 3), 10))
    basarili = sum(1 for _ in range(adet) if random.random() > 0.15)
    hatalar = [] if basarili == adet else ["simulasyon: %d kanal kotu sonuc" % (adet - basarili)]
    with DURUM.kilit:
        DURUM.istek += adet
        DURUM.basarisiz += adet - basarili
    batch = "sim-" + datetime.now().strftime("%Y%m%d-%H%M%S")
    logla(f"SMDA {batch}: {basarili}/{adet} (KURU/{'dry' if kuru else 'istek'}) — "
          "gerçek gönderim YOK, bu uç bilinçli olarak dışarı paket çıkarmıyor.",
          "warn" if not kuru else "ok")
    return jsonify({"batch_id": batch, "status": "completed (simulation)",
                    "dagitim": "yok", "dry_run": kuru,
                    "success_posts": basarili, "total_posts": adet, "errors": hatalar})


@UYGULAMA.get("/api/agents")
def ajanlar():
    return jsonify({"ok": True, **DURUM.ozet()})


@UYGULAMA.get("/api/platform-success")
def platform_basari():
    return jsonify({"ok": True, "yuzde": DURUM.platform_yuzde()})


# ---------------------------------------------------------------------------
# WhatsApp (resmî Meta Cloud API) — durum / kuru test / çift anahtarlı gönderim
# ---------------------------------------------------------------------------
def _wa_kisi(sonuc):
    """Panel loglarına ve Socket.IO'ya inecek daraltılmış sözlük. Ham numara ve
    token burada yoktur; onizleme modül tarafından zaten maskelenir."""
    izinli = ("ok", "mod", "zorlanmis_kuru", "numara_maske", "sablon", "dil",
              "sablon_kategori", "opt_in_kaynagi", "etiket", "ret_kodu", "sebep",
              "alt_baslik", "http", "mesaj_id", "durum", "deneme", "izin", "zaman")
    kis = {k: sonuc[k] for k in izinli if k in sonuc}
    if isinstance(sonuc.get("onizleme"), dict):
        kis["onizleme"] = sonuc["onizleme"]
    return kis


def _wa_istek(veri):
    """Gövdeden ortak alanları okur; hem İngilizce hem Türkçe anahtar adı kabul."""
    return (veri.get("to") or veri.get("numara"),
            veri.get("template_name") or veri.get("sablon"),
            veri.get("parameters") or veri.get("param") or [],
            str(veri.get("dil") or "tr"), bool(veri.get("denetle_sablon")))


@UYGULAMA.get("/api/whatsapp/status")
def whatsapp_durum():
    if not WA_ACTIVE:
        return jsonify({"ok": False, "hizmet": HIZMET, "ret_kodu": "modul_yok",
                        "sebep": WA_HATA}), 503
    return jsonify({"ok": True, "hizmet": HIZMET, "modul": "gonderim_whatsapp",
                    "sozlesme": {
                        "kurallar": "APPROVED şablon + opt-in defteri (Meta politikası)",
                        "cift_anahtar": "dry_run=false + %s=%s" % (ALAN_IZIN, IZIN_DEGERI),
                        "toplu_gonderim": "yok — tek çağrı, tek alıcı"},
                    **WhatsAppGonderici().durum()})


@UYGULAMA.post("/api/whatsapp/test")
def whatsapp_kuru_test():
    """HER ZAMAN kuru. Gövdeden dry_run=false gelse bile yok sayılır: bu uç Meta'ya
    paket göndermez, yalnızca kapıları dener ve şablon yükünü gösterir."""
    if not WA_ACTIVE:
        return jsonify({"ok": False, "ret_kodu": "modul_yok", "sebep": WA_HATA}), 503
    to, sablon, paramlar, dil, canli = _wa_istek(request.get_json(silent=True) or {})
    try:
        sonuc = WhatsAppGonderici().gonder(to, sablon, paramlar, dil=dil, dry_run=True,
                                           canli_sablon_denetimi=canli,
                                           etiket="panel-kuru-test")
    except GonderimHatasi as hata:
        logla("WhatsApp kuru test kapıdan döndü: %s" % hata.kod, "warn")
        return jsonify(hata.sozluk()), 400
    kis = _wa_kisi(sonuc)
    SOKET.emit("whatsapp_send_result", kis)
    logla("WhatsApp kuru test: %s / %s — dışarı paket gitmedi" % (sonuc["mod"], sablon), "ok")
    return jsonify({"ok": True, "sonuc": kis})


@UYGULAMA.post("/api/whatsapp/send")
def whatsapp_gonder():
    """Gerçek gönderim ucu. ÇİFT ANAHTAR: gövdeden dry_run=false gelmeli VE sunucu
    ortamında TRM_WHATSAPP_GONDERIM_IZNI=ACIK olmalı. Biri eksikse modül paketi
    göndermez ve yanıt zorlanmis_kuru:true döner — bu bir arıza değil, kapının
    kendisidir."""
    if not WA_ACTIVE:
        return jsonify({"ok": False, "ret_kodu": "modul_yok", "sebep": WA_HATA}), 503
    veri = request.get_json(silent=True) or {}
    to, sablon, paramlar, dil, canli = _wa_istek(veri)
    kuru = True if veri.get("dry_run") is None else bool(veri.get("dry_run"))
    try:
        sonuc = WhatsAppGonderici().gonder(to, sablon, paramlar, dil=dil, dry_run=kuru,
                                           canli_sablon_denetimi=canli,
                                           etiket=str(veri.get("etiket") or "panel"))
    except GonderimHatasi as hata:
        logla("WhatsApp gönderimi kapıdan döndü: %s" % hata.kod, "warn")
        return jsonify(hata.sozluk()), 400
    kis = _wa_kisi(sonuc)
    SOKET.emit("whatsapp_send_result", kis)
    canli_basarili = sonuc.get("ok") and sonuc.get("mod") == "gercek"
    with DURUM.kilit:
        DURUM.platformlar["whatsapp"]["toplam"] += 1
        if canli_basarili:
            DURUM.platformlar["whatsapp"]["basari"] += 1
    logla("WhatsApp %s: %s / %s%s" % (
        sonuc["mod"], sonuc.get("numara_maske"), sablon,
        "" if not sonuc.get("zorlanmis_kuru") else " (izin kapalı, kuru moda çekildi)"),
        "ok" if canli_basarili else "warn")
    return jsonify({"ok": bool(sonuc.get("ok")), "sonuc": kis}), (200 if sonuc.get("ok") else 502)


# ---------------------------------------------------------------------------
# Socket.IO
# ---------------------------------------------------------------------------
@SOKET.on("connect")
def baglan():
    sayi = client_sayisi(+1)
    logla("İstemci bağlandı (açık bağlantı: %d); son konsol geçmişi iletildi." % sayi, "ok")
    with LOG_KILIT:
        gecmis = list(LOG_TAMPO[-50:])
    SOKET.emit("console_history", {"satirlar": gecmis})
    SOKET.emit("agent_flow", DURUM.ozet())
    SOKET.emit("platform_success", {"yuzde": DURUM.platform_yuzde()})
    return {"ok": True, "hizmet": HIZMET}


@SOKET.on("disconnect")
def ayrilma():
    client_sayisi(-1)


@SOKET.on("test_run_start")
def test_kos(veri=None):
    """test_agent.py ve panel düğmesi aynı olayı kullanır; hedef listesi YOKTUR ve
    bu olay da hiçbir yere mesaj göndermez — yalnızca adım adım simülasyon üretir."""
    SOKET.start_background_task(simule_gonderim_hatlari)
    logla("test_run_start alındı: simülasyon akışı başladı (gerçek çıkış yok).", "warn")
    return {"ok": True, "mod": "simulasyon", "gonderim": "yok"}


@SOKET.on("ping")
def _yoksama(data=None):
    return {"ok": True, "zaman": _simdi()}


def simule_gonderim_hatlari(adet=6):
    """Bir gönderim turunu adım adım taklit eder: hazırlanıyor -> kuyruk -> sonuç.
    Adres/numara yoktur ve yoktur; yalnızca yer sayaçtır."""
    for i in range(1, adet + 1):
        hata = random.random() < 0.18
        durum = "HATA" if hata else "BASARILI"
        SOKET.emit("test_run", {"tur": i, "durum": durum.lower(),
                                "kanal": random.choice(["whatsapp", "instagram", "tiktok"]),
                                "icerik": random.choice(["metin", "gorsel", "video"]),
                                "simule": True, "gonderim": "yok"})
        logla(f"tur {i}: {durum} (simülasyon; dışarı paket gitmedi)", "err" if hata else "ok")
        with DURUM.kilit:
            DURUM.istek += 1
            DURUM.basarisiz += 1 if hata else 0
        time.sleep(0.6)
    SOKET.emit("test_run", {"tur": adet, "durum": "tamamlandi", "simule": True})


def telemetri_dongusu(aralik_sn=2.0):
    while True:
        try:
            olcu = DURUM.kanal_olculum()
            ozet = DURUM.ozet()
            with DURUM.kilit:
                diller = dict(DURUM.diller)
            # Panel updateOsilloscopesAndCounters() tek nesnede hem 8 kanalı hem de
            # *_ajan sayilarini okur; bu yuzden ajan alanlari metrics icine gomulur.
            metrikler = dict(olcu)
            metrikler["active_agents"] = ozet["aktif_ajan"]
            metrikler["queue_agents"] = ozet["kuyruk"]
            metrikler["error_agents"] = ozet["hata_ajan"]
            metrikler["total_agents"] = ozet["toplam_ajan"]
            SOKET.emit("metrics_update", {"metrics": metrikler,
                                          "multilang": {"tr_count": diller["tr"],
                                                        "en_count": diller["en"],
                                                        "de_count": diller["de"]}})
            SOKET.emit("agent_flow", DURUM.ozet())
            if DURUM.tur % 4 == 0:
                SOKET.emit("platform_success", {"yuzde": DURUM.platform_yuzde()})
        except Exception as hata:      # tek istemci hatası tüm akışı öldürmesin
            print(f"[UYARI] telemetri: {type(hata).__name__}: {hata}", flush=True)
        time.sleep(aralik_sn)


# ---------------------------------------------------------------------------
# başlatma
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(prog="server.py",
                                 description="TRM Beşli Panel yerel Socket.IO sunucusu.")
    ap.add_argument("--host", default="127.0.0.1",
                    help="varsayılan 127.0.0.1; 0.0.0.0 için --disa-acik gerekir")
    ap.add_argument("--port", type=int, default=None,
                    help=f"port (varsayılan {VARSAYILAN_PORT}; doluyken {PORT_YEDEKLERI} denenir)")
    ap.add_argument("--aralik-sn", type=float, default=2.0, help="telemetri periyodu")
    ap.add_argument("--disa-acik", action="store_true",
                    help="host'un ağı açmasını onaylıyorum (bu sunucuda sır yok ama "
                         "düğmelere herkes basabilir olur)")
    secim = ap.parse_args(argv)

    host = secim.host.strip()
    if host not in LOOPBACK and not secim.disa_acik:
        print(f"[RED] host='{host}' ağı açar; onay için --disa-acik verin. "
              "Yerel kullanım için --host 127.0.0.1 yeter.")
        return 2

    adaylar = [secim.port] if secim.port else list(PORT_YEDEKLERI)
    port = None
    for p in adaylar:
        if port_bos_mu(host, p):
            port = p
            break
        print(f"[{p}] portu dolu, sıradaki adaya geçiliyor...")
    if port is None:
        print("[HATA] Hiçbir aday portta bağlanılamadı: %s. "
              "Elle ver: python server.py --port 5090" % ", ".join(map(str, adaylar)))
        return 3

    UYGULAMA.config["TRM_PORT"] = port
    try:
        yol = panel_yolu()
    except FileNotFoundError as hata:
        print(f"[HATA] {hata}")
        return 4

    cizgi = "=" * 68
    print(cizgi)
    print(f"  TRM KÜRESEL BEŞLİ PANELİ — sunucu  (host={host} port={port})")
    print(f"  Panel           : http://127.0.0.1:{port}/")
    print(f"  API sağlık       : http://127.0.0.1:{port}/health")
    print(f"  Socket.IO        : http://{host}:{port}  (metrics_update + 4 yeni olay)")
    print(f"  Pano dosyası     : {yol.name}")
    print("  SMDA dağıtımı      : SADECE SİMÜLASYON — dışarı tek paket gitmez")
    if not WA_ACTIVE:
        print(f"  WhatsApp kanalı    : YÜKLENEMEDİ ({WA_HATA}) — üç uç 503 döner")
    else:
        wa = WhatsAppGonderici()
        print("  WhatsApp kanalı    : %s | izin=%s | opt-in=%d | APPROVED şablon=%d" % (
            "hazır" if wa.hazir_mi() else "eksik kurulum (" + ",".join(wa.eksikler()) + ")",
            "ACIK" if wa.izin_acik_mi() else "KAPALI",
            len(opt_in_defteri()),
            wa.durum()["onayli_sablon"]))
        print("                     çift anahtar olmadan (dry_run=false + "
              "TRM_WHATSAPP_GONDERIM_IZNI=ACIK) tek bayrak dışarı çıkmaz")
    print(cizgi)

    SOKET.start_background_task(telemetri_dongusu, secim.aralik_sn)
    SOKET.run(UYGULAMA, host=host, port=port, debug=False, allow_unsafe_werkzeug=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
