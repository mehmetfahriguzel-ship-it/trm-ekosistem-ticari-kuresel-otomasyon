"""bridge.py - jarvis_local project bridge (stdlib only, no network).

Discovers the host project's own scripts and SQLite databases and exposes
read-only summaries plus an explicitly gated script runner. Nothing in this
module reads or prints secret values.
"""

from __future__ import annotations

import fnmatch
import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

# Windows console default codepage cannot encode Turkish glyphs.
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass

DEFAULTS = {
    "max_results": 40,
    "max_depth": 3,
    "script_extensions": [".py"],
    "database_extensions": [".db", ".sqlite", ".sqlite3"],
    "data_extensions": [".json", ".csv", ".xlsx", ".xls", ".toml", ".yaml", ".yml"],
    "skip_dirs": [
        ".git", ".aider.tags.cache.v4", ".deps_v5", ".vendor", ".venv",
        "__pycache__", "venv", "env", "node_modules", "site-packages",
        "logs", "arsiv", "archive", ".idea", ".vscode", "build", "dist",
        "JARVIS-V2", "jarvis_local",
    ],
    "deny_name_patterns": [
        r"\.env", r"secret", r"credential", r"api_?keys?", r"drive-key",
        r"service_account", r"service-account", r"oauth", r"password", r"parola",
        r"sifre", r"\.(?:pem|key|p12|pfx|kdbx)$", r"id_rsa", r"token",
    ],
    "subprocess_timeout_seconds": 120,
    "max_output_chars": 4000,
    "database_row_counts": True,
    "database_table_limit": 40,
}

# A script name matching this needs an explicit second confirmation.
DESTRUCTIVE_NAME = re.compile(
    r"(?:^|_)(?:sil|delete|remove|wipe|format|reset|backup_restore|deploy|poweroff|shutdown|restart)(?:$|_)",
    re.I,
)


class BridgeError(Exception):
    """Raised when a bridge request cannot be honoured safely."""


