#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Resmî Meta WhatsApp Cloud API gönderici modülü.

NE YAPAR
  * Tek bir alıcıya, Meta Business Manager'da DURUMU APPROVED olan bir şablonu
    `POST https://graph.facebook.com/{surum}/{phone_number_id}/messages` ile gönderir.
  * Şablon adını, dil kodunu ve gövde değişkenlerini yerel şablon defterine
    (data/whatsapp_sablonlari.json) karşı doğrular; değişken sayısı, uzunluk veya
    satır kuralı tutmazsa istek Meta'ya HİÇ gitmez.
  * Alıcıyı opt-in defterine (data/whatsapp_opt_in.json) karşı doğrular. Defterde
    numaranın kendisi değil SHA-256 izi durur; böylece dosya sızsa da numara sızmez.
  * Gönderimlerin yerel kaydını (data/whatsapp_gonderim_kayitlari.jsonl) maskeli
    numarayla tutar. Yanıttaki `onizleme` içindeki alıcı da maskelenir; ham sayı
    yalnızca Meta'ya giden HTTP gövdesinde bulunur.

NE YAPMAZ (bilerek)
  * Sır değeri yazdırmaz, loglamaz, dosyaya koymaz. Token yalnızca ortam
    değişkeninden okunur ve dışarı yalnızca Authorization başlığında gider.
  * Toplu/liste gönderim yapmaz: tek çağrı = tek alıcı. Kitleye otomatik tanıtım
    yayını bu modülün tasarımında yoktur.
  * Sahte insan gecikmesi, tikelleme, tarayıcı taklidi, oturum döndürme veya
    inceleme-atlatma kancağı içermez. 429 gelirse Meta'nın kendi Retry-After
    başlığına bir kez uyulur; o kadar.
  * Kuru koşum (dry_run) VARSAYILANDIR. Gerçek paket çıkması için iki şey birlikte
    gerekir: çağıranın `dry_run=False` demesi VE ortamda
    TRM_WHATSAPP_GONDERIM_IZNI=ACIK bulunması. İkincisi yoksa istek kuru-moduna
    çekilir ve yanıtta `zorlanmis_kuru: true` yazar.

Ortam değişkenleri (adlarını görmek güvenli, değerleri asla):
  WHATSAPP_API_TOKEN            resmî kalıcı token            [ZORUNLU]
  WHATSAPP_PHONE_NUMBER_ID      WABA telefon numarası kimliği [ZORUNLU]
  WHATSAPP_BUSINESS_ACCOUNT_ID  şablon durumunu canlı sorgulamak için [opsiyonel]
  TRM_GRAPH_API_VERSION         varsayılan v26.0
  TRM_WHATSAPP_GONDERIM_IZNI    tam olarak ACIK ise gerçek gönderime izin
  TEST_HEDEF_NUMARA             --canli-test'in TEK hedef numarası (yalnız buradan
                                okunur; komut satırından hedef verilemez)
  TRM_MOCK_GRAPH_TABAN          test modunda API tabanı; YALNIZCA http://127.0.0.1
                                veya http://localhost kabul edilir (ör. mock sunucu)

Başlatma:
  python gonderim_whatsapp.py --durum
  python gonderim_whatsapp.py --test
  python gonderim_whatsapp.py --opt-in-ekle 05551112233 --ad "Ali" --kaynak form
  python gonderim_whatsapp.py --kuru --to 05551112233 --sablon imece_basvuru_ozet \
      --param Ali --param "12 Kasım"
  $env:TEST_HEDEF_NUMARA="+90..."; $env:TRM_WHATSAPP_GONDERIM_IZNI="ACIK"
  python gonderim_whatsapp.py --canli-test --sablon ariz_ped_tanitim \
      --param "Muhatap" --param "Urun" --param "https://..."   # Runbook 35.12 R-B/8
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:                     # --test ve --durum ağa ihtiyaç duymaz
    requests = None

KOK = Path(__file__).resolve().parent
DATA = KOK / "data"
OPT_IN_YOLU = DATA / "whatsapp_opt_in.json"
SABLON_YOLU = DATA / "whatsapp_sablonlari.json"
KAYIT_YOLU = DATA / "whatsapp_gonderim_kayitlari.jsonl"
# Kalıcı kill-switch: bu dosya varken hiçbir gerçek gönderim yapılamaz.
KILIT_YOLU = KOK / "config" / "whatsapp_devre_disi.kilit"

GRAPH_TABAN = "https://graph.facebook.com"
VARSAYILAN_SURUM = "v26.0"

ALAN_TOKEN = "WHATSAPP_API_TOKEN"
ALAN_TELEFON = "WHATSAPP_PHONE_NUMBER_ID"
ALAN_WABA = "WHATSAPP_BUSINESS_ACCOUNT_ID"
ALAN_SURUM = "TRM_GRAPH_API_VERSION"
ALAN_IZIN = "TRM_WHATSAPP_GONDERIM_IZNI"
ALAN_HEDEF = "TEST_HEDEF_NUMARA"
ALAN_MOCK_TABAN = "TRM_MOCK_GRAPH_TABAN"
IZIN_DEGERI = "ACIK"

_MOCK_TABAN_RE = re.compile(r"^http://(127\.0\.0\.1|localhost)(:\d+)?$")

PARAM_EN_FAZLA = 256
MAX_ISTEK_BEDENI = 64 * 1024

# JSONL kayıt kapısı: 9-15 hane yan yana = ham numara şüphesi (fail-closed mask).
_HAM_SAYI_RE = re.compile(r"\d{9,15}")


class GonderimHatasi(Exception):
    """Kapıdan dönen reddedilmiş gönderim. `kod` makinece okunabilir sebep."""

    def __init__(self, kod, mesaj):
        super().__init__(mesaj)
        self.kod = kod
        self.mesaj = mesaj

    def sozluk(self):
        return {"ok": False, "ret_kodu": self.kod, "sebep": self.mesaj}


def _simdi() -> str:
    return datetime.now().isoformat(timespec="seconds")


def iz_deger(deger: str) -> str:
    """Numaranın defterdeki izi. Ham değer hiçbir yere yazılmaz."""
    return hashlib.sha256(("trm-wa-optin:" + deger).encode("utf-8")).hexdigest()


def numara_normalize(deger) -> str:
    """05551112233 / +90 555 111 22 33 / 5551112233 -> 905551112233."""
    if deger is None:
        raise GonderimHatasi("girdi_yok", "numara verilmemiş")
    rakam = re.sub(r"\D", "", str(deger))
    if rakam.startswith("00"):
        rakam = rakam[2:]
    if rakam.startswith("0") and len(rakam) == 11:
        rakam = "90" + rakam[1:]
    elif len(rakam) == 10 and rakam.startswith("5"):
        rakam = "90" + rakam
    elif len(rakam) == 11 and rakam.startswith("5"):
        rakam = "90" + rakam[1:]
    if not (10 <= len(rakam) <= 15):
        raise GonderimHatasi("numara_gecersiz", "E.164 sayısına çevrilemedi")
    return rakam


def numara_maskele(rakam: str) -> str:
    """555 *** ** **33 — kayıtlarda ve yanıtlarda yalnızca bu görünür."""
    ulusal = rakam[2:] if rakam.startswith("90") and len(rakam) == 12 else rakam
    if len(ulusal) < 6:
        return "***"
    return f"{ulusal[:3]} *** ** **{ulusal[-2:]}"


def _json_oku(yol: Path, varsayilan):
    try:
        with open(yol, encoding="utf-8") as dosya:
            return json.load(dosya)
    except (OSError, ValueError):
        return varsayilan


def sablon_defteri(yol: Path = SABLON_YOLU) -> dict:
    ham = _json_oku(yol, {})
    harita = {}
    for k in ham.get("sablonlar") or []:
        ad = str(k.get("ad", "")).strip().lower()
        if not ad:
            continue
        dil = str(k.get("dil", "tr")).strip().lower()
        harita[(ad, dil)] = {"durum": str(k.get("durum", "")).upper(),
                             "degisken_sayisi": int(k.get("degisken_sayisi") or 0),
                             "kategori": str(k.get("kategori", "")).upper()}
    return harita


def opt_in_defteri(yol: Path = OPT_IN_YOLU) -> dict:
    ham = _json_oku(yol, {})
    izler = {}
    for k in ham.get("kayitlar") or []:
        iz = str(k.get("hash", "")).strip().lower()
        if iz:
            izler[iz] = k
    return izler


