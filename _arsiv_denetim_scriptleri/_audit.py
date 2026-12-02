# -*- coding: utf-8 -*-
"""One-shot audit script for Sosyal Imece project. Generates audit_report.txt."""
import os, json, ast, hashlib, sys
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", ".streamlit", ".aider.tags.cache.v4", "__pycache__"}

rows = []
hash_map = {}
issues = {"bloat": [], "tiny": [], "dupes": [], "backups": [], "py_errors": [], "json_errors": [], "empty_json": []}
py_count = json_count = 0

for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
    rel_dir = os.path.relpath(dirpath, ROOT)
    for fn in filenames:
        fp = os.path.join(dirpath, fn)
        rel = os.path.normpath(os.path.join(rel_dir, fn)) if rel_dir != "." else fn
        try:
            st = os.stat(fp)
        except OSError:
            continue
        size = st.st_size
        mtime = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        rows.append((rel, size, mtime))
        low = fn.lower()
        ext = os.path.splitext(fn)[1].lower()
        if size > 200 * 1024:
            issues["bloat"].append((rel, size))
        if size < 2048 and ext in (".html", ".py"):
            issues["tiny"].append((rel, size))
        if "kesin_yedek" in low or "oncesi_yedek" in low or low.endswith(".bak") or ".yedek" in low or "yedek_" in low:
            issues["backups"].append((rel, size))
        if ext == ".json" and size == 0:
            issues["empty_json"].append(rel)
        if ext == ".py":
            py_count += 1
            if py_count % 50 == 0:
                print("  py parsed:", py_count, flush=True)
            try:
                src = open(fp, "r", encoding="utf-8", errors="replace").read()
                ast.parse(src)
            except SyntaxError as e:
                issues["py_errors"].append((rel, "line %s: %s" % (e.lineno, e.msg)))
            except Exception as e:
                issues["py_errors"].append((rel, "read err: %s" % e))
        if ext == ".json" and size > 0:
            json_count += 1
            try:
                json.load(open(fp, "r", encoding="utf-8"))
            except Exception as e:
                issues["json_errors"].append((rel, str(e)[:120]))
        if size < 300 * 1024:
            try:
                h = hashlib.md5(open(fp, "rb").read()).hexdigest()
                hash_map.setdefault(h, []).append(rel)
            except Exception:
                pass

for h, names in hash_map.items():
    if len(names) > 1:
        issues["dupes"].append(names)

rows.sort(key=lambda r: r[1], reverse=True)
out = []
out.append("=" * 80)
out.append("SOSYAL IMECE - AUDIT REPORT")
out.append("Generated: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
out.append("Root: " + ROOT)
out.append("Total files: %d" % len(rows))
out.append("=" * 80)
out.append("")
out.append("--- TOP 30 LARGEST FILES ---")
for rel, size, mt in rows[:30]:
    out.append("%12d  %s  %s" % (size, mt, rel))
out.append("")
out.append("--- FLAGS ---")
out.append("BLOAT >200KB (%d):" % len(issues["bloat"]))
for rel, size in issues["bloat"]: out.append("   %12d  %s" % (size, rel))
out.append("TINY <2KB html/py (%d):" % len(issues["tiny"]))
for rel, size in issues["tiny"]: out.append("   %12d  %s" % (size, rel))
out.append("BACKUP-LIKE (%d):" % len(issues["backups"]))
for rel, size in issues["backups"]: out.append("   %12d  %s" % (size, rel))
out.append("PY SYNTAX ERRORS (%d):" % len(issues["py_errors"]))
for rel, msg in issues["py_errors"]: out.append("   %s  -> %s" % (rel, msg))
out.append("JSON PARSE ERRORS (%d):" % len(issues["json_errors"]))
for rel, msg in issues["json_errors"]: out.append("   %s  -> %s" % (rel, msg))
out.append("EMPTY JSON (%d):" % len(issues["empty_json"]))
for rel in issues["empty_json"]: out.append("   %s" % rel)
out.append("DUPLICATE GROUPS (%d):" % len(issues["dupes"]))
for names in issues["dupes"][:200]: out.append("   " + " == ".join(names))
out.append("")
out.append("--- FULL FILE LIST (%d) ---" % len(rows))
for rel, size, mt in rows:
    out.append("%12d  %s  %s" % (size, mt, rel))

with open(os.path.join(ROOT, "audit_report.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("WROTE audit_report.txt  files=%d py=%d json=%d" % (len(rows), py_count, json_count))
print("bloat=%d tiny=%d backups=%d pyerr=%d jsonerr=%d emptyjson=%d dupes=%d" % (
    len(issues["bloat"]), len(issues["tiny"]), len(issues["backups"]),
    len(issues["py_errors"]), len(issues["json_errors"]), len(issues["empty_json"]), len(issues["dupes"])))