class Bridge:
    def __init__(self, project_root, config=None):
        self.root = Path(project_root).resolve()
        cfg = dict(DEFAULTS)
        cfg.update((config or {}).get("bridge") or {})
        self.cfg = cfg
        self._skip = {d.lower() for d in cfg["skip_dirs"]}
        self._deny = [re.compile(p, re.I) for p in cfg["deny_name_patterns"]]
        self._script_ext = {e.lower() for e in cfg["script_extensions"]}
        self._db_ext = {e.lower() for e in cfg["database_extensions"]}
        self._data_ext = {e.lower() for e in cfg.get("data_extensions", [])}

    # ---------------------------------------------------------------- discovery

    def _is_denied(self, rel: Path) -> bool:
        text = rel.as_posix()
        return any(pattern.search(text) for pattern in self._deny)

    def _walk(self):
        """Yield (abs_path, rel_path) for project files, honouring depth/skip/deny."""
        max_depth = int(self.cfg["max_depth"])
        root_parts = len(self.root.parts)
        for dirpath, dirnames, filenames in os.walk(self.root):
            current = Path(dirpath)
            depth = len(current.parts) - root_parts
            dirnames[:] = sorted(
                d for d in dirnames
                if d.lower() not in self._skip and not d.startswith(".")
            )
            if depth >= max_depth:
                dirnames[:] = []
            for name in sorted(filenames):
                abs_path = current / name
                rel = abs_path.relative_to(self.root)
                if self._is_denied(rel):
                    continue
                yield abs_path, rel

    def _iter_with_ext(self, extensions):
        for abs_path, rel in self._walk():
            if abs_path.suffix.lower() in extensions:
                yield abs_path, rel

    def list_scripts(self, limit=None):
        """Return project scripts as [{path, name, size_kb, modified}]."""
        limit = int(limit or self.cfg["max_results"])
        found = []
        for abs_path, rel in self._iter_with_ext(self._script_ext):
            try:
                stat = abs_path.stat()
            except OSError:
                continue
            if stat.st_size == 0:
                continue
            found.append({
                "path": rel.as_posix(),
                "name": abs_path.stem,
                "size_kb": round(stat.st_size / 1024.0, 1),
                "modified": time.strftime("%Y-%m-%d %H:%M", time.localtime(stat.st_mtime)),
            })
            if len(found) >= limit:
                break
        return found

    def list_databases(self, limit=None):
        """Return project databases as [{path, size_kb, tables}]"""
        limit = int(limit or self.cfg["max_results"])
        found = []
        for abs_path, rel in self._iter_with_ext(self._db_ext):
            try:
                stat = abs_path.stat()
            except OSError:
                continue
            entry = {
                "path": rel.as_posix(),
                "name": abs_path.stem,
                "size_kb": round(stat.st_size / 1024.0, 1),
                "tables": None,
            }
            if self._is_sqlite(abs_path):
                entry["tables"] = len(self._table_names(abs_path) or [])
            found.append(entry)
            if len(found) >= limit:
                break
        return found

    def list_data_files(self, limit=None):
        """Return non-SQLite data/config files (names and sizes only, never values)."""
        limit = int(limit or self.cfg["max_results"])
        found = []
        for abs_path, rel in self._iter_with_ext(self._data_ext):
            try:
                stat = abs_path.stat()
            except OSError:
                continue
            if stat.st_size == 0:
                continue
            found.append({
                "path": rel.as_posix(),
                "name": abs_path.name,
                "kind": abs_path.suffix.lower().lstrip("."),
                "size_kb": round(stat.st_size / 1024.0, 1),
            })
            if len(found) >= limit:
                break
        return found

    def search_files(self, query, limit=None):
        """Case/goname-insensitive filename search over the project tree."""
        limit = int(limit or self.cfg["max_results"])
        needle = str(query or "").strip().lower()
        if not needle:
            return []
        pattern = "*" + needle.strip("*") + "*"
        found = []
        for abs_path, rel in self._walk():
            if fnmatch.fnmatch(rel.as_posix().lower(), pattern) or fnmatch.fnmatch(
                abs_path.stem.lower(), pattern
            ):
                found.append(rel.as_posix())
                if len(found) >= limit:
                    break
        return found

    # ------------------------------------------------------------------- sqlite

    @staticmethod
    def _is_sqlite(path) -> bool:
        try:
            with open(path, "rb") as handle:
                return handle.read(15) == b"SQLite format 3"
        except OSError:
            return False

    @staticmethod
    def _table_names(path):
        try:
            conn = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True, timeout=5)
        except sqlite3.Error:
            return None
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
            return [r[0] for r in rows]
        except sqlite3.Error:
            return None
        finally:
            conn.close()

    def database_report(self, ref, table_limit=None, with_counts=None):
        """Summarise one database: tables, columns and (optionally) row counts.

        ``ref`` is a filename or fragment; it is resolved against discovered DBs.
        Read-only URI is used, so no write lock can be taken on a live project DB.
        """
        table_limit = int(table_limit or self.cfg["database_table_limit"])
        if with_counts is None:
            with_counts = bool(self.cfg["database_row_counts"])

        path = self._resolve_db(ref)
        tables = self._table_names(path)
        if tables is None:
            raise BridgeError(f"Veritabani okunamadi (SQLite degil veya kilitli): {ref}")

        conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, timeout=5)
        report = {"path": path.relative_to(self.root).as_posix(), "tables": [], "truncated": False}
        try:
            for table in tables[:table_limit]:
                info = {"name": table, "columns": [], "rows": None}
                try:
                    info["columns"] = [
                        c[1] for c in conn.execute('PRAGMA table_info("%s")' % table.replace('"', '""'))
                    ]
                except sqlite3.Error:
                    pass
                if with_counts:
                    try:
                        info["rows"] = conn.execute(
                            'SELECT COUNT(*) FROM "%s"' % table.replace('"', '""')
                        ).fetchone()[0]
                    except sqlite3.Error:
                        info["rows"] = None
                report["tables"].append(info)
            report["table_count"] = len(tables)
            report["truncated"] = len(tables) > table_limit
        finally:
            conn.close()
        return report

    def locate_table(self, table_hint):
        """Find the first discovered database containing a table matching ``table_hint``.

        Prefers an exact (case-insensitive) table name over a substring hit.
        """
        hint = str(table_hint or "").strip().lower()
        if not hint:
            raise BridgeError("Tablo adi verilmadi.")
        exact = None
        partial = None
        for entry in self.list_databases(limit=500):
            if entry["tables"] is None:
                continue
            names = self._table_names(self.root / entry["path"]) or []
            lowered = {n.lower(): n for n in names}
            if hint in lowered:
                return entry["path"], lowered[hint]
            if exact is None:
                for key, name in lowered.items():
                    if hint in key or key in hint:
                        partial = (entry["path"], name)
                        break
        if partial:
            return partial
        raise BridgeError("'{}' adina uyan tablo bulunamadi.".format(table_hint))

    def count_rows(self, db_ref, table):
        path = self._resolve_db(db_ref)
        names = self._table_names(path) or []
        if table not in names:
            exact = [n for n in names if n.lower() == table.lower()]
            if not exact:
                raise BridgeError(
                    f"'{table}' tablosu {path.name} icinde yok. "
                    f"Mevcut tablo sayisi: {len(names)}"
                )
            table = exact[0]
        conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, timeout=5)
        try:
            rows = conn.execute('SELECT COUNT(*) FROM "%s"' % table.replace('"', '""')).fetchone()[0]
        finally:
            conn.close()
        return {"database": path.relative_to(self.root).as_posix(), "table": table, "rows": rows}

    # ------------------------------------------------------------------ running

    def resolve_script(self, ref):
        """Resolve a script reference to a path inside the project. Never outside it."""
        needle = str(ref or "").strip().strip("'\"").lower()
        if not needle:
            raise BridgeError("Betik adi bos olamaz.")
        needle = Path(needle.replace("\\", "/")).name
        if not needle.endswith(".py"):
            needle += ".py"

        candidates = [
            (abs_path, rel)
            for abs_path, rel in self._iter_with_ext(self._script_ext)
            if abs_path.name.lower() == needle
        ]
        if not candidates:
            stem = Path(needle).stem
            candidates = [
                (abs_path, rel)
                for abs_path, rel in self._iter_with_ext(self._script_ext)
                if abs_path.stem.lower() == stem
            ]
        if not candidates:
            raise BridgeError(f"Betik bulunamadi: {ref}")
        candidates.sort(key=lambda item: len(item[1].parts))
        abs_path, rel = candidates[0]
        if self._is_denied(rel):
            raise BridgeError(f"Guvenlik kurallasi bu betigi engelliyor: {rel.as_posix()}")
        return abs_path, rel

    def plan_script(self, ref, args=None):
        abs_path, rel = self.resolve_script(ref)
        command = [sys.executable, "-u", str(abs_path)] + list(args or [])
        return {
            "script": rel.as_posix(),
            "command": command,
            "cwd": str(self.root),
            "destructive": bool(DESTRUCTIVE_NAME.search(abs_path.stem)),
        }

    def run_script(self, ref, args=None, execute=False, timeout=None):
        """Run a project script. Without ``execute`` it only returns the plan."""
        plan = self.plan_script(ref, args)
        if not execute:
            plan.update(status="dry-run", message="Calistirilmadi; yalnizca komut planlandi.")
            return plan

        timeout = int(timeout or self.cfg["subprocess_timeout_seconds"])
        started = time.time()
        try:
            proc = subprocess.run(
                plan["command"],
                cwd=plan["cwd"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return {**plan, "status": "timeout", "returncode": None,
                    "elapsed": round(time.time() - started, 2),
                    "message": f"{timeout} sn icinde bitmedi, surec durduruldu."}
        except OSError as exc:
            return {**plan, "status": "error", "returncode": None, "message": str(exc)}

        limit = int(self.cfg["max_output_chars"])
        out = (proc.stdout or "")[:limit]
        err = (proc.stderr or "")[:limit]
        return {
            **plan,
            "status": "ok" if proc.returncode == 0 else "failed",
            "returncode": proc.returncode,
            "elapsed": round(time.time() - started, 2),
            "stdout": out,
            "stderr": err,
            "stdout_truncated": len(proc.stdout or "") > limit,
        }

    # ----------------------------------------------------------------- helpers

    def _resolve_db(self, ref):
        needle = str(ref or "").strip().strip("'\"").lower()
        databases = self.list_databases(limit=500)
        if not databases:
            raise BridgeError("Projede SQLite veritabani bulunamadi.")
        if needle:
            matches = [d for d in databases if Path(d["path"]).name.lower() == needle + ".db"
                       or Path(d["path"]).name.lower() == needle
                       or needle in d["path"].lower()]
            if not matches:
                raise BridgeError(f"Veritabani bulunamadi: {ref}")
            chosen = matches[0]
        else:
            chosen = max(databases, key=lambda d: d["size_kb"])
        return (self.root / chosen["path"]).resolve()

    def summary(self):
        """Exact inventory counts from one full (depth-bounded) walk.

        Listing commands are capped at ``max_results`` for display; counts here
        must not inherit that cap or "durum" would report the cap as the total.
        """
        scripts = databases = data_files = 0
        sqlite_databases = 0
        for abs_path, _rel in self._walk():
            ext = abs_path.suffix.lower()
            if ext in self._script_ext:
                scripts += 1
            elif ext in self._db_ext:
                databases += 1
                if self._is_sqlite(abs_path):
                    sqlite_databases += 1
            elif ext in self._data_ext:
                data_files += 1
        return {
            "project": self.root.name,
            "root": str(self.root),
            "scripts": scripts,
            "databases": databases,
            "sqlite_databases": sqlite_databases,
            "data_files": data_files,
            "display_cap": int(self.cfg["max_results"]),
        }
