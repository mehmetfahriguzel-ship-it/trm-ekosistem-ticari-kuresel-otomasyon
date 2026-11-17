#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TRM Sosyal Medya Pilot Tanıtım Modülü (Ariz Ped).

NE YAPAR
  * YALNIZCA config/pilot_hesaplar.json izin listesindeki, sahibi tarafından
    test izni verilmiş hesaplara paylaşım yapar. Platform kümesi kodda sabittir
    (instagram, facebook); komut satırından yeni hesap/hedef ÜRETİLEMEZ.
  * İçeriği data/sosyal_medya_icerik/ariz_ped_kampanya.json dosyasından okur;
    metin + hashtag birleşimi platform karakter sınırını aşarsa paylaşım
    ağa çıkmadan reddedilir.
  * Hesap kimliği ve token dosyada durmaz: config yalnızca ortam değişkeni
    ADINI taşır, değerler ortamdan okunur ve dışarı yalnızca Authorization
    başlığında gider. Loglarda hesap kimliği yerine etiket görünür.
  * Tüm işlemler data/sosyal_medya_islem_kayitlari.jsonl dosyasına zaman
    damgası, hesap etiketi ve HTTP durum koduyla yazılır (token taramalı).
  * Paylaşım koşumu biter bitmez durum dosyası otomatik PAUSED olur
    (finally bloğu; hata olsa bile). Yeniden paylaşım için --izin-ac gerekir.

NE YAPMAZ
  * WhatsApp veya herhangi bir mesajlaşma kanalını İÇERMEZ/ÇAĞIRMAZ.
  * İzin listesi dışındaki hesaba, genel ağa, listeye/toplu hedefe gitmez.
  * Kuru mod VARSAYILANDIR; gerçek paylaşım için durum dosyası ACIK olmalı.

Ortam değişkenleri (adları güvenli, değerleri asla loglanmaz):
  PILOT_HESAP_*_ID / PILOT_HESAP_*_TOKEN   config'te adı geçen kimlikler
  TRM_PILOT_MOCK_TABAN                     test tabanı; YALNIZCA
                                           http://127.0.0.1 / localhost

Başlatma:
  python pilot_sosyal_tanitim.py --durum
  python pilot_sosyal_tanitim.py --test          # çevrimdışı öz-test
  python pilot_sosyal_tanitim.py --kuru          # ağsız önizleme
  python pilot_sosyal_tanitim.py --izin-ac       # kilidi tek koşum için aç
  python pilot_sosyal_tanitim.py --paylas        # koşum sonunda otomatik PAUSED
