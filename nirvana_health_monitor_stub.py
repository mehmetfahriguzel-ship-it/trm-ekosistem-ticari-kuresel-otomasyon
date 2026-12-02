# -*- coding: utf-8 -*-
"""ASCII giriş noktası: dosya adı Türkçe 'ı' içeren nırvana_health_monıtor.py dosyasını çalıştırır."""
from pathlib import Path
import runpy

_ROOT = Path(__file__).resolve().parent
_TARGET = _ROOT / ("n\u0131rvana_health_mon\u0131tor.py")

if not _TARGET.is_file():
    raise SystemExit(f"Hedef bulunamadı: {_TARGET.name}")

runpy.run_path(str(_TARGET), run_name="__main__")
