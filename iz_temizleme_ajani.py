# -*- coding: utf-8 -*-
"""iz_temizleme_ajani.py — sıfır-iz temizlik: üretilebilir artıkları toplar, İZ bırakır.

Bu ajan "her şeyi yok eder" modunda DEĞİLDİR. Üç kuralı vardır:

  1. İZLENEN DOSYAYA DOKUNMAZ. `git ls-files` listesindeki hiçbir yol silinmez ya da
     taşınmaz; depodan çıkarma kararı (`git rm --cached`) sana aittir.
  2. MUTLAK YASAKLI YOLLARA HİÇ DOKUNMAZ: `.env*`, `.venv/`, `.vendor/`, `.git/`,
     `node_modules/`, kasa, üye/müşteri arşivleri, hizmet-hesabı/anahtar JSON ve PEM.
     Bunlardaki veri kaybolursa geri gelmez; denetim izi de kaybolur.
  3. HER İŞLEM KAYDA GEÇER: dosya adı + bayt + sha256 ön eki + kategori + zaman,
     `_guvenlik_izleri/temizlik_<zaman>.md` içine yazılır. İçerik yazılmaz.

Modlar
    varsayılan / --kuru-kosum  : yalnız listeler ve boyut toplar; hiçbir şey silmez
    --uygula                   : hedef artıkları _imha_kuyrugu/<zaman>/ altına TAŞIR
                                 (geri alınabilir; silmez)
    --kaynakli-sil             : TAŞIMA yerine siler; yalnız pyc/cache/gecici/dosya
                                 nakisi kategorilerinde, asla log veya kayıt kopyasında
    --ci                       : iş hattı; kuru koşum + kısa özet (CI'da silmez)

Çıkış kodu: 0 tamam / 2 taşıma-silme izni yok (erişim hatası) / 4 yasaklı yola
teşebbüs engellendi / 5 git listesi alınamadı (bu yüzden hiçbir şey uygulanmaz) /
6 beklenmeyen hata.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BURADA = Path(__file__).resolve().parent

# Silinmesi/taşınması HEDEFLENEN üretilebilir artıklar (kod, desen, kaynakli-sil-serbest-mi)
HEDEF_KURALLARI = (
    ("derleme-kachasi", r"(^|/)__pycache__/|\.py[cod]$", True),
    ("arac-kachasi", r"^(\.pytest_cache|\.mypy_cache|htmlcov|ruff_cache)/|\.coverage$", True),
    ("gecici-dosya", r"\.(tmp|bak|cache|orig|rej|swp|swo)$|~$", True),
    ("isletim-nakisi", r"(^|/)(thumbs\.db|\.ds_store)$", True),
    ("kayit-kopyasi", r"pywhatkit_db\.txt$|(^|/)\.aider[^/]*$", False),
)

# HİÇBİR KOŞULDA DOKUNULMAZ (önek ya da desen, küçük harf üzerinde)
YASAK_ONEKLER = (".git/", ".venv/", ".vendor/", "node_modules/", "venv/", "streamlit_env/",
                 "gstack/", ".env", "99_guvenli_kasa/")
YASAK_DESENLERI = (r"uteykder|uye_belgesi|uye_arsivi|uye_list|musteri|abone_listesi",
                   r"service[_-]?account|drive[-_]?key|api[_-]?key|google[_-]?key",
                   r"\.(pem|pfx|p12|key)$|(^|/)id_rsa$",
                   r"secrets\.env$|(^|/)\.streamlit/secrets\.toml$",
                   r"token\.pickle$|\.pickle$", r"\.log$|(^|/)logs(/|$)|^logs_social/")

KURALLAR = tuple((kod, re.compile(desen), serbest) for kod, desen, serbest in HEDEF_KURALLARI)
YASAKLAR = tuple(re.compile(d) for d in YASAK_DESENLERI)


def _goreli(yol: Path, kok: Path) -> str:
    try:
        return yol.relative_to(kok).as_posix().lower()
    except ValueError:
        return yol.as_posix().lower()


def _iz(baytlar: bytes) -> str:
    return hashlib.sha256(baytlar).hexdigest()[:12]


def izlenen_seti(kok: Path = BURADA):
    """Korunacak yolların küçük harfli posix listesi; git yoksa None."""
    try:
        sonuc = subprocess.run(["git", "-C", str(kok), "ls-files", "-z"],
                               capture_output=True, check=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return {p.replace("\\", "/").lower() for p in sonuc.stdout.decode("utf-8", "replace").split("\0") if p}


def siniflandir(kok: Path = BURADA, izlenen=None):
    """(bulgular, reddedilenler) — bulgu: dict(goreli, yol, kategori, bayt, serbest)."""
    if izlenen is None:
        izlenen = izlenen_seti(kok) or set()
    bulgu, reddedilen = [], []
    for dirpath, dirnames, filenames in os.walk(kok):
        oz = Path(dirpath)
        parcalar = _goreli(oz, kok)
        if parcalar not in (".", ""):
            tam = parcalar if parcalar.endswith("/") else parcalar + "/"
            if any(tam.startswith(y) for y in YASAK_ONEKLER):
                dirnames[:] = []
                continue
        for ad in filenames:
            yol = oz / ad
            goreli = _goreli(yol, kok)
            kategori = next(((kod, serbest) for kod, kural, serbest in KURALLAR
                             if kural.search(goreli)), None)
            if kategori is None:
                continue
            yasak = (any(goreli.startswith(y) for y in YASAK_ONEKLER)
                     or any(k.search(goreli) for k in YASAKLAR))
            if yasak:
                reddedilen.append(goreli)
                continue
            if goreli in izlenen:
                continue                      # izlenen dosya: depodan çıkarma kararı sana ait
            try:
                bayt = yol.stat().st_size
            except OSError:
                continue
            bulgu.append({"goreli": goreli, "yol": yol, "kategori": kategori[0],
                          "serbest": kategori[1], "bayt": bayt})
    return bulgu, reddedilen


def _manifest_yaz(kok: Path, satirlar, baslik: str) -> Path:
    izler = kok / "_guvenlik_izleri"
    izler.mkdir(parents=True, exist_ok=True)
    zaman = datetime.now().strftime("%Y%m%d-%H%M%S")
    yol = izler / f"temizlik_{zaman}.md"
    govde = [f"# {baslik} — {datetime.now().isoformat(timespec='seconds')}", "",
             "| yol | kategori | bayt | sha256 ön eki | işlem |", "|---|---|---|---|---|"]
    govde += satirlar
    yol.write_text("\n".join(govde) + "\n", encoding="utf-8")
    return yol


def uygula(bulgu, kok: Path = BURADA, kaynakli_sil: bool = False):
    """Taşı (varsayılan) ya da yalnız serbest kategorileri sil. İz bırakır."""
    satirlar, hata = [], 0
    damga = datetime.now().strftime("%Y%m%d-%H%M%S")
    for b in bulgu:
        yol, goreli = b["yol"], b["goreli"]
        if not yol.exists():
            continue
        try:
            veri = yol.read_bytes()
            on_bilgi = _iz(veri) if len(veri) <= 1_000_000 else "-"
        except OSError as sebeb:
            satirlar.append(f"| {goreli} | {b['kategori']} | {b['bayt']} | - | OKUNAMADI ({sebeb}) |")
            hata += 1
            continue
        if kaynakli_sil and b["serbest"]:
            try:
                yol.unlink()
                islem = "KAYNAKLİ-SİLDİ"
            except OSError:
                islem = "SİLİNEMEDİ (izin)"
                hata += 1
        else:
            hedef = kok / "_imha_kuyrugu" / damga / yol.relative_to(kok).as_posix()
            hedef.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.move(str(yol), str(hedef))
                islem = "KARANTİNAYA TAŞINDI"
            except OSError:
                islem = "TAŞINAMADI (izin)"
                hata += 1
        satirlar.append(f"| {goreli} | {b['kategori']} | {b['bayt']} | {on_bilgi} | {islem} |")
    if not satirlar:
        return 0, None
    manifest = _manifest_yaz(kok, satirlar,
                             "Kaynaklı silme" if kaynakli_sil else "Karantina taşıması")
    return (2 if hata else 0), manifest


def calistir(argv=None, kok: Path = BURADA) -> int:
    ayirici = argparse.ArgumentParser(description="Üretilebilir artıkların sıfır-iz temizliği")
    ayirici.add_argument("--kuru-kosum", action="store_true", help="varsayılan: yalnız listeler")
    ayirici.add_argument("--uygula", action="store_true",
                         help="hedef artıkları _imha_kuyrugu altına TAŞI (silmez)")
    ayirici.add_argument("--kaynakli-sil", action="store_true",
                         help="--uygula ile birlikte: yalnız serbest kategorileri gerçekten siler")
    ayirici.add_argument("--ci", action="store_true", help="iş hattı: kuru koşum + kısa özet")
    secim = ayirici.parse_args(argv)

    izlenen = izlenen_seti(kok)
    if izlenen is None:
        print("HATA: `git ls-files` alınamadı; hangi dosyanın korumalı olduğunu bilemiyoruz. "
              "Hiçbir şey uygulanmadı (fail-closed).")
        return 5

    bulgu, reddedilen = siniflandir(kok, izlenen)
    toplam = sum(b["bayt"] for b in bulgu)
    kategori_say = {}
    for b in bulgu:
        kategori_say[b["kategori"]] = kategori_say.get(b["kategori"], 0) + 1

    print(f"Aday artifact: {len(bulgu)} dosya, {toplam / 1048576:.1f} MB | "
          f"yasaklı olduğu için elendi: {len(reddedilen)} | korunan izlenen dosya: "
          f"{len(izlenen)}")
    for kod, adet in sorted(kategori_say.items(), key=lambda kv: -kv[1]):
        print(f"  [{kod}] {adet}")
    if not secim.ci:
        for b in bulgu[:40]:
            print(f"    {b['goreli']}  ({b['bayt']} bayt)")
        if len(bulgu) > 40:
            print(f"    … ve {len(bulgu) - 40} dosya daha")

    if reddedilen:
        print("  NOT: log/anahtar/arsiv yolları temizlik kapsamı DIŞINDIR — oradaki veri "
              "bir daha geri gelmez ve denetim izi olur.")

    if not bulgu:
        print("Temizlenecek üretilebilir artk yok.")
        return 0
    if secim.ci or not (secim.uygula or secim.kaynakli_sil):
        print("Kuru koşum: hiçbir şey silinmedi/taşınmadı. Uygulamak için --uygula "
              "(ya da --kaynakli-sil).")
        return 0

    cikis, manifest = uygula(bulgu, kok, kaynakli_sil=secim.kaynakli_sil)
    print(f"İşlem bitti, kayıt: {manifest}" if manifest else "İşlem bitti (kayıt yok).")
    return cikis


if __name__ == "__main__":
    try:
        raise SystemExit(calistir())
    except Exception as hata:                       # noqa: BLE001 — ajan çökmez, turu durdurur
        print(f"Temizlik ajanı beklenmeyen hata: {type(hata).__name__}: {str(hata)[:160]}")
        raise SystemExit(6)
