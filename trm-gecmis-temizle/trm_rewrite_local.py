"""Yerel (itilmemis) commit'leri plumbing ile yeniden yazar: blob'lardaki gercek
numara/ad sentetik degerle degisir. Calisma agacina, index'e ve reflog'a dokunmaz;
yalnizca yeni commit nesneleri uretir ve refs/heads/main'i gunceller.

Geri donus: git update-ref refs/heads/main <yedek-oner-scrub-20261022 sha>
"""
import os
import subprocess
import sys
import tempfile

REPO = os.environ.get("TRM_REPO", r"C:\Users\Habitat\Desktop\trm-ekosistem-ticari-kuresel-otomasyon")
SCRIB = os.environ.get("TRM_SCRUB", r"C:\Users\Habitat\Desktop\trm-gecmis-temizle\trm_scrub_index.py")
BASE = os.environ.get("TRM_BASE", "origin/main")
TEMPO = tempfile.mkdtemp(prefix="trm_scrub_")


def git(*args, env=None, data=None):
    sonuc = subprocess.run(("git",) + args, capture_output=True,
                           input=data, cwd=REPO, env=env)
    if sonuc.returncode != 0:
        raise SystemExit(f"git {args} basarisiz:\n{sonuc.stderr.decode(errors='replace')}")
    return sonuc.stdout


def with_index(yol):
    env = dict(os.environ)
    env["GIT_INDEX_FILE"] = yol
    return env


def main():
    eski_head = git("rev-parse", "refs/heads/main").decode().strip()
    sirali = git("rev-list", "--reverse", f"{BASE}..refs/heads/main").decode().split()
    eslesme = {}
    parent = git("rev-parse", BASE).decode().strip()

    for eski in sirali:
        dizin = os.path.join(TEMPO, f"index-{eski[:12]}")
        env = with_index(dizin)
        git("read-tree", eski, env=env)
        subprocess.run(("python", SCRIB), env=env, cwd=REPO, check=True)
        agac = git("write-tree", env=env).decode().strip()

        bilgi = git("show", "-s", "--format=%an\n%ae\n%aI\n%cn\n%ce\n%cI\n%P", eski).decode().split("\n")
        ad, eposta, atarih, cad, ceposta, ctarih, parentlar = bilgi[:7]
        govde = git("log", "-1", "--format=%B", eski)

        yeni_parentlar = [eslesme.get(p, p) for p in parentlar.split()]
        args = ["commit-tree", agac]
        for p in (yeni_parentlar or [parent]):
            args += ["-p", p]
        ortam = dict(os.environ, GIT_AUTHOR_NAME=ad, GIT_AUTHOR_EMAIL=eposta,
                     GIT_AUTHOR_DATE=atarih, GIT_COMMITTER_NAME=cad,
                     GIT_COMMITTER_EMAIL=ceposta, GIT_COMMITTER_DATE=ctarih)
        yeni = git(*args, env=ortam, data=govde).decode().strip()
        eslesme[eski] = yeni
        print(f"{eski[:8]} -> {yeni[:8]}  ({ad})", flush=True)

    yeni_head = eslesme[sirali[-1]]
    if yeni_head == eski_head:
        print("DEGISIKLIK YOK")
        return
    git("update-ref", "refs/heads/main", yeni_head, eski_head)
    print(f"main: {eski_head[:8]} -> {yeni_head[:8]}")


if __name__ == "__main__":
    main()
