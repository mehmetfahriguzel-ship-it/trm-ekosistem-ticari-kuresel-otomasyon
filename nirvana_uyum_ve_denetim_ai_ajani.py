# -*- coding: utf-8 -*-
"""
NIRVANA UYUM VE DENETİM AI AJANI v1.0 — Yapılandırma Tutarlılık Denetçisi
=====================================================================
Klasördeki dosyaların, yapılandırmaların ve emniyet kurallarının birbiriyle
çakışıp çakışmadığını denetler ve raporlar.

Denetim kapsamı:
  - Panel HTML'in çağırdığı endpoint'ler kontrol_merkezi.py'de tanımlı mı?
  - PANEL_CANDIDATES'teki dosyalar diskte var mı?
  - .bat başlatıcılar var olan dosyalara mı işaret ediyor?
  - Kritik JSON yapılandırmaları parse oluyor mu?
  - Egress allowlist ile koddaki sabit URL'ler çelişiyor mu?

TASARIM: Salt-okunur denetim + JSON rapor. Hiçbir dosyayı değiştirmez.
"""
from __future__ import annotations

import ast
import json
import os
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import sys
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


BASE_DIR = Path(__file__).resolve().parent
STATE_DIR = BASE_DIR / "data" / "nirvana_emniyet"
os.makedirs(STATE_DIR, exist_ok=True)
RAPOR_YOLU = STATE_DIR / "uyum_denetim_raporu.json"

PANEL_HTML = "SOSYAL_IMECE_PROJESI_BESLI_KONTROL_PANELI.html"
BACKEND = "kontrol_merkezi.py"


def _flask_rotalari() -> set[str]:
    """kontrol_merkezi.py içindeki @app.route(...) yollarını AST ile çıkarır."""
    yollar = set()
    try:
        agac = ast.parse((BASE_DIR / BACKEND).read_text(encoding="utf-8-sig"))
        for dugum in ast.walk(agac):
            if isinstance(dugum, ast.Call) and isinstance(dugum.func, ast.Attribute):
                if dugum.func.attr == "route" and dugum.args:
                    ilk = dugum.args[0]
                    if isinstance(ilk, ast.Constant) and isinstance(ilk.value, str):
                        yollar.add(ilk.value)
    except Exception:
        pass
    return yollar


def _panel_endpointleri() -> set[str]:
    """Panel HTML içindeki fetch('/...') ve axios benzeri çağrıları çıkarır."""
    yollar = set()
    try:
        txt = (BASE_DIR / PANEL_HTML).read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r'''(?:fetch|apiFetch|safeFetch|post|request)\s*\(\s*[`'"]([^`'"]+)''', txt):
            u = m.group(1)
            if u.startswith("/"):
                yollar.add(u.split("?")[0])
        for m in re.finditer(r'''["'`](/[a-zA-Z0-9_\-/]+)["'`]''', txt):
            yollar.add(m.group(1))
    except Exception:
        pass
    # bariz statik varlıkları ele
    return {y for y in yollar if not y.startswith(("/static", "/media_out", "/css", "/js", "/img"))}


def _rota_eslesir(paneller: set[str], rotalar: set[str]) -> tuple[set[str], set[str]]:
    """Panel endpoint'lerini Flask rotalarıyla eşleştirir (prefix toleranslı)."""
    eslesen, eksik = set(), set()
    rota_norm = {r.rstrip("/") or "/" for r in rotalar}
    for p in paneller:
        pn = p.rstrip("/") or "/"
        if pn in rota_norm:
            eslesen.add(p)
            continue
        # /panel/x -> /x veya /x -> /panel/x toleransı
        adaylar = {pn, pn.replace("/panel/", "/", 1), "/panel" + pn}
        if any(a in rota_norm for a in adaylar):
            eslesen.add(p)
        else:
            eksik.add(p)
    return eslesen, eksik


