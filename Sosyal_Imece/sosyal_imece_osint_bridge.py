# -*- coding: utf-8 -*-
"""sosyal_imece_osint_bridge.py — Sosyal İmece için izole OSINT köprüsü.

TRM tarafındaki trm_osint_bridge.py mimarisinin birebir uyarlamasıdır; beş
kesin kural:
  1. Komut daima ARGÜMAN LİSTESİ + shell=False ile kurulur. Girdi hiçbir zaman
     kabuk metnine dönüşmez; ";", "&", "|", "`", "$()" gibi şeyler komut değil
     yalnızca metindir ve biçim denetiminde reddedilir.
  2. Hedef girdileri (alan adı / kurum adı) sert normalize edilir.
  3. Yalnızca SOSYAL_IMECE_IZINLI_HEDEFLER listesindeki hedefler taranır.
     Liste boşsa veya eşleşmiyorsa her şey kilitlenir (fail-closed).
  4. Varsayılan dry_run=True. Canlı çıkış çift anahtar ister: dry_run=False VE
     SOSYAL_IMECE_ISLEM_IZNI=ACIK. Anahtar yoksa sessizce kuru koşuma düşer.
     Araç kurulu değilse indirme/kurulum YAPILMAZ, arac_yok ile reddedilir.
  5. Sosyal_Imece/data/osint/ .gitignore'dadır. Denetim kaydı yalnızca
     (zaman, arac, hedef, mod, status, ret_kodu) taşır; e-posta, kişi, üye
     listesi veya başka hassas veri loglanmaz ve sosyal_imece.db'ye
     köprüden hiçbir şey yazılmaz.

NOT: theHarvester ve SpiderFoot ağ tanımlayıcısı ister. Kurum adı (ör.
"UTEYKDER") tek başına tarama tohumu OLAMAZ; kurumun kendi alan adı
listede duruyorsa o alan adıyla taranır. Bu, isimden-domain-üreten sezgisel
eşleştirmeyi bilerek engeller.

CIKTI (kok = bu dosyanın durduğu klasör):
    Sosyal_Imece/data/osint/                     <- araç çıktısı
    Sosyal_Imece/data/osint/osint_denetim.jsonl  <- 6 alanlık denetim kaydı

IZIN ANAHTARLARI süreç ortamından okunur: SOSYAL_IMECE_ISLEM_IZNI=ACIK canlı
çıkışın ikinci anahtarıdır; anahtar yok/boş/kapalı ise her koşum sessizce
dry_run=True'ya düşer. SOSYAL_IMECE_IZINLI_HEDEFLER boşsa hiçbir hedefe çıkış yok.

Calistirma (depo kökünden):
    python Sosyal_Imece/sosyal_imece_osint_bridge.py --durum
    python Sosyal_Imece/sosyal_imece_osint_bridge.py --hedef sosyalimece.org --arac theharvester
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

ALAN_IZINLI = "SOSYAL_IMECE_IZINLI_HEDEFLER"
ALAN_IZNI = "SOSYAL_IMECE_ISLEM_IZNI"
IZIN_DEGERI = "ACIK"
ALAN_ZAMAN_ASIMI = "SOSYAL_IMECE_OSINT_ZAMAN_ASIMI"

# Varsayılan izinli hedefler bu depodaki kendi kanıtlı kayıtlardan gelir:
#   config/social_accounts.json  -> sosyalimece.org, uteykder.org.tr
#   dns_ayarla.py                -> kureselsosyalimece.org.tr / .com.tr
#   .env.example TRM_PUBLIC_DOMAIN -> kureselimecedunyasi.org.tr
# Kurum adları yalnız liste okunabilirliği için durur; tarama alan adı ister.
VARSAYILAN_IZINLI: Sequence[str] = (
    "sosyalimece.org",
    "uteykder.org.tr",
    "kureselsosyalimece.org.tr",
    "kureselsosyalimece.com.tr",
    "kureselimecedunyasi.org.tr",
    "UTEYKDER",
)

TH_KAYNAKLAR = frozenset({
    "all", "crtsh", "dnsdumpster", "otx", "hunter", "jigsaw", "github", "goog",
})
TH_LIMIT_ENKOK, TH_LIMIT_ENBUYUK = 1, 500

# SpiderFoot CLI bayrakları; araci kurduktan sonra surumle dogrulanacak tek yer.
SF_BAYRAKLARI = ("-s", "-m", "-o")
_SF_MODUL = re.compile(r"^sfp_[a-z0-9_]{1,40}$")
_ALAN_ETIKET = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
# Kurum adi: Turkce harfler, rakam, bosluk, tire, nokta. Kabuk metasi yok.
_KURUM = re.compile(r"^[\dA-Za-zÇĞİÖŞÜçğıöşü]"
                    r"[\dA-Za-zÇĞİÖŞÜçğıöşü .\-]{0,78}$")
_DENETIM_DOSYASI = "osint_denetim.jsonl"
_TEHLIKELI = "()<>|;&`$\\'\"{}*\n\r\t"


class OsintHatasi(Exception):
    """Köprünün reddetme nedeni. `kod` makine-okunur, `mesaj` insan-okunur."""

    def __init__(self, kod: str, mesaj: str):
        super().__init__(mesaj)
        self.kod = kod
        self.mesaj = mesaj

    def sozluk(self) -> Dict[str, str]:
        return {"ret_kodu": self.kod, "sebep": self.mesaj}


def _tehlike_tara(metin: str) -> bool:
    return any(karakter in metin for karakter in _TEHLIKELI)


def alan_normalize(ham: Any) -> str:
    """Kabul: '  SocialImeCe.ORG. ' -> 'socialimece.org'. Gerisi reddedilir."""
    metin = str(ham or "").strip().lower().rstrip(".")
    if not metin:
        raise OsintHatasi("hedef_bos", "hedef boş olamaz")
    if len(metin) > 253:
        raise OsintHatasi("hedef_uzun", "hedef 253 karakterden uzun")
    if "://" in metin or "/" in metin or "\\" in metin or "@" in metin:
        raise OsintHatasi("hedef_format",
                          "hedef düz alan adı olmalı (şema/yol/'@' yok)")
    if _tehlike_tara(metin):
        raise OsintHatasi("hedef_format", "hedef kabuk meta karakteri taşıyor")
    etiketler = metin.split(".")
    if len(etiketler) < 2:
        raise OsintHatasi("hedef_format", "en az bir noktalı alan adı gerekli")
    for etiket in etiketler:
        if not _ALAN_ETIKET.match(etiket):
            raise OsintHatasi("hedef_format",
                              "geçersiz alan adı etiketi: %r" % etiket[:40])
    return metin


def kurum_normalize(ham: Any) -> str:
    """Kurum/dernek adı: fazla boşlukları toplar, boyutu küçültür, meta filtreler."""
    metin = " ".join(str(ham or "").split())
    if not metin:
        raise OsintHatasi("hedef_bos", "kurum adı boş olamaz")
    if _tehlike_tara(metin):
        raise OsintHatasi("kurum_format", "kurum adı kabuk meta karakteri taşıyor")
    if not _KURUM.match(metin):
        raise OsintHatasi("kurum_format", "kurum adı geçerli değil: %r" % metin[:60])
    return metin.casefold()


def hedef_normalize(ham: Any) -> Tuple[str, str]:
    """('alan', 'socialimece.org') veya ('kurum', 'uteykder'). Alan önceliklidir."""
    try:
        return "alan", alan_normalize(ham)
    except OsintHatasi:
        pass
    return "kurum", kurum_normalize(ham)


def izinli_hedefler(getir=None) -> Dict[str, List[str]]:
    """Listeyi {'alan': [...], 'kurum': [...]} diye ayırır.

    Bozuk bir girdi varsayılan listeye SESSİZCE düşmez; o girdi de denetlenir.
    """
    getir = getir or (lambda k: os.environ.get(k, ""))
    ham = str(getir(ALAN_IZINLI) or "").strip()
    kaynak = ([p.strip() for p in ham.split(",") if p.strip()] if ham
              else list(VARSAYILAN_IZINLI))
    alanlar, kurumlar = set(), set()
    for parca in kaynak:
        tur, deger = hedef_normalize(parca)
        (alanlar if tur == "alan" else kurumlar).add(deger)
    return {"alan": sorted(alanlar), "kurum": sorted(kurumlar)}


def izinli_mi(tur: str, deger: str, izinli: Dict[str, Sequence[str]]) -> bool:
    """Alan: eşit veya nokta sınırında alt alan. Kurum: birebir eşit.

    'sosyalimece.org.evil.net', 'evil-sosyalimece.org' ve
    'sosyalimece.org'ya benzer kurum adları TUTMAZ.
    """
    liste = izinli.get(tur, [])
    if tur == "alan":
        return any(deger == a or deger.endswith("." + a) for a in liste)
    return deger in set(liste)


class SosyalImeceOSINTKoprusu:
    def __init__(self, calisma_klasoru: Optional[Any] = None,
                 izinli_liste: Optional[Sequence[str]] = None,
                 araci_bul=None, islem_izni: Optional[str] = None) -> None:
        self.kok = Path(calisma_klasoru or
                        Path(__file__).resolve().parent).resolve()
        self.cikti_dizini = (self.kok / "data" / "osint").resolve()
        kaynak = (izinli_hedefler() if izinli_liste is None
                  else [p for p in izinli_liste])
        if izinli_liste is not None:
            ayristirilmis = {"alan": [], "kurum": []}
            for parca in kaynak:
                tur, deger = hedef_normalize(parca)
                ayristirilmis[tur].append(deger)
            self.izinli = {"alan": sorted(set(ayristirilmis["alan"])),
                           "kurum": sorted(set(ayristirilmis["kurum"]))}
        else:
            self.izinli = izinli_hedefler()
        self.araci_bul = araci_bul or shutil.which
        self._islem_izni = islem_izni

    # ----- kapilar -----------------------------------------------------
    def _hedef_dogrula(self, hedef: Any) -> str:
        tur, deger = hedef_normalize(hedef)
        if not (self.izinli["alan"] or self.izinli["kurum"]):
            raise OsintHatasi("izin_listesi_bos",
                              "%s tanımlı değil; hiçbir hedefe çıkış yok" % ALAN_IZINLI)
        if not izinli_mi(tur, deger, self.izinli):
            raise OsintHatasi("izinli_degil", "%s (%s) izinli hedef listesinde değil"
                              % (deger, tur))
        if tur == "kurum":
            raise OsintHatasi("kurum_alan_gerekli",
                              "kurum adı tek başına taranamaz; kurumdaki kendi alan adını "
                              "verin (ör. %s listesindeki gibi)" % deger)
        return deger

    def _islem_izni_deger(self) -> str:
        if self._islem_izni is not None:
            return self._islem_izni
        return str(os.environ.get(ALAN_IZNI, "")).strip()

    def _arac(self, ad: str) -> str:
        yol = self.araci_bul(ad)
        if not yol:
            raise OsintHatasi("arac_yok",
                              "%s kurulu değil; kurulum yapılmaz, hedef atlanır" % ad)
        return str(yol)

    def _dosya_adi(self, hedef: str, on_ek: str) -> Path:
        """Dosya adı yalnızca doğrulanmış alan adından türetilir; yine de
        çıktı dizininin dışına çıkan her yol reddedilir."""
        yol = (self.cikti_dizini / ("%s_%s.json" % (on_ek, hedef))).resolve()
        if not str(yol).startswith(str(self.cikti_dizini) + os.sep):
            raise OsintHatasi("yol_disari", "çıktı izinli dizin dışında")
        return yol

    # ----- planlar (kosum yapmaz, yalnizca argv uretir) ----------------
    def plan_theharvester(self, hedef: Any, limit: int = 100,
                          kaynak: str = "all") -> List[str]:
        d = self._hedef_dogrula(hedef)
        try:
            adet = int(limit)
        except (TypeError, ValueError):
            raise OsintHatasi("limit_gecersiz", "limit tamsayı olmalı")
        if not TH_LIMIT_ENKOK <= adet <= TH_LIMIT_ENBUYUK:
            raise OsintHatasi("limit_aralik", "limit %d..%d arasında olmalı"
                              % (TH_LIMIT_ENKOK, TH_LIMIT_ENBUYUK))
        k = str(kaynak).strip().lower()
        if k not in TH_KAYNAKLAR:
            raise OsintHatasi("kaynak_gecersiz",
                              "kaynak %s değil: %r" % (sorted(TH_KAYNAKLAR), k[:40]))
        json_cikti = self._dosya_adi(d, "harvester")
        txt_cikti = json_cikti.with_suffix(".txt")
        return [self._arac("theHarvester"), "-d", d, "-l", str(adet), "-b", k,
                "-f", str(json_cikti), "-s", str(txt_cikti)]

    def plan_spiderfoot(self, hedef: Any,
                        moduller: Any = "sfp_dns,sfp_whois") -> List[str]:
        d = self._hedef_dogrula(hedef)
        parcalar = [m.strip().lower() for m in str(moduller or "").split(",") if m.strip()]
        if not parcalar:
            raise OsintHatasi("modul_bos", "en az bir sfp_ modülü gerekli")
        for m in parcalar:
            if not _SF_MODUL.match(m):
                raise OsintHatasi("modul_gecersiz",
                                  "modül adı 'sfp_...' olmalı: %r" % m[:40])
        bayrak_hedef, bayrak_modul, bayrak_bicim = SF_BAYRAKLARI
        return [self._arac("sfcli"), bayrak_hedef, d, bayrak_modul,
                ",".join(parcalar), bayrak_bicim, "json"]

    # ----- kosum --------------------------------------------------------
    def _denetime_yaz(self, kayit: Dict[str, Any]) -> None:
        try:
            self.cikti_dizini.mkdir(parents=True, exist_ok=True)
            with (self.cikti_dizini / _DENETIM_DOSYASI).open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(kayit, ensure_ascii=False, sort_keys=True) + "\n")
        except OSError:
            pass

    def _bas_str(self, kayit: Dict[str, Any]) -> None:
        kayit.setdefault("zaman", _dt.datetime.now().isoformat())
        self._denetime_yaz(kayit)

    def calistir(self, plan: Sequence[str], dry_run: bool = True,
                 zaman_asimi: Optional[float] = None) -> Dict[str, Any]:
        arac = Path(plan[0]).name if plan else "?"
        hedef = plan[2] if len(plan) > 2 else "?"
        temel = {"arac": arac, "hedef": hedef, "plan": list(plan)}

        if dry_run:
            return {**temel, "mod": "kuru", "status": "kuru_kosum",
                    "sebep": "dry_run=True (varsayılan)"}

        if self._islem_izni_deger() != IZIN_DEGERI:
            return {**temel, "mod": "kuru", "status": "kuru_kosum",
                    "zorlanmis_kuru": True,
                    "sebep": "%s=ACIK değil; canlı çıkış reddedildi" % ALAN_IZNI}

        if zaman_asimi is None:
            try:
                zaman_asimi = float(os.environ.get(ALAN_ZAMAN_ASIMI, "") or 120)
            except ValueError:
                zaman_asimi = 120.0

        try:
            sonuc = subprocess.run(list(plan), shell=False, capture_output=True,
                                   text=True, encoding="utf-8", errors="replace",
                                   timeout=zaman_asimi, cwd=str(self.kok))
        except subprocess.TimeoutExpired:
            self._bas_str({"arac": arac, "hedef": hedef, "mod": "gercek",
                           "status": "zaman_asimi"})
            return {**temel, "mod": "gercek", "status": "error",
                    "ret_kodu": None, "sebep": "zaman_asimi"}
        except OSError as hata:
            self._bas_str({"arac": arac, "hedef": hedef, "mod": "gercek",
                           "status": "error", "sebep": type(hata).__name__})
            return {**temel, "mod": "gercek", "status": "error",
                    "ret_kodu": None,
                    "sebep": "arac çalıştırılamadı: %s" % type(hata).__name__}

        # theHarvester sonuç bulamadığında da sıfır-dışı dönebilir; hata sayılmaz.
        durum = "ok" if sonuc.returncode == 0 else "arac_sifir_disi"
        self._bas_str({"arac": arac, "hedef": hedef, "mod": "gercek",
                       "status": durum, "ret_kodu": sonuc.returncode})
        return {**temel, "mod": "gercek", "status": durum,
                "ret_kodu": sonuc.returncode,
                "stdout_karakteri": len(sonuc.stdout or ""),
                "stderr_ozet": (sonuc.stderr or "")[:200]}

    # ----- kolaylik API'lari -------------------------------------------
    def _red_kaydi(self, arac: str, hedef: Any, hata: OsintHatasi) -> Dict[str, Any]:
        self._bas_str({"arac": arac, "hedef": str(hedef)[:60], "mod": "red",
                       "status": hata.kod})
        return {"mod": "red", "status": "error", **hata.sozluk()}

    def theharvester_tara(self, hedef: Any, limit: int = 100,
                          kaynak: str = "all", dry_run: bool = True) -> Dict[str, Any]:
        try:
            plan = self.plan_theharvester(hedef, limit=limit, kaynak=kaynak)
        except OsintHatasi as hata:
            return self._red_kaydi("theHarvester", hedef, hata)
        return self.calistir(plan, dry_run=dry_run)

    def spiderfoot_tara(self, hedef: Any, moduller: Any = "sfp_dns,sfp_whois",
                        dry_run: bool = True) -> Dict[str, Any]:
        try:
            plan = self.plan_spiderfoot(hedef, moduller=moduller)
        except OsintHatasi as hata:
            return self._red_kaydi("sfcli", hedef, hata)
        return self.calistir(plan, dry_run=dry_run)

    def durum(self) -> Dict[str, Any]:
        return {
            "izinli_alanlar": list(self.izinli["alan"]),
            "izinli_kurumlar": list(self.izinli["kurum"]),
            "arac_theharvester": bool(self.araci_bul("theHarvester")),
            "arac_sfcli": bool(self.araci_bul("sfcli")),
            "cikti_dizini": str(self.cikti_dizini),
            "canli_izin": self._islem_izni_deger() == IZIN_DEGERI,
            "izin_anahtari": "%s=%s" % (ALAN_IZNI, IZIN_DEGERI),
        }


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description="Sosyal İmece OSINT köprüsü (varsayılan kuru koşum)")
    ap.add_argument("--hedef", help="izinli alan adı (kurum adı tek başına yetmez)")
    ap.add_argument("--arac", choices=("theharvester", "spiderfoot"),
                    default="theharvester")
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--kaynak", default="all")
    ap.add_argument("--moduller", default="sfp_dns,sfp_whois")
    ap.add_argument("--canli", action="store_true",
                    help="dry_run=False; yine de %s=ACIK gerekir" % ALAN_IZNI)
    ap.add_argument("--durum", action="store_true", help="yalnızca denetim çıktısı")
    args = ap.parse_args(argv)

    kopru = SosyalImeceOSINTKoprusu()
    if args.durum:
        print(json.dumps(kopru.durum(), ensure_ascii=False, indent=2))
        return 0
    if not args.hedef:
        print(json.dumps({"status": "error", "ret_kodu": "hedef_bos",
                          "sebep": "--hedef gerekli (veya --durum)"},
                         ensure_ascii=False))
        return 2
    if args.arac == "theharvester":
        sonuc = kopru.theharvester_tara(args.hedef, limit=args.limit,
                                        kaynak=args.kaynak, dry_run=not args.canli)
    else:
        sonuc = kopru.spiderfoot_tara(args.hedef, moduller=args.moduller,
                                      dry_run=not args.canli)
    print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    return 0 if sonuc.get("status") in ("ok", "kuru_kosum", "arac_sifir_disi") else 1


if __name__ == "__main__":
    raise SystemExit(main())