def opt_in_ekle(numara, ad="", kaynak="yazili", yol: Path = OPT_IN_YOLU):
    """Deftere tek kayıt: yalnızca iz + maskeli numara. Ham numara yazılmaz."""
    rakam = numara_normalize(numara)
    ham = _json_oku(yol, {"kayitlar": []})
    if not isinstance(ham, dict):
        ham = {"kayitlar": []}
    kayitlar = ham.get("kayitlar") or []
    iz = iz_deger(rakam)
    var_mi = any(str(k.get("hash", "")).lower() == iz for k in kayitlar)
    if not var_mi:
        kayitlar.append({"hash": iz, "numara_maske": numara_maskele(rakam),
                         "ad": str(ad or "")[:60],
                         "onay_kaynagi": str(kaynak or "")[:40],
                         "onay_tarihi": _simdi()[:10]})
        ham["kayitlar"] = kayitlar
        yol.parent.mkdir(parents=True, exist_ok=True)
        with open(yol, "w", encoding="utf-8") as dosya:
            json.dump(ham, dosya, ensure_ascii=False, indent=2)
    return {"eklendi": not var_mi, "numara_maske": numara_maskele(rakam)}


def alan_durumu(ad: str) -> dict:
    """Bir ortam alanını DEĞERİNİ GÖSTERMEDEN raporlar: dolu/boş + uzunluk + iz öneki."""
    deger = os.environ.get(ad) or ""
    return {"alan": ad, "durum": "dolu" if deger else "bos", "uzunluk": len(deger),
            "iz": hashlib.sha256(deger.encode("utf-8")).hexdigest()[:8] if deger else ""}


