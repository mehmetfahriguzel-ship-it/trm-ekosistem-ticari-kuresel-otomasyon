"""git filter-branch index-filter: gercek numarayi/adi blob'larda sentetik degerle degistir.

Calisma agacina dokunmaz, yalnizca yazilmakta olan index'i yeniden yazar;
boylece Windows'taki uzun yol / buyuk-kucuk harf cakisma sorunlari devreye girmez.
"""
import os
import subprocess
import sys

HANDLAR = {
    "TRM WhatsApp Paneli.html",
    "ekle.py",
    "otonom_motor.py",
    "tests/test_esnaf_sablonu.py",
    "tests/test_otonom_motor.py",
    "tests/test_aday_havuzu.py",
}
if os.environ.get("TRM_HANDLAR"):
    HANDLAR = set(os.environ["TRM_HANDLAR"].split(";"))

# Sira onemli: once tamsayili kanonik bicim, sonra bare kalan.
KURAL = [
    (b"530 844 83 04", b"530 000 00 00"),
    (b"905308448304", b"905300000000"),
    (b"5308448304", b"5300000000"),
    ("Sanem (Kızım)".encode("utf-8"), "Yakın Sohbet".encode("utf-8")),
    (b"Sanem", b"Yakin"),
]


def git(*args, data=None):
    return subprocess.run(("git",) + args, capture_output=True, input=data, check=True).stdout


def main():
    env = dict(os.environ, GIT_INDEX_FILE=os.environ["GIT_INDEX_FILE"])
    listed = subprocess.run(("git", "ls-files", "-s", "-z"), capture_output=True, env=env, check=True).stdout
    for satir in listed.split(b"\0"):
        if not satir:
            continue
        meta, yol = satir.split(b"\t", 1)
        mode, sha, _stage = meta.split(b" ")
        yol_t = yol.decode("utf-8", "surrogateescape")
        if yol_t not in HANDLAR:
            continue
        veri = git("cat-file", "blob", sha.decode())
        yeni = veri
        for eski, yenisi in KURAL:
            yeni = yeni.replace(eski, yenisi)
        if yeni == veri:
            continue
        yeni_sha = git("hash-object", "-w", "--stdin", "-t", "blob", data=yeni).strip().decode()
        subprocess.run(
            ("git", "update-index", "--cacheinfo", f"{mode.decode()},{yeni_sha},{yol_t}"),
            env=env, check=True,
        )
        print(f"temizlendi: {yol_t}", file=sys.stderr)


if __name__ == "__main__":
    main()