"""
from __future__ import annotations

import argparse
import json
import os
import re
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:
    requests = None

KOK = Path(__file__).resolve().parent
HESAP_YOLU = KOK / "config" / "pilot_hesaplar.json"
KAMPANYA_YOLU = KOK / "data" / "sosyal_medya_icerik" / "ariz_ped_kampanya.json"
KAYIT_YOLU = KOK / "data" / "sosyal_medya_islem_kayitlari.jsonl"
DURUM_YOLU = KOK / "data" / "pilot_paylasim_durumu.json"

GRAPH_TABAN = "https://graph.facebook.com/v26.0"
ALAN_MOCK_TABAN = "TRM_PILOT_MOCK_TABAN"
_MOCK_TABAN_RE = re.compile(r"^http://(127\.0\.0\.1|localhost)(:\d+)?/?$")

# Hardcoded güvenlik sınırları (config ile GEVŞETİLEMEZ):
IZINLI_PLATFORMALAR = frozenset({"instagram", "facebook"})
EN_FAZLA_PAYLASIM = 8                      # tek koşumda toplam paylaşım tavanı
METIN_LIMITLERI = {"instagram": 2200, "facebook": 5000}
EN_FAZLA_HASHTAG = 30


class PilotHatasi(Exception):
    def __init__(self, kod, mesaj):
        super().__init__(mesaj)
        self.kod = kod
        self.mesaj = mesaj

    def sozluk(self):
        return {"ok": False, "ret_kodu": self.kod, "sebep": self.mesaj}


def _simdi():
    return datetime.now().isoformat(timespec="seconds")


def _json_oku(yol, varsayilan):
    try:
        with open(yol, encoding="utf-8") as dosya:
            return json.load(dosya)
    except (OSError, ValueError):
        return varsayilan


def durum_oku(yol=DURUM_YOLU):
    return str(_json_oku(yol, {}).get("durum", "PAUSED")).upper()


def durum_yaz(deger, yol=DURUM_YOLU):
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    with open(yol, "w", encoding="utf-8") as dosya:
        json.dump({"durum": deger, "zaman": _simdi()}, dosya, ensure_ascii=False, indent=2)


def hesaplari_yukle(yol=HESAP_YOLU):
    """İzin listesi. Kimliği/tokenı ortamda olmayan hesap ATLANIR (fail-closed)."""
    ham = _json_oku(yol, {})
    hesaplar, atlananlar, etiketler = [], [], set()
    for k in ham.get("hesaplar") or []:
        etiket = str(k.get("etiket", "")).strip()
        platform = str(k.get("platform", "")).strip().lower()
        if not etiket or etiket in etiketler:
            raise PilotHatasi("hesap_etiketi_gecersiz", f"etiket boş/yinelenmiş: {etiket!r}")
        etiketler.add(etiket)
        if platform not in IZINLI_PLATFORMALAR:
            raise PilotHatasi("platform_yasak",
                              f"{etiket}: {platform!r} izinli değil; küme kodda sabit: "
                              f"{sorted(IZINLI_PLATFORMALAR)}")
        if not k.get("aktif"):
            atlananlar.append({"etiket": etiket, "sebep": "pasif_kayit"})
            continue
        kimlik = (os.environ.get(str(k.get("id_env", ""))) or "").strip()
        token = (os.environ.get(str(k.get("token_env", ""))) or "").strip()
        if not (kimlik and token):
            atlananlar.append({"etiket": etiket, "sebep": "kimlik_ortamda_yok"})
            continue
        hesaplar.append({"etiket": etiket, "platform": platform,
                         "kimlik": kimlik, "token": token})
    return hesaplar, atlananlar


def kampanya_yukle(yol=KAMPANYA_YOLU):
    ham = _json_oku(yol, {})
    gonderiler, gorulen = [], set()
    for g in ham.get("gonderiler") or []:
        iid = str(g.get("icerik_id", "")).strip()
        metin = str(g.get("metin", "")).strip()
        if not iid or iid in gorulen:
            raise PilotHatasi("icerik_id_gecersiz", f"icerik_id boş/yinelenmiş: {iid!r}")
        gorulen.add(iid)
        if not metin:
            raise PilotHatasi("metin_bos", f"{iid}: kampanya metni boş")
        hashtagler = [str(h).strip() for h in (g.get("hashtagler") or [])]
        if len(hashtagler) > EN_FAZLA_HASHTAG:
            raise PilotHatasi("hashtag_fazla", f"{iid}: {EN_FAZLA_HASHTAG} üstü hashtag")
        hashtagler = [h if h.startswith("#") else "#" + h for h in hashtagler if h]
        tam_metin = metin + ("\n\n" + " ".join(hashtagler) if hashtagler else "")
        for platform, limit in METIN_LIMITLERI.items():
            if len(tam_metin) > limit:
                raise PilotHatasi("metin_uzun",
                                  f"{iid}: {platform} sınırı {limit} aşıldı ({len(tam_metin)})")
        gonderiler.append({"icerik_id": iid, "metin": tam_metin,
                           "gorsel_yolu": str(g.get("gorsel_yolu") or ""),
                           "gorsel_url": str(g.get("gorsel_url") or "")})
    if not gonderiler:
        raise PilotHatasi("kampanya_bos", "kampanya dosyasında gönderi yok")
    if len(gonderiler) > EN_FAZLA_PAYLASIM:
        raise PilotHatasi("kume_tavani", f"tek koşum tavanı {EN_FAZLA_PAYLASIM}")
    return gonderiler


class PilotYayinci:
    def __init__(self, oturum=None, kayit_yolu=None, durum_yolu=None):
        mock_taban = (os.environ.get(ALAN_MOCK_TABAN) or "").strip()
        # Fail-closed: token'ın localhost dışına yönlendirilmesi yasak.
        if mock_taban and not _MOCK_TABAN_RE.match(mock_taban):
            raise PilotHatasi("mock_taban_gecersiz",
                              f"{ALAN_MOCK_TABAN} yalnızca http://127.0.0.1 veya "
                              "http://localhost olabilir")
        self.taban = (mock_taban.rstrip("/") + "/v26.0") if mock_taban else GRAPH_TABAN
        self.oturum = oturum or (requests.Session() if requests else None)
        self.kayit_yolu = Path(kayit_yolu) if kayit_yolu else KAYIT_YOLU
        self.durum_yolu = Path(durum_yolu) if durum_yolu else DURUM_YOLU
        self._tokenler = []

    def _post(self, uc, hesap, veri):
        if self.oturum is None:
            return {"ok": False, "http": None, "ret_kodu": "requests_yok",
                    "sebep": "requests kurulu değil"}
        try:
            yanit = self.oturum.post(
                uc, headers={"Authorization": f"Bearer {hesap['token']}",
                             "Content-Type": "application/json"},
                data=json.dumps(veri, ensure_ascii=False).encode("utf-8"), timeout=15.0)
        except Exception as hata:
            return {"ok": False, "http": None, "ret_kodu": "ag_hatasi",
                    "sebep": type(hata).__name__}
        try:
            govde = yanit.json()
        except ValueError:
            govde = {}
        if 200 <= yanit.status_code < 300:
            return {"ok": True, "http": yanit.status_code,
                    "gonderi_id": str(govde.get("id", ""))}
        hata = govde.get("error") or {}
        return {"ok": False, "http": yanit.status_code,
                "ret_kodu": f"graph_{hata.get('code', 'bilinmeyen')}",
                "sebep": str(hata.get("message", ""))[:200]}

    def paylas(self, hesap, gonderi):
        """Tek hesap + tek gönderi. İzin listesi dışına ÇIKMAZ."""
        if hesap["platform"] not in IZINLI_PLATFORMALAR:
            raise PilotHatasi("platform_yasak", "izinli platform kümesi dışı")
        taban, kimlik = self.taban, hesap["kimlik"]
        if hesap["platform"] == "instagram":
            if not gonderi["gorsel_url"]:
                return {"ok": False, "http": None, "ret_kodu": "gorsel_url_yok",
                        "sebep": "Instagram paylaşımı herkese açık görsel URL ister"}
            olustur = self._post(f"{taban}/{kimlik}/media", hesap,
                                 {"image_url": gonderi["gorsel_url"],
                                  "caption": gonderi["metin"]})
            if not olustur["ok"]:
                return olustur
            return self._post(f"{taban}/{kimlik}/media_publish", hesap,
                              {"creation_id": olustur["gonderi_id"]})
        if gonderi["gorsel_url"]:
            return self._post(f"{taban}/{kimlik}/photos", hesap,
                              {"url": gonderi["gorsel_url"], "caption": gonderi["metin"]})
        return self._post(f"{taban}/{kimlik}/feed", hesap, {"message": gonderi["metin"]})

    def _kaydet(self, satir):
        """JSONL: zaman + hesap etiketi + HTTP kodu. Token izi taranır;
        ham hesap kimliği zaten şemada yok, sızırsa satır maskelenir."""
        temiz = dict(satir)
        for alan, deger in list(temiz.items()):
            if isinstance(deger, str):
                for token in self._tokenler:
                    if token and token in deger:
                        temiz[alan] = deger.replace(token, "[SIR_GIZLENDI]")
        metin = json.dumps(temiz, ensure_ascii=False)
        for token in self._tokenler:
            if token and token in metin:
                metin = json.dumps({"zaman": _simdi(), "ok": False,
                                    "ret_kodu": "sir_maske_ihlali",
                                    "hesap_etiketi": temiz.get("hesap_etiketi"),
                                    "sebep": "satirda token izi; ham haliyle yazilmadi"},
                                   ensure_ascii=False)
                break
        try:
            self.kayit_yolu.parent.mkdir(parents=True, exist_ok=True)
            with open(self.kayit_yolu, "a", encoding="utf-8") as dosya:
                dosya.write(metin + "\n")
        except OSError:
            pass

    def kos(self, paylas_modu=False, hesap_yolu=HESAP_YOLU, kampanya_yolu=KAMPANYA_YOLU):
        """Koşum. paylas_modu=True + durum ACIK ise gerçek paylaşım;
        değilse kuru önizleme. paylas_modu koşumu sonunda HER DURUMDA PAUSED."""
        hesaplar, atlananlar = hesaplari_yukle(hesap_yolu)
        gonderiler = kampanya_yukle(kampanya_yolu)
        if len(hesaplar) * len(gonderiler) > EN_FAZLA_PAYLASIM:
            raise PilotHatasi("kume_tavani",
                              f"hesap x gönderi = {len(hesaplar) * len(gonderiler)}; "
                              f"tavan {EN_FAZLA_PAYLASIM}")
        self._tokenler = [h["token"] for h in hesaplar]
        izin = durum_oku(self.durum_yolu) == "ACIK"
        gercek = bool(paylas_modu and izin)
        ozet = {"ok": True, "mod": "paylasildi" if gercek else "kuru",
                "zorlanmis_kuru": bool(paylas_modu and not izin),
                "hesaplar": [h["etiket"] for h in hesaplar],
                "atlanan_hesaplar": atlananlar, "gonderi_sayisi": len(gonderiler),
                "sonuclar": [], "zaman": _simdi()}
        if paylas_modu and not izin:
            ozet["izin"] = "durum PAUSED; --paylas kuru moda çekildi (--izin-ac gerekir)"
        try:
            for hesap in hesaplar:
                for gonderi in gonderiler:
                    satir = {"zaman": _simdi(), "mod": ozet["mod"],
                             "hesap_etiketi": hesap["etiket"],
                             "platform": hesap["platform"],
                             "icerik_id": gonderi["icerik_id"]}
                    if gercek:
                        sonuc = self.paylas(hesap, gonderi)
                        satir.update({k: sonuc.get(k) for k in
                                      ("ok", "http", "gonderi_id", "ret_kodu", "sebep")})
                    else:
                        satir.update({"ok": True, "http": None,
                                      "onizleme_metin_uzunluk": len(gonderi["metin"])})
                    self._kaydet(satir)
                    ozet["sonuclar"].append({k: satir.get(k) for k in
                                             ("hesap_etiketi", "icerik_id", "ok", "http",
                                              "gonderi_id", "ret_kodu")})
                    if gercek and not satir.get("ok"):
                        ozet["ok"] = False
        finally:
            if paylas_modu:
                durum_yaz("PAUSED", self.durum_yolu)
                ozet["son_durum"] = "PAUSED"
        return ozet


class _SahteOturum:
    """--test için: ağa çıkmaz, son isteği hatırlar."""

    def __init__(self, durum_kodu=200):
        self.durum_kodu = durum_kodu
        self.son = None
        self.istekler = []

    def post(self, url, headers=None, data=None, timeout=None):
        self.son = {"url": url, "headers": headers or {}, "data": data}
        self.istekler.append(self.son)
        return _SahteYanit(self.durum_kodu, {"id": "mock_gonderi_001"})


class _SahteYanit:
    def __init__(self, durum_kodu, govde):
        self.status_code = durum_kodu
        self._govde = govde

    def json(self):
        return self._govde


def kendine_test_kos():
    import tempfile
    yol = Path(tempfile.mkdtemp(prefix="trm_pilot_"))
    hesap_yolu, kampanya_yolu = yol / "hesap.json", yol / "kampanya.json"
    kayit_yolu, durum_yolu = yol / "kayit.jsonl", yol / "durum.json"
    with open(hesap_yolu, "w", encoding="utf-8") as d:
        json.dump({"hesaplar": [
            {"etiket": "pilot_a", "platform": "instagram",
             "id_env": "TRM_TEST_PILOT_A_ID", "token_env": "TRM_TEST_PILOT_A_TOKEN",
             "aktif": True},
            {"etiket": "pilot_b", "platform": "facebook",
             "id_env": "TRM_TEST_PILOT_B_ID", "token_env": "TRM_TEST_PILOT_B_TOKEN",
             "aktif": True}]}, d)
    with open(kampanya_yolu, "w", encoding="utf-8") as d:
        json.dump({"gonderiler": [{"icerik_id": "ariz_ped_t1", "metin": "Test metni",
                                   "hashtagler": ["#ArizPed"],
                                   "gorsel_url": "https://ornek.invalid/g.jpg"}]}, d)
    onceki = {a: os.environ.get(a) for a in
              ("TRM_TEST_PILOT_A_ID", "TRM_TEST_PILOT_A_TOKEN",
               "TRM_TEST_PILOT_B_ID", "TRM_TEST_PILOT_B_TOKEN")}
    basarili, toplam = 0, 7

    def kontrol(sira, tamam, metin):
        nonlocal basarili
        print(f"  [{'OK ' if tamam else 'HATA'} ] {sira} {metin}")
        basarili += 1 if tamam else 0

    try:
        os.environ["TRM_TEST_PILOT_A_ID"] = "17840000000000001"
        os.environ["TRM_TEST_PILOT_A_TOKEN"] = "T" * 32
        os.environ.pop("TRM_TEST_PILOT_B_ID", None)
        os.environ.pop("TRM_TEST_PILOT_B_TOKEN", None)
        hesaplar, atlanan = hesaplari_yukle(hesap_yolu)
        kontrol(1, len(hesaplar) == 1 and atlanan[0]["sebep"] == "kimlik_ortamda_yok",
                "kimliği ortamda olmayan hesap atlandı (fail-closed)")

        yasak = json.loads(hesap_yolu.read_text(encoding="utf-8"))
        yasak["hesaplar"][0]["platform"] = "whatsapp"
        with open(hesap_yolu, "w", encoding="utf-8") as d:
            json.dump(yasak, d)
        try:
            hesaplari_yukle(hesap_yolu)
            kontrol(2, False, "yasak platform reddedilmedi")
        except PilotHatasi as h:
            kontrol(2, h.kod == "platform_yasak", "izinli küme dışı platform reddedildi")
        yasak["hesaplar"][0]["platform"] = "instagram"
        with open(hesap_yolu, "w", encoding="utf-8") as d:
            json.dump(yasak, d)

        gonderiler = kampanya_yukle(kampanya_yolu)
        kontrol(3, gonderiler[0]["metin"].endswith("#ArizPed"),
                "metin + hashtag birleşimi üretildi")

        durum_yaz("PAUSED", durum_yolu)
        sahte = _SahteOturum()
        yayinci = PilotYayinci(oturum=sahte, kayit_yolu=kayit_yolu, durum_yolu=durum_yolu)
        ozet = yayinci.kos(paylas_modu=True, hesap_yolu=hesap_yolu,
                           kampanya_yolu=kampanya_yolu)
        kontrol(4, ozet["mod"] == "kuru" and ozet["zorlanmis_kuru"]
                and sahte.son is None, "PAUSED iken --paylas ağsız kuru moda çekildi")

        durum_yaz("ACIK", durum_yolu)
        ozet = yayinci.kos(paylas_modu=True, hesap_yolu=hesap_yolu,
                           kampanya_yolu=kampanya_yolu)
        kontrol(5, ozet["mod"] == "paylasildi" and ozet["sonuclar"][0]["http"] == 200
                and sahte.son["headers"]["Authorization"].startswith("Bearer ")
                and len(sahte.istekler) == 2,  # media + media_publish (Instagram)
                "ACIK iken paylaşım yapıldı; Bearer başlığı; IG iki aşamalı uç")
        kontrol(6, durum_oku(durum_yolu) == "PAUSED",
                "koşum sonrası durum otomatik PAUSED")

        metin = kayit_yolu.read_text(encoding="utf-8")
        kontrol(7, "T" * 32 not in metin and "17840000000000001" not in metin
                and all(json.loads(s).get("hesap_etiketi") for s in metin.strip().splitlines()),
                "JSONL'de token/ham kimlik yok; her satırda hesap etiketi var")
    finally:
        for ad, deger in onceki.items():
            if deger is None:
                os.environ.pop(ad, None)
            else:
                os.environ[ad] = deger
    print(f"\n{basarili}/{toplam} kontrol geçti")
    return 0 if basarili == toplam else 7


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pilot_sosyal_tanitim.py",
                                 description="İzinli pilot hesaplarla Ariz Ped tanıtımı.")
    ap.add_argument("--durum", action="store_true", help="kilit ve hesap durumu")
    ap.add_argument("--test", action="store_true", help="çevrimdışı öz-test (ağa çıkmaz)")
    ap.add_argument("--kuru", action="store_true", help="ağsız önizleme koşumu")
    ap.add_argument("--izin-ac", action="store_true",
                    help="durum dosyasını TEK koşum için ACIK yapar")
    ap.add_argument("--paylas", action="store_true",
                    help="gerçek paylaşım; durum ACIK değilse kuru moda düşer, "
                         "koşum sonunda otomatik PAUSED")
    secim = ap.parse_args(argv)

    if secim.test:
        return kendine_test_kos()
    try:
        if secim.izin_ac:
            durum_yaz("ACIK")
            print(json.dumps({"ok": True, "durum": "ACIK",
                              "not": "tek koşumluk; --paylas sonunda otomatik PAUSED"},
                             ensure_ascii=False))
            return 0
        yayinci = PilotYayinci()
        if secim.durum:
            hesaplar, atlanan = hesaplari_yukle()
            print(json.dumps({"durum": durum_oku(), "api_tabani": yayinci.taban,
                              "izinli_hesaplar": [h["etiket"] for h in hesaplar],
                              "atlanan_hesaplar": atlanan,
                              "platform_kumesi": sorted(IZINLI_PLATFORMALAR),
                              "whatsapp": "DEVRE_DISI (kalıcı kilit)"},
                             ensure_ascii=False, indent=2))
            return 0
        if not (secim.kuru or secim.paylas):
            ap.print_help()
            return 2
        ozet = yayinci.kos(paylas_modu=secim.paylas)
        print(json.dumps(ozet, ensure_ascii=False, indent=2))
        return 0 if ozet.get("ok") else 7
    except PilotHatasi as h:
        print(json.dumps(h.sozluk(), ensure_ascii=False, indent=2))
        return 7


if __name__ == "__main__":
    raise SystemExit(main())