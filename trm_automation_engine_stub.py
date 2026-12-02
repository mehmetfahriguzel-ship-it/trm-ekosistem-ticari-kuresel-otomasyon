# -*- coding: utf-8 -*-
"""ASCII giriş noktası: dosya adı Türkçe 'ı' içeren trm_automatıon_engıne.py dosyasını çalıştırır."""
from pathlib import Path
import runpy

_ROOT = Path(__file__).resolve().parent
_TARGET = _ROOT / ("trm_automat\u0131on_eng\u0131ne.py")

if not _TARGET.is_file():
    raise SystemExit(f"Hedef bulunamadı: {_TARGET.name}")

runpy.run_path(str(_TARGET), run_name="__main__")
