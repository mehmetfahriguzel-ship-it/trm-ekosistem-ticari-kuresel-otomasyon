# -*- coding: utf-8 -*-
"""ASCII giriş noktası: dosya adı Türkçe 'ı' içeren satıs_donus_zıncırı.py dosyasını çalıştırır."""
from pathlib import Path
import runpy

_ROOT = Path(__file__).resolve().parent
_TARGET = _ROOT / ("sat\u0131s_donus_z\u0131nc\u0131r\u0131.py")

if not _TARGET.is_file():
    raise SystemExit(f"Hedef bulunamadı: {_TARGET.name}")

runpy.run_path(str(_TARGET), run_name="__main__")