class WhatsAppGonderici:
    """Cloud API istemcisi. Ağ çağrısı yalnızca tüm kapılar geçilip
    dry_run=False ve ortam izni verildiğinde yapılır."""

    def __init__(self, token=None, phone_number_id=None, *, surum=None, waba_id=None,
                 oturum=None, opt_in_yolu=None, sablon_yolu=None, kayit_yolu=None,
                 kilit_yolu=None, zaman_asimi=12.0):
        self.token = (token if token is not None else os.environ.get(ALAN_TOKEN, "")).strip()
        self.phone_number_id = (phone_number_id if phone_number_id is not None
                                else os.environ.get(ALAN_TELEFON, "")).strip()
        self.waba_id = (waba_id if waba_id is not None
                        else os.environ.get(ALAN_WABA, "")).strip()
        self.surum = (surum or os.environ.get(ALAN_SURUM) or VARSAYILAN_SURUM).strip()
        mock_taban = (os.environ.get(ALAN_MOCK_TABAN) or "").strip().rstrip("/")
        # Fail-closed: token'ın localhost dışına yönlendirilmesine izin verilmez.
        if mock_taban and not _MOCK_TABAN_RE.match(mock_taban):
            raise GonderimHatasi("mock_taban_gecersiz",
                                 f"{ALAN_MOCK_TABAN} yalnızca http://127.0.0.1 veya "
                                 "http://localhost olabilir")
        self.taban = mock_taban or GRAPH_TABAN
        self.uc = f"{self.taban}/{self.surum}/{self.phone_number_id}/messages"
        self.zaman_asimi = float(zaman_asimi)
        self.oturum = oturum or (requests.Session() if requests else None)
        self.opt_in_yolu = Path(opt_in_yolu) if opt_in_yolu else OPT_IN_YOLU
        self.sablon_yolu = Path(sablon_yolu) if sablon_yolu else SABLON_YOLU
        self.kayit_yolu = Path(kayit_yolu) if kayit_yolu else KAYIT_YOLU
        self.kilit_yolu = Path(kilit_yolu) if kilit_yolu else KILIT_YOLU

    def eksikler(self):
        eksik = []
        if not self.token:
            eksik.append(ALAN_TOKEN)
        if not self.phone_number_id:
            eksik.append(ALAN_TELEFON)
        if self.oturum is None:
            eksik.append("requests (pip install -r requirements-server.txt)")
        return eksik

    def hazir_mi(self) -> bool:
        return not self.eksikler()

    def izin_acik_mi(self) -> bool:
        return (os.environ.get(ALAN_IZIN) or "").strip() == IZIN_DEGERI

    def durum(self) -> dict:
        defter = sablon_defteri(self.sablon_yolu)
        return {"hazir": self.hazir_mi(), "eksik_alanlar": self.eksikler(),
                "api_surumu": self.surum, "gercek_gonderim_izni": self.izin_acik_mi(),
                "whatsapp_kilitli": self.kilit_yolu.exists(),
                "alanlar": [alan_durumu(ALAN_TOKEN), alan_durumu(ALAN_TELEFON),
                            alan_durumu(ALAN_WABA), alan_durumu(ALAN_IZIN)],
                "opt_in_kaydi": len(opt_in_defteri(self.opt_in_yolu)),
                "onayli_sablon": sum(1 for v in defter.values() if v["durum"] == "APPROVED"),
                "toplam_sablon_kaydi": len(defter)}

    def sablon_bilgisi(self, ad, dil="tr"):
        harita = sablon_defteri(self.sablon_yolu)
        anahtar = (str(ad).strip().lower(), str(dil).strip().lower())
        return (harita.get(anahtar) or harita.get((anahtar[0], "tr"))), anahtar

    def sablon_onayli_mi(self, ad, dil="tr", canli_denetim=False):
        bilgi, anahtar = self.sablon_bilgisi(ad, dil)
        if bilgi is None:
            raise GonderimHatasi(
                "sablon_kaydi_yok",
                f"{anahtar[0]}/{anahtar[1]} yerel şablon defterinde yok; önce Business "
                "Manager'da onaylatıp deftere ekleyin")
        if bilgi["durum"] != "APPROVED":
            raise GonderimHatasi(
                "sablon_onaysiz",
                f"şablon durumu {bilgi['durum'] or 'BELIRSIZ'}; Meta onaylı olmayan şablon "
                "gönderilemez")
        if canli_denetim and self.waba_id:
            durum = self.sablon_durumu_canli(anahtar[0], anahtar[1])
            if durum and durum != "APPROVED":
                raise GonderimHatasi("sablon_canli_onaysiz",
                                     f"Meta canlı durumu {durum}; gönderim reddedildi")
        return bilgi

    def sablon_durumu_canli(self, ad, dil="tr"):
        """WABA şablon listesinden durumu okur (salt-okunur GET). Kimlik yoksa None."""
        if not (self.waba_id and self.token and self.oturum is not None):
            return None
        try:
            yanit = self.oturum.get(
                f"{self.taban}/{self.surum}/{self.waba_id}/message_templates",
                headers={"Authorization": f"Bearer {self.token}"},
                params={"limit": 250}, timeout=self.zaman_asimi)
        except Exception:
            return None
        if yanit.status_code != 200:
            return None
        for t in (yanit.json().get("data") or []):
            if str(t.get("name", "")).lower() == ad.lower():
                return str(t.get("status", "")).upper()
        return None

    def opt_in_denetimi(self, rakam):
        kayit = opt_in_defteri(self.opt_in_yolu).get(iz_deger(rakam))
        if kayit is None:
            raise GonderimHatasi(
                "opt_in_yok",
                "alıcı opt-in defterinde yok; Meta politikası gereği açık onay alınmadan "
                "mesaj gönderilemez (--opt-in-ekle ile kaydedin)")
        return kayit

    def sablon_yuk(self, to_number, template_name, parameters, dil, bilgi):
        params = parameters or []
        if isinstance(params, (str, bytes)):
            params = [params]
        params = list(params)
        if len(params) != bilgi["degisken_sayisi"]:
            raise GonderimHatasi("degisken_sayisi",
                                 f"şablon {bilgi['degisken_sayisi']} değişken bekliyor, "
                                 f"{len(params)} verildi")
        bilesenler = []
        for p in params:
            metin = "" if p is None else str(p)
            if "\n" in metin or "\r" in metin:
                raise GonderimHatasi("degisken_bicimi",
                                     "şablon değişkeni satır atlaması taşıyamaz")
            if len(metin) > PARAM_EN_FAZLA:
                raise GonderimHatasi("degisken_uzun",
                                     f"değişken {PARAM_EN_FAZLA} karakteri aşıyor")
            bilesenler.append({"type": "text", "text": metin})
        govde = {"messaging_product": "whatsapp", "recipient_type": "individual",
                 "to": to_number, "type": "template",
                 "template": {"name": template_name,
                              "language": {"code": dil},
                              "components": ([{"type": "body", "parameters": bilesenler}]
                                             if bilesenler else [])}}
        if len(json.dumps(govde, ensure_ascii=False).encode("utf-8")) > MAX_ISTEK_BEDENI:
            raise GonderimHatasi("yuk_cok_buyuk", "istek gövdesi sınırın üstünde")
        return govde

    def gonder(self, to, template_name, parameters=None, *, dil="tr", dry_run=None,
               canli_sablon_denetimi=False, etiket=""):
        """Tek alıcıya tek şablon. Yanıt her zaman sözlük; kapıdan dönerse
        GonderimHatasi fırlar (çağıran taraf .sozluk() ile çevirir)."""
        if self.kilit_yolu.exists():
            raise GonderimHatasi(
                "whatsapp_devre_disi",
                "WhatsApp gönderimi kalıcı kilit ile devre dışı "
                f"({self.kilit_yolu.name}); kilit dosyası kaldırılmadan hiçbir "
                "mesaj gönderilemez")
        if isinstance(to, (list, tuple, set)):
            raise GonderimHatasi("toplu_yasak",
                                 "liste/toplu gönderim desteklenmez; çağrı başına tek alıcı")
        rakam = numara_normalize(to)
        kayit = self.opt_in_denetimi(rakam)
        bilgi = self.sablon_onayli_mi(template_name, dil, canli_sablon_denetimi)
        govde = self.sablon_yuk(rakam, template_name, parameters, dil, bilgi)

        kuru = True if dry_run is None else bool(dry_run)
        zorlanmis = False
        if not kuru and not self.izin_acik_mi():
            kuru, zorlanmis = True, True

        sonuc = {"ok": True, "mod": "kuru" if kuru else "gercek",
                 "zorlanmis_kuru": zorlanmis, "numara_maske": numara_maskele(rakam),
                 "sablon": template_name, "dil": dil,
                 "sablon_kategori": bilgi["kategori"],
                 "opt_in_kaynagi": kayit.get("onay_kaynagi"),
                 "etiket": str(etiket or "")[:60],
                 "onizleme": dict(govde, to=numara_maskele(rakam)), "zaman": _simdi()}
        if kuru:
            if zorlanmis:
                sonuc["izin"] = (f"{ALAN_IZIN}={IZIN_DEGERI} olmadığı için gerçek gönderim "
                                 "yapılmadı, kuru moda çekildi")
            self._kaydet(sonuc)
            return sonuc

        if not self.hazir_mi():
            raise GonderimHatasi("eksik_kurulum", "eksik alanlar: " + ", ".join(self.eksikler()))
        sonuc.update(self._post(govde))
        self._kaydet(sonuc)
        return sonuc

    def _post(self, govde):
        baslik = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}
        deneme = 0
        while True:
            deneme += 1
            try:
                yanit = self.oturum.post(
                    self.uc, headers=baslik,
                    data=json.dumps(govde, ensure_ascii=False).encode("utf-8"),
                    timeout=self.zaman_asimi)
            except Exception as hata:
                return {"ok": False, "ret_kodu": "ag_hatasi",
                        "sebep": type(hata).__name__, "deneme": deneme}
            if yanit.status_code == 429 and deneme == 1:
                time.sleep(min(60.0, float(yanit.headers.get("Retry-After") or 1.0)))
                continue
            break
        try:
            veri = yanit.json()
        except ValueError:
            veri = {}
        if 200 <= yanit.status_code < 300:
            mesajlar = veri.get("messages") or [{}]
            return {"ok": True, "http": yanit.status_code, "deneme": deneme,
                    "mesaj_id": mesajlar[0].get("id", ""),
                    "durum": mesajlar[0].get("message_status", "accepted"),
                    "alici_wa_id": (veri.get("contacts") or [{}])[0].get("wa_id", "")}
        hata = veri.get("error") or {}
        alt = hata.get("error_data") or {}
        return {"ok": False, "http": yanit.status_code, "deneme": deneme,
                "ret_kodu": f"meta_{hata.get('code', 'bilinmeyen')}",
                "sebep": str(hata.get("message", ""))[:300],
                "alt_baslik": str(alt.get("details", ""))[:200]}

    def _kaydet(self, sonuc):
        """JSONL satırı YALNIZ maskeli PII şemasıyla yazılır (fail-closed):
        mod "kuru"/"gercek" dışında ise kuru varsayılır; token veya 9-15 hane
        yan yana sayı izi bulunursa alan maskelenir, yine sızarsa satır ham
        haliyle ASLA yazılmaz, pii_maske_ihlali uyarı satırına çevrilir."""
        satir = {k: sonuc.get(k) for k in ("zaman", "mod", "numara_maske", "sablon", "dil",
                                           "sablon_kategori", "opt_in_kaynagi", "etiket", "ok",
                                           "ret_kodu", "sebep", "http", "mesaj_id", "durum",
                                           "zorlanmis_kuru")}
        if satir.get("mod") not in ("kuru", "gercek"):
            satir["mod"] = "kuru"
        for alan, deger in list(satir.items()):
            if isinstance(deger, str):
                tem = deger.replace(self.token, "[SIR_GIZLENDI]") if self.token else deger
                if tem != deger or _HAM_SAYI_RE.search(tem):
                    satir[alan] = _HAM_SAYI_RE.sub("***", tem)
                    satir["maske_uyarisi"] = True
        metin = json.dumps(satir, ensure_ascii=False)
        if _HAM_SAYI_RE.search(metin) or (self.token and self.token in metin):
            metin = json.dumps({"zaman": _simdi(), "mod": satir["mod"], "ok": False,
                                "ret_kodu": "pii_maske_ihlali",
                                "sebep": "satirda ham sayi/token izi; maskeleme kurtarmadi, "
                                        "satir ham haliyle yazilmadi",
                                "numara_maske": "***", "sablon": satir.get("sablon"),
                                "dil": satir.get("dil")}, ensure_ascii=False)
        try:
            self.kayit_yolu.parent.mkdir(parents=True, exist_ok=True)
            with open(self.kayit_yolu, "a", encoding="utf-8") as dosya:
                dosya.write(metin + "\n")
        except OSError:
            pass


