# -*- coding: utf-8 -*-
"""Birlesik klasordeki eski mutlak yollari yeni kok'e cevirir (v4).
Eski kok adinin devamı gelen metinleri (orn. sosyal_imece_kuresel_ekosistem)
bozmamak icin kelime-siniri lookahead kullanir."""
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
NEW = ROOT
EXT = {'.py', '.bat', '.ps1', '.sh', '.html', '.htm', '.json', '.js',
       '.ts', '.cmd', '.vbs', '.txt', '.md', '.yml', '.yaml', '.cfg',
       '.ini'}

ESC = NEW.replace('\\', '\\\\')
FWD = NEW.replace('\\', '/')

OLD_ROOTS = [
    'C:\\Users\\Habitat\\Desktop\\sosyal_imece_kuresel_ekosistem',
    'C:\\Users\\Habitat\\Desktop\\sosyal_imece_kuresel_ekosistem',
    'C:\\Users\\Habitat\\Desktop\\sosyal_imece_kuresel_ekosistem',
    'C:\\Users\\Habitat\\Desktop\\sosyal_imece_kuresel_ekosistem',
    'C:\\Users\\Habitat\\Desktop\\sosyal_imece_kuresel_ekosistem',
]

def varyantlar(eski):
    yield eski
    yield eski.replace('\\', '\\\\')
    yield eski.replace('\\', '/')
    yield eski.replace('\\', '\\/')

# (regex, yeni_deger) — lookahead: eski kok'ten sonra harf/rakam/_ gelmemeli
SINIR = r'(?![A-Za-z0-9_ÇĞİÖŞÜçğıöşü])'
patterns = []
for eski in OLD_ROOTS:
    for v in varyantlar(eski):
        if '\\\\' in v:
            yeni = ESC
        elif '/' in v and '\\' not in v:
            yeni = FWD
        else:
            yeni = NEW
        patterns.append((re.compile(re.escape(v) + SINIR), yeni))

# once en uzun eski kok once eslesin
patterns.sort(key=lambda x: -len(x[0].pattern))

degisen = []
for dp, dn, fn in os.walk(ROOT):
    low = dp.lower()
    if any(x in low for x in ('node_modules', '.git', '.venv', 'venv',
                              '__pycache__', '_yedek', 'yedek_birlestirme')):
        continue
    for f in fn:
        if os.path.splitext(f)[1].lower() not in EXT:
            continue
        p = os.path.join(dp, f)
        try:
            t = open(p, encoding='utf-8', errors='ignore').read()
        except Exception:
            continue
        o = t
        for rx, yeni in patterns:
            t = rx.sub(lambda m, y=yeni: y, t)
        if t != o:
            try:
                open(p, 'w', encoding='utf-8').write(t)
                degisen.append(os.path.relpath(p, ROOT))
            except Exception as e:
                print('YAZMA HATASI', p, e)

print('degisen dosya:', len(degisen))
for d in degisen:
    print(' ', d)
