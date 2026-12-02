# -*- coding: utf-8 -*-
"""Phase 2 cleanup: move junk files to _DELETED_BACKUP."""
import os, shutil, fnmatch

ROOT = os.path.dirname(os.path.abspath(__file__))
TRASH = os.path.join(ROOT, "_DELETED_BACKUP")
os.makedirs(TRASH, exist_ok=True)

# root-level files to move (exact names / patterns)
patterns = [
    "*.KESIN_YEDEK_*", "*.ONCESI_YEDEK", "*.bak",
    "*.yedek", "*.yedek_*",
    "temizle.py", "fix.py", "FIX.py", "KESIN_COZUM.py", "DUZELT.py",
    "onarim.py", "son_temizle.py", "v10_motor.html",
]
# also kontrol_merkezi.py.yedek covered by *.yedek

moved = []
for fn in os.listdir(ROOT):
    fp = os.path.join(ROOT, fn)
    if not os.path.isfile(fp):
        continue
    if any(fnmatch.fnmatch(fn, p) for p in patterns):
        dst = os.path.join(TRASH, fn)
        shutil.move(fp, dst)
        moved.append(fn)

# pasted files anywhere at root level
for fn in os.listdir(ROOT):
    fp = os.path.join(ROOT, fn)
    if os.path.isfile(fp) and ("pasted_text" in fn.lower() or "pasted" in fn.lower()):
        dst = os.path.join(TRASH, fn)
        if not os.path.exists(dst):
            shutil.move(fp, dst); moved.append(fn)

# empty .json at root
for fn in os.listdir(ROOT):
    fp = os.path.join(ROOT, fn)
    if os.path.isfile(fp) and fn.lower().endswith(".json") and os.path.getsize(fp) == 0:
        dst = os.path.join(TRASH, fn)
        if not os.path.exists(dst):
            shutil.move(fp, dst); moved.append(fn)

# __pycache__ / .pyc / .DS_Store — skip vendored env dirs
SKIP = {".venv", "venv", ".user-python", ".python-libs", ".python-user", "node_modules",
        "site-packages", ".git", "gstack", "yedeklerim_arşiv", "yedekler", "Uluslararası TRM Otonom Eko Sistemi",
        "kurmakistediginfirmaadi", "_DELETED_BACKUP", "Sosyal İmece Sisteminde Neler Var Tam Rapor"}
removed_dirs = 0
removed_files = 0
for dirpath, dirnames, filenames in os.walk(ROOT):
    rel = os.path.relpath(dirpath, ROOT)
    top = rel.split(os.sep)[0] if rel != "." else ""
    if top in SKIP or (rel != "." and top == ""):
        continue
    dirnames[:] = [d for d in dirnames if d not in SKIP and d != "__pycache__"]
    for d in list(dirnames):
        dp = os.path.join(dirpath, d)
        if d == "__pycache__":
            shutil.rmtree(dp, ignore_errors=True)
            removed_dirs += 1
    for fn in filenames:
        if fn.endswith(".pyc") or fn == ".DS_Store":
            fp = os.path.join(dirpath, fn)
            try:
                os.remove(fp); removed_files += 1
            except OSError:
                pass

print("MOVED %d files:" % len(moved))
for m in moved: print("  ", m)
print("REMOVED __pycache__ dirs: %d, pyc/DS_Store files: %d" % (removed_dirs, removed_files))