def send_whatsapp_message(to, template_name, parameters=None, dil="tr", dry_run=None,
                          gonderici=None, **ek):
    """Modülün dışa açık yüzü. `gonderici` enjekte edilmezse ortamdan kurulur."""
    ara = gonderici or WhatsAppGonderici()
    return ara.gonder(to, template_name, parameters, dil=dil, dry_run=dry_run, **ek)


class _SahteOturum:
    """--test için: ağa çıkmaz, istenen yanıtı döndürür, son isteği hatırlar."""

    def __init__(self, durum_kodu=200, govde=None, basliklar=None):
        self.durum_kodu = durum_kodu
        self.govde = govde if govde is not None else {
            "messaging_product": "whatsapp",
            "contacts": [{"input": "05551112233", "wa_id": "905551112233"}],
            "messages": [{"id": "wamid.TEST", "message_status": "accepted"}]}
        self.basliklar = basliklar or {}
        self.son = None

    def post(self, url, headers=None, data=None, timeout=None):
        self.son = {"url": url, "headers": headers or {}, "data": data}
        return _SahteYanit(self.durum_kodu, self.govde, self.basliklar)

    def get(self, url, headers=None, params=None, timeout=None):
        return _SahteYanit(200, {"data": []})


class _SahteYanit:
    def __init__(self, durum_kodu, govde, basliklar=None):
        self.status_code = durum_kodu
        self._govde = govde
        self.headers = basliklar or {}

    def json(self):
        return self._govde