def _bat_denetimi() -> list[dict]:
    """Bat dosyalarındaki dosya referanslarını doğrular.
    'ren "kaynak" "hedef"' satırlarında KAYNAK var olmalı, hedef yeni isimdir.
    """
    bulgular = []
    try:
        for bat in BASE_DIR.glob("*.bat"):
            try:
                icerik = bat.read_text(encoding="utf-8", errors="replace")
                for satir in icerik.splitlines():
                    s = satir.strip()
                    if s.lower().startswith("ren "):
                        m = re.search(r'ren\s+"([^"]+)"\s+"([^"]+)"', s, re.I)
                        if m and not (BASE_DIR / m.group(1)).exists():
                            bulgular.append({"dosya": bat.name, "hedef": m.group(1),
                                             "anomali": "REN_KAYNAK_EKSIK"})
                        continue
                    for m in re.finditer(r'(?i)(?:py|python|streamlit)[^\n]*?([A-Za-z0-9_çğıöşüÇĞİÖŞÜ\.\-]+\.(?:py|html))', s):
                        hedef = m.group(1)
                        if not (BASE_DIR / hedef).exists():
                            bulgular.append({"dosya": bat.name, "hedef": hedef, "anomali": "BAT_HEDEF_EKSIK"})
            except Exception:
                pass
    except Exception:
        pass
    return bulgular


def _sabit_url_tarama() -> list[str]:
    """Kök .py dosyalarındaki http(s) URL'lerini topla (allowlist karşılaştırması için)."""
    url_re = re.compile(r'https?://([A-Za-z0-9.\-]+)')
    hostlar = set()
    try:
        for py in list(BASE_DIR.glob("*.py"))[:400]:
            try:
                txt = py.read_text(encoding="utf-8-sig", errors="replace")
                hostlar.update(u.lower() for u in url_re.findall(txt))
            except Exception:
                pass
    except Exception:
        pass
    return sorted(h for h in hostlar if h and "." in h)


def _allowlist_uyumu() -> list[dict]:
    bulgular = []
    try:
        import nirvana_emniyet_kalkani as kalkan
        izinli = kalkan.ALLOWLIST
    except Exception:
        izinli = set()
    for host in _sabit_url_tarama():
        izinli_mi = any(host == a or host.endswith("." + a) for a in izinli)
        if not izinli_mi and not host.endswith((".com.tr", ".example.com")):
            # yaygın zararsız/vendored hostları raporla ama düşük öncelik
            bulgular.append({"host": host, "allowlist": False, "onem": "bilgi"})
    return bulgular


def denetim_calistir() -> dict:
    """Tam uyum denetimi. Asla raise etmez, hiçbir dosyayı değiştirmez."""
    try:
        rotalar = _flask_rotalari()
        paneller = _panel_endpointleri()
        eslesen, eksik = _rota_eslesir(paneller, rotalar)

        panel_var = (BASE_DIR / PANEL_HTML).exists()
        backend_var = (BASE_DIR / BACKEND).exists()

        json_sorunlari = []
        for jf in ["worker_status.json", "nirvana_saglik_raporu.json",
                   "yedekleme_log.json", "config.json"]:
            p = BASE_DIR / jf
            if p.exists():
                try:
                    json.loads(p.read_text(encoding="utf-8-sig"))
                except Exception as exc:
                    json_sorunlari.append({"dosya": jf, "hata": str(exc)[:80]})

        rapor = {
            "timestamp": datetime.now().isoformat(),
            "ajan": "nirvana_uyum_denetim",
            "kritik_dosyalar": {"panel_html": panel_var, "backend": backend_var},
            "flask_rota_sayisi": len(rotalar),
            "panel_endpoint_sayisi": len(paneller),
            "eslesen_endpoint": sorted(eslesen),
            "eksik_endpoint": sorted(eksik),
            "bat_sorunlari": _bat_denetimi(),
            "json_sorunlari": json_sorunlari,
            "allowlist_uyumsuz_hostlar": _allowlist_uyumu(),
        }
        sorun = (not panel_var or not backend_var or bool(eksik)
                 or bool(json_sorunlari) or bool(rapor["bat_sorunlari"]))
        rapor["durum"] = "UYUMSUZ" if sorun else "UYUMLU"
        try:
            RAPOR_YOLU.write_text(json.dumps(rapor, ensure_ascii=False, indent=2),
                                  encoding="utf-8")
        except Exception:
            pass
        return rapor
    except Exception as exc:
        return {"timestamp": datetime.now().isoformat(), "ajan": "nirvana_uyum_denetim",
                "durum": f"HATA:{exc.__class__.__name__}", "eksik_endpoint": []}


if __name__ == "__main__":
    print("[Nirvana Uyum ve Denetim AI Ajani]")
    rapor = denetim_calistir()
    print(json.dumps(rapor, ensure_ascii=False, indent=2)[:6000])
