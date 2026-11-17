# -*- coding: utf-8 -*-
"""guvenlik_kapisi.py — depoya girmiş sır ve mahrem yol denetimi (adları DEĞİŞTİRMEZ).

Ne yapar
  1) `git ls-files` listesinde OLMAMASI gereken yolları arar: sanal ortam, `.env/`
     klasörü, hizmet hesabı JSON'ları, .pem/.key, token.pickle, üye/müşteri arşivi,
     çalışma kuyrukları (logs/, media_out/, .pytest_cache/ ...).
  2) İzlenen METİN dosyalarında sır literali arar: PEM özel anahtarı, AIza...,
     sk-..., ghp_..., xoxb-..., AKIA..., ya29..., JWT, `api_key = "..."` atamaları.
  3) Kurumsal/müşteri kimlik izini (e-posta, telefon, TC no, müşteri listesi)
     uyarı olarak toplar; `--kati` verilmezse turu düşürmez.

Ne YAPMAZ (bilerek)
  - Dosya/klasör ADI değiştirmez. Adlar koda gömülü; CI'da `sys_bin_x86` gibi bir
    ada çevrilmiş kopya bir daha çalışmaz ve geri-çözme haritası depoya giremeyeceği
    için o kopya kalıcı olarak ölü doğar.
  - Ağa çıkmaz, hiçbir dosyayı yazmaz/siler, hiçbir bağlantıyı kesmez.
  - Bulduğu DEĞERİ asla yazmaz: yalnızca alan adı + uzunluk + sha256 ön eki yayınlır.
    Bir değerin varlığı bile buradan sızmez.

Çalıştırma
    python guvenlik_kapisi.py                    # tam rapor
    python guvenlik_kapisi.py --ci               # iş hattı: özet + ilk 10 bulgu
    python guvenlik_kapisi.py --mahrem-okuma-yok # .env benzeri yolların içeriğini okuma
    python guvenlik_kapisi.py --kati             # kimlik izi de turu düşürür

Çıkış kodu
    0 temiz / 2 mahrem yol izleniyor / 3 gerçek sır literali var
    4 hem mahrem yol hem sır / 5 dosya listesi alınamadı / 6 beklenmeyen hata
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import re
import subprocess
import sys
from pathlib import Path

BURADA = Path(__file__).resolve().parent
AZAMI_BAYT = 400_000          # bundan büyük dosya metin sayılmaz
SUNUCU_AZAMI = 10             # --ci modunda ekrana yazılacak bulgu satırı

# İçeriği taranmayacak ağaçlar: üçüncü taraf kod ve arşiv kopyaları. Log/medya/veri
# klasörleri TARAMA DIŞI DEĞİLDİR; sır en çok oraya sızar.
_icerik_atla = (".venv/", ".vendor/", ".aider", "node_modules/", "gstack/",
                "streamlit_env/", "__pycache__/", "htmlcov/", ".pytest_cache/",
                ".mypy_cache/", "backups/", "_arsiv_yedek/", "archives/", "arsiv/",
                "dist/", "build/", ".streamlit/")

# Satırda bu parçalardan hiçbiri yoksa sır regex'leri denemez (büyük hız kazancı,
# aynı kapsama oranı: tüm kurallar en az bir tetikleyici taşır).
_SIR_TETIK = ("key", "token", "secret", "-----begin", "aiza", "sk-", "sk_live_", "sk_",
              "ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_", "xox", "akia",
              "ya29", "eyj", "parola", "şifre", "sifre", "anahtar", "pwd", "passwd",
              "password")

_METIN_UZANTILARI = {".py", ".js", ".ts", ".tsx", ".html", ".htm", ".css", ".json",
                     ".md", ".txt", ".yml", ".yaml", ".bat", ".sh", ".cfg", ".ini",
                     ".toml", ".example", ".csv", ".sql", ".env", ".template"}

# (kod, desen, kritik_mi, ornek_gosterilsin_mi)
MAHREM_KURALLARI = (
    ("hizmet-hesabi", r"(service[_-]?account|google[_-]?key|drive[-_]?key|api[-_]?key)[^/]*\.json$", True, True),
    ("pem-anahtar", r"(?<!cacert)\.pem$|\.(pfx|p12|key)$|(^|/)id_rsa$", True, True),
    ("env-girisi", r"^\.env(/|$)|secrets\.env$|(^|/)\.streamlit/secrets\.toml$", True, True),
    ("token-kaydi", r"token\.pickle$|\.pickle$|(^|/)PyWhatKit_DB\.txt$", True, True),
    ("kisisel-arsiv", r"uteykder|uye_belgesi|uye_arsivi|uye_list|musteri|abone_listesi", True, False),
    ("kasa", r"99_guvenli_kasa|^kasa/", True, False),
    ("sanal-ortam", r"^\.(venv|vendor)/", False, False),
    ("gecmis-tarayici", r"^\.aider", False, True),
    ("calsma-kuyrugu", r"^logs(/|$)|^logs_social(/|$)|(^|/)media_out/|^data_cluster/|"
                       r"^affiliate_scout_output/|scan_report\.json$|^trm-gecmis-temizle/|"
                       r"global_config\.local\.json$|(^|/)gstack/|(^|/)streamlit_env/", False, True),
)

SIR_KURALLARI = (
    ("pem-anahtar", re.compile(r"-----BEGIN (?:[A-Z ]*)?PRIVATE KEY-----")),
    ("google-api", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("openai-bicim", re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b")),
    ("github-token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr|github_pat)_[A-Za-z0-9_]{16,}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b")),
    ("aws-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("stripe-live", re.compile(r"\bsk_live_[0-9A-Za-z]{16,}\b")),
    ("oauth-token", re.compile(r"\bya29\.[0-9A-Za-z_\-]{20,}")),
    ("jwt", re.compile(r"\beyJ[0-9A-Za-z_\-]{8,}\.[0-9A-Za-z_\-]{8,}\.[0-9A-Za-z_\-]{6,}\b")),
    ("atanmis-sir", re.compile(r"(?i)\b([A-Za-z0-9_.\-]*(?:api[_-]?key|access[_-]?token|"
                               r"client[_-]?secret|token|secret|sifre|parola|password|passwd|"
                               r"pwd|anahtar)[A-Za-z0-9_.\-]*)\s*[:=]\s*[\"']([^\"'\s]{16,})[\"']")),
)

# Yerel örnek/şablon değerler gerçek sır sayılmaz.
SABlon = re.compile(r"(?i)(your|ornek|örnek|placeholder|replac|degistir|değiştir|"
                    r"xxxx|aaaa|sifreniz|şifreniz|anahtariniz|giriniz|giriş|dummy|bos|empty)")

KIMLIK_KURALLARI = (
    ("kurum-ifiyesi", re.compile(r"(?i)uluslararas|limited şirket|anonim şirket|ticaret ministry")),
    ("musteri-listesi", re.compile(r"(?i)m[uü]şteri listesi|abone listesi|uye listesi|üye listesi")),
    ("eposta", re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")),
    ("telefon", re.compile(r"(?<!\d)(?:\+90|0)[\s\-]?5[0-9]{2}[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}(?!\d)")),
    ("tc-kimlik", re.compile(r"\b[1-9][0-9]{10}\b")),
)


def _iz(deger: str) -> str:
    return hashlib.sha256(deger.encode("utf-8", "replace")).hexdigest()[:12]


def _goreli(yol: Path, kok: Path) -> str:
    try:
        return yol.relative_to(kok).as_posix()
    except ValueError:
        return yol.as_posix()


def _ornek(goreli: str, cozguler: bool) -> str:
    """Kişisel arşivlerde kişi adını gösterme; yalnızca ilk klasör parçasını göster."""
    if not cozguler:
        return goreli.split("/", 1)[0] + "/…"
    return goreli


def izlenen_yollar(kok: Path = BURADA):
    """`git ls-files` -> [(goreli, Path)]. Git yoksa disk taramasına düşer."""
    try:
        sonuc = subprocess.run(["git", "-C", str(kok), "ls-files", "-z"],
                               capture_output=True, check=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    yollar = []
    for parc in sonuc.stdout.decode("utf-8", "replace").split("\0"):
        if not parc:
            continue
        yollar.append((parc.replace("\\", "/"), kok / parc))
    return yollar


def yedek_liste(kok: Path = BURADA):
    yollar = []
    for yol in kok.rglob("*"):
        if yol.is_file() and ".git" not in yol.relative_to(kok).parts[:1]:
            yollar.append((_goreli(yol, kok), yol))
    return yollar


def mahrem_bulgular(yollar):
    bulun = {}
    for goreli, _ in yollar:
        küçük = goreli.lower()
        for kod, desen, kritik, cozguler in MAHREM_KURALLARI:
            if re.search(desen, küçük):
                kayit = bulun.setdefault(kod, {"adet": 0, "kritik": kritik,
                                               "ornekler": [], "cozguler": cozguler})
                kayit["adet"] += 1
                if len(kayit["ornekler"]) < 3:
                    kayit["ornekler"].append(_ornek(goreli, cozguler))
                break
    return bulun


def _atlanir_mi(küçük: str) -> bool:
    return any(küçük.startswith(p) or ("/" + p.rstrip("/")) in ("/" + küçük)
               for p in _icerik_atla)


def _satir_no(metin: str, konum: int) -> int:
    return metin.count("\n", 0, konum) + 1


# Bir dosyada aynı kural için en fazla bu kadar satır yayınlanır; sayaç doğru kalır.
AZAMI_BULGU_BIR_DOSYA = 12
_RAKAM_DESINI = re.compile(r"[0-9]{9,}")


def metin_denetimi(yollar, kok: Path, mahrem_okuma: bool = True):
    """İzlenen metin dosyalarını TEK okumada, tüm-metin üzerinden tarar.

    Hız: satır satır Python döngüsü yerine regex'ler dosya bütününde çalışır; satır
    numarası yalnız eşleşme bulunca hesaplanır. Dönen bulgularda değerin kendisi
    yoktur: yalnız alan adı + uzunluk + sha256 ön eki.
    """
    kritik_yollar = {goreli.lower() for goreli, _ in yollar if any(
        kritik and re.search(desen, goreli.lower())
        for _kod, desen, kritik, _cozguler in MAHREM_KURALLARI)}
    sir, kimlik = [], []
    taranan = 0
    for goreli, yol in yollar:
        küçük = goreli.lower()
        if _atlanir_mi(küçük):
            continue
        if not mahrem_okuma and küçük in kritik_yollar:
            continue
        if yol.suffix.lower() not in _METIN_UZANTILARI:
            continue
        try:
            if yol.stat().st_size > AZAMI_BAYT:
                continue
            metin = yol.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        taranan += 1
        if not metin:
            continue
        testte = "/tests/" in f"/{goreli}"
        alt = metin.lower()

        if any(t in alt for t in _SIR_TETIK):
            for kod, kural in SIR_KURALLARI:
                for es in itertools.islice(kural.finditer(metin), AZAMI_BULGU_BIR_DOSYA):
                    deger = es.group(2) if kod == "atanmis-sir" else es.group(0)
                    alan = es.group(1) if kod == "atanmis-sir" else kod
                    if SABlon.search(deger):
                        continue
                    sir.append({"dosya": goreli, "satir": _satir_no(metin, es.start()),
                                "kural": kod, "alan": alan, "uzunluk": len(deger),
                                "iz": _iz(deger), "test": testte})

        if ("@" in metin or _RAKAM_DESINI.search(metin)
                or any(t in alt for t in ("uluslararas", "şirket", "musteri", "müşteri",
                                          "abone", "üye", "uye"))):
            for kod, kural in KIMLIK_KURALLARI:
                for es in itertools.islice(kural.finditer(metin), AZAMI_BULGU_BIR_DOSYA):
                    kimlik.append({"dosya": goreli, "satir": _satir_no(metin, es.start()),
                                   "kural": kod, "uzunluk": len(es.group(0)),
                                   "iz": _iz(es.group(0)), "test": testte})
    metin_denetimi.taranan = taranan
    return sir, kimlik


def calistir(argv=None, kok: Path = BURADA) -> int:
    ayirici = argparse.ArgumentParser(description="İzlenen yol ve sır literali denetim kapısı")
    ayirici.add_argument("--ci", action="store_true", help="iş hattı: kısa özet")
    ayirici.add_argument("--mahrem-okuma-yok", action="store_true",
                        help="kritik mahrem yolların içeriğini hiç okuma (yalnız adı raporla)")
    ayirici.add_argument("--kati", action="store_true",
                        help="kimlik izi de turu düşürsün (varsayılan: uyarı)")
    secim = ayirici.parse_args(argv)

    yollar = izlenen_yollar(kok)
    if yollar is None:
        print("`git ls-files` çalışmadı; disk taramasına düşülüyor (listeksiz denetim).")
        yollar = yedek_liste(kok)
    if not yollar:
        print("HATA: denetlenecek dosya listesi boş; depo henüz index'lenmemiş olabilir.")
        return 5

    mahrem = mahrem_bulgular(yollar)
    sir, kimlik = metin_denetimi(yollar, kok, mahrem_okuma=not secim.mahrem_okuma_yok)
    sir_gercek = [b for b in sir if not b["test"]]
    kimlik_gercek = [b for b in kimlik if not b["test"]]

    kritik_adet = sum(k["adet"] for k in mahrem.values() if k["kritik"])
    gurultu_adet = sum(k["adet"] for k in mahrem.values() if not k["kritik"])
    azami = SUNUCU_AZAMI if secim.ci else 200

    print(f"İzlenen dosya: {len(yollar)} (içeriği taranan: {metin_denetimi.taranan}) | "
          f"kritik mahrem yol: {kritik_adet} | üretilmiş/gürültü yol: {gurultu_adet} | "
          f"sır literali: {len(sir_gercek)} (+{len(sir) - len(sir_gercek)} test sablonu) | "
          f"kimlik izi: {len(kimlik_gercek)} gerçek + {len(kimlik) - len(kimlik_gercek)} test")

    for kod, kayit in sorted(mahrem.items(), key=lambda kv: (-kv[1]["kritik"], -kv[1]["adet"])):
        etiket = "KRITIK" if kayit["kritik"] else "GURULTU"
        print(f"  [MAHREM|{etiket}] {kod}: {kayit['adet']} yol -> {', '.join(kayit['ornekler'])}")
    for b in sir_gercek[:azami]:
        print(f"  [SIR] {b['dosya']}:{b['satir']} kural={b['kural']} alan={b['alan']} "
              f"uzunluk={b['uzunluk']} sha={b['iz']}")
    if not secim.ci:
        for b in kimlik_gercek[:60]:
            print(f"  [KIMLIK|uyari] {b['dosya']}:{b['satir']} {b['kural']} "
                  f"uzunluk={b['uzunluk']} sha={b['iz']}")

    print("Not: hiçbir değerin kendisi yazılmadı; satır başına yalnız alan + uzunluk + "
          "sha256 ön eki var. Değerin sızması durumunda anahtar DÖNDÜRÜLMELİ (rotate).")

    if kritik_adet and sir_gercek:
        return 4
    if sir_gercek:
        return 3
    if kritik_adet:
        return 2
    if secim.kati and kimlik_gercek:
        return 2
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(calistir())
    except Exception as hata:                      # noqa: BLE001 — kapı çökmez, turu durdurur
        print(f"Güvenlik kapısı beklenmeyen hata: {type(hata).__name__}: {str(hata)[:160]}")
        raise SystemExit(6)