def kendine_test_kos():
    """Çevrimdışı doğrulama: tek bir paket bile dışarı gitmez."""
    import tempfile
    yol = Path(tempfile.mkdtemp(prefix="trm_wa_"))
    opt, sab, kay = yol / "opt.json", yol / "sab.json", yol / "kay.jsonl"
    with open(opt, "w", encoding="utf-8") as d:
        json.dump({"kayitlar": [{"hash": iz_deger("905551112233"),
                                 "numara_maske": numara_maskele("905551112233"),
                                 "onay_kaynagi": "form"}]}, d)
    with open(sab, "w", encoding="utf-8") as d:
        json.dump({"sablonlar": [
            {"ad": "imece_basvuru_ozet", "dil": "tr", "durum": "APPROVED",
             "degisken_sayisi": 2, "kategori": "UTILITY"},
            {"ad": "bekleyen_kampanya", "dil": "tr", "durum": "PENDING",
             "degisken_sayisi": 1, "kategori": "MARKETING"}]}, d)

    onceki_izin = os.environ.get(ALAN_IZIN)
    os.environ.pop(ALAN_IZIN, None)
    basarili = 0
    toplam = 8
    try:
        ara = WhatsAppGonderici(token="X" * 24, phone_number_id="1234567890",
                                oturum=_SahteOturum(), opt_in_yolu=opt,
                                sablon_yolu=sab, kayit_yolu=kay,
                                kilit_yolu=yol / "kilit_yok")

        kume = {numara_normalize(x) for x in
                ("05551112233", "+90 555 111 22 33", "5551112233", "00905551112233")}
        tamam = kume == {"905551112233"}
        print(f"  [{'OK ' if tamam else 'HATA'} ] 1 numara normalize -> 905551112233")
        basarili += 1 if tamam else 0

        try:
            ara.gonder("905550000000", "imece_basvuru_ozet", ["Ali", "12 Kasım"])
            tamam = False
            print("  [HATA] 2 opt-in kapısı hiç çalışmadı")
        except GonderimHatasi as h:
            tamam = h.kod == "opt_in_yok"
            print(f"  [{'OK ' if tamam else 'HATA'} ] 2 opt-in olmayan numara reddedildi -> {h.kod}")
        basarili += 1 if tamam else 0

        try:
            ara.gonder("05551112233", "bekleyen_kampanya", ["x"])
            tamam = False
            print("  [HATA] 3 şablon onay kapısı hiç çalışmadı")
        except GonderimHatasi as h:
            tamam = h.kod == "sablon_onaysiz"
            print(f"  [{'OK ' if tamam else 'HATA'} ] 3 APPROVED olmayan şablon reddedildi -> {h.kod}")
        basarili += 1 if tamam else 0

        try:
            ara.gonder("05551112233", "imece_basvuru_ozet", ["yalniz_bir"])
            tamam = False
            print("  [HATA] 4 değişken sayısı kapısı hiç çalışmadı")
        except GonderimHatasi as h:
            tamam = h.kod == "degisken_sayisi"
            print(f"  [{'OK ' if tamam else 'HATA'} ] 4 değişken sayısı uyuşmazlığı reddedildi -> {h.kod}")
        basarili += 1 if tamam else 0

        r = ara.gonder("05551112233", "imece_basvuru_ozet", ["Ali", "12 Kasım"])
        yuk = r["onizleme"]
        tamam = (r["mod"] == "kuru" and yuk["type"] == "template"
                 and yuk["template"]["language"]["code"] == "tr"
                 and yuk["template"]["components"][0]["parameters"][1]["text"] == "12 Kasım")
        print(f"  [{'OK ' if tamam else 'HATA'} ] 5 kuru mod şablon yükü üretti (ağ yok)")
        basarili += 1 if tamam else 0

        r = ara.gonder("05551112233", "imece_basvuru_ozet", ["Ali", "12 Kasım"], dry_run=False)
        tamam = r["mod"] == "kuru" and r["zorlanmis_kuru"] is True
        print(f"  [{'OK ' if tamam else 'HATA'} ] 6 izin kapalıyken dry_run=False yine kuru döndü")
        basarili += 1 if tamam else 0

        sahte = _SahteOturum()
        ara2 = WhatsAppGonderici(token="G" * 30, phone_number_id="999", oturum=sahte,
                                 opt_in_yolu=opt, sablon_yolu=sab, kayit_yolu=kay,
                                 kilit_yolu=yol / "kilit_yok")
        os.environ[ALAN_IZIN] = IZIN_DEGERI
        r = ara2.gonder("05551112233", "imece_basvuru_ozet", ["Ali", "12 Kasım"], dry_run=False)
        kayit_metni = kay.read_text(encoding="utf-8") if kay.exists() else ""
        tamam = (r["mod"] == "gercek" and r["mesaj_id"] == "wamid.TEST"
                 and sahte.son["url"].endswith("/v26.0/999/messages")
                 and sahte.son["headers"]["Authorization"].startswith("Bearer ")
                 and "G" * 30 not in kayit_metni and "X" * 24 not in kayit_metni
                 and "905551112233" not in kayit_metni)
        print(f"  [{'OK ' if tamam else 'HATA'} ] 7 resmî uç + Bearer; kayıtta sır veya ham numara yok")
        basarili += 1 if tamam else 0

        ara2._kaydet({"zaman": _simdi(), "mod": "gercek", "ok": True,
                      "numara_maske": numara_maskele("905551112233"),
                      "sablon": "imece_basvuru_ozet", "dil": "tr",
                      "etiket": "kusurlu etiket: 905551112233 ve " + "G" * 30})
        son_satir_metni = kay.read_text(encoding="utf-8").strip().splitlines()[-1]
        son_satir = json.loads(son_satir_metni)
        tamam = (son_satir.get("mod") == "gercek"
                 and son_satir.get("maske_uyarisi") is True
                 and "905551112233" not in son_satir_metni
                 and "G" * 30 not in son_satir_metni
                 and "***" in son_satir.get("etiket", ""))
        print(f"  [{'OK ' if tamam else 'HATA'} ] 8 maskeli PII şeması: ham sayı/token JSONL'e yazılmadı")
        basarili += 1 if tamam else 0
    finally:
        if onceki_izin is None:
            os.environ.pop(ALAN_IZIN, None)
        else:
            os.environ[ALAN_IZIN] = onceki_izin

    print(f"\n{basarili}/{toplam} kontrol geçti")
    return 0 if basarili == toplam else 7


