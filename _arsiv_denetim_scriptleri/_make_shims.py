# -*- coding: utf-8 -*-
import os

sablon = '''# -*- coding: utf-8 -*-
"""ASCII giriş noktası: dosya adı Türkçe 'ı' içeren {hedef} dosyasını çalıştırır."""
from pathlib import Path
import runpy

_ROOT = Path(__file__).resolve().parent
_TARGET = _ROOT / ("{escaped}")

if not _TARGET.is_file():
    raise SystemExit(f"Hedef bulunamadı: {{_TARGET.name}}")

runpy.run_path(str(_TARGET), run_name="__main__")
'''

jobs = {
    'TRM_AUTOMATION_ENGINE.py': 'trm_automatıon_engıne.py',
    'NIRVANA_STARTER.py': 'nırvana_starter.py',
    'NIRVANA_HEALTH_MONITOR.py': 'nırvana_health_monıtor.py',
    'SATIS_DONUS_ZINCIRI.py': 'satıs_donus_zıncırı.py',
}

def esc(s):
    return ''.join('\\u%04x' % ord(c) if ord(c) > 127 else c for c in s)

for shim, hedef in jobs.items():
    icerik = sablon.format(hedef=hedef, escaped=esc(hedef))
    with open(shim, 'w', encoding='utf-8') as f:
        f.write(icerik)
    print('yazildi:', shim, '->', hedef, 'var:', os.path.exists(hedef))