def main(argv=None):
    ap = argparse.ArgumentParser(prog="gonderim_whatsapp.py",
                                 description="Resmî Meta WhatsApp Cloud API gönderici kapısı.")
    ap.add_argument("--test", action="store_true", help="çevrimdışı öz-test (ağa çıkmaz)")
    ap.add_argument("--durum", action="store_true", help="kapı ve alan durumu (sır gösterilmez)")
    ap.add_argument("--opt-in-ekle", metavar="NUMARA", help="deftere onaylı numara izi ekler")
    ap.add_argument("--ad", default="", help="opt-in kaydındaki ad")
    ap.add_argument("--kaynak", default="yazili", help="onay kaynağı: form/yazili/sozlu")
    ap.add_argument("--to", help="alıcı numarası")
    ap.add_argument("--sablon", help="Meta şablon adı")
    ap.add_argument("--param", action="append", default=[], help="şablon değişkeni (tekrarlanır)")
    ap.add_argument("--dil", default="tr")
    ap.add_argument("--gonder", action="store_true",
                    help=f"gerçek gönderim; {ALAN_IZIN}={IZIN_DEGERI} olmadan kuru moda düşer")
    ap.add_argument("--denetle-sablon", action="store_true",
                    help="şablonun Meta canlı durumunu da sorar (WABA kimliği gerekir)")
    ap.add_argument("--canli-test", action="store_true",
                    help=f"Runbook 35.12 R-B/8 tekil canlı test: hedef YALNIZCA "
                         f"{ALAN_HEDEF} ortam değişkeninden okunur, dry_run=False zorlanır")
    ap.add_argument("--hedef", help="--canli-test ile birlikte yalnızca eko kontrolü: "
                    f"{ALAN_HEDEF} ile birebir aynı numarayı işaret etmeli")
    secim = ap.parse_args(argv)

    if secim.canli_test:
        def _red(kod, sebep):
            print(json.dumps({"ok": False, "ret_kodu": kod, "sebep": sebep},
                             ensure_ascii=False, indent=2))
            return 7
        if secim.to:
            return _red("canli_test_cakismasi",
                        f"--canli-test hedefi yalnızca {ALAN_HEDEF} ortam değişkeninden "
                        "okunur; --to verme (yanlış numaraya canlı çıkma riski yasak)")
        hedef = (os.environ.get(ALAN_HEDEF) or "").strip()
        if not hedef:
            return _red("girdi_yok", f"{ALAN_HEDEF} ortam değişkeni tanımlı değil")
        if re.search(r"[,;\s]", hedef):
            return _red("toplu_yasak", f"{ALAN_HEDEF} tek alıcı içermeli; liste/boşluk var")
        if secim.hedef:
            try:
                ayni = numara_normalize(secim.hedef) == numara_normalize(hedef)
            except GonderimHatasi:
                ayni = False
            if not ayni:
                return _red("canli_test_cakismasi",
                            f"--hedef, {ALAN_HEDEF} ortam değişkeniyle birebir aynı "
                            "numara olmalı; komut satırı yeni hedef ÜRETEMEZ")
        secim.to = hedef
        secim.gonder = True

    if secim.test:
        return kendine_test_kos()

    ara = WhatsAppGonderici()

    if secim.durum:
        print(json.dumps(ara.durum(), ensure_ascii=False, indent=2))
        return 0

    if secim.opt_in_ekle:
        try:
            print(json.dumps(opt_in_ekle(secim.opt_in_ekle, secim.ad, secim.kaynak),
                             ensure_ascii=False))
            return 0
        except GonderimHatasi as h:
            print(json.dumps(h.sozluk(), ensure_ascii=False))
            return 7

    if not (secim.to and secim.sablon):
        ap.print_help()
        return 2

    try:
        sonuc = ara.gonder(secim.to, secim.sablon, secim.param, dil=secim.dil,
                           dry_run=not secim.gonder,
                           canli_sablon_denetimi=secim.denetle_sablon)
        sonuc["onizleme"] = json.dumps(sonuc["onizleme"], ensure_ascii=False)
        print(json.dumps(sonuc, ensure_ascii=False, indent=2))
        return 0 if sonuc.get("ok") else 7
    except GonderimHatasi as h:
        print(json.dumps(h.sozluk(), ensure_ascii=False, indent=2))
        return 7


if __name__ == "__main__":
    raise SystemExit(main())
