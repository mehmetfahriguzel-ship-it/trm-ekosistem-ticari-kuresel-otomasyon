import os
import re

KLSOR = r"C:\Users\Habitat\Desktop\sosyal_imece_kuresel_ekosistem"
html_file = os.path.join(KLSOR, "SOSYAL_IMECE_PROJESI_BESLI_KONTROL_PANELI.html")
py_file = os.path.join(KLSOR, "kontrol_merkezi.py")

# 1) Yedek dosyayı bul ve geri yükle
yedekler = [f for f in os.listdir(KLSOR) if f.endswith(".KESIN_YEDEK_")]
if yedekler:
    yedekler.sort(reverse=True)
    yedek_dosya = os.path.join(KLSOR, yedekler[0])
    import shutil
    shutil.copy2(yedek_dosya, html_file)
    print(f"✅ Yedek geri yüklendi: {yedekler[0]}")
else:
    print("❌ Yedek dosya bulunamadı!")
    exit(1)

# 2) kontrol_merkezi.py'yi düzelt
if os.path.exists(py_file):
    with open(py_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Syntax hatalarını düzelt
    content = content.replace("-- coding: utf-8 --", "# -*- coding: utf-8 -*-")
    content = content.replace("from future import annotations", "from __future__ import annotations")
    content = content.replace("from flask import Flask", "from flask import Flask")
    
    # PANEL_CANDIDATES listesini düzelt
    old_candidates = '''PANEL_CANDIDATES = [
    os.path.join(BASE_DIR, "SOSYAL_IMECE_UCLU_KONTROL_PANELI.html"),
    os.path.join(BASE_DIR, "SOSYAL_IMECE_UCLU_KONTROL_PANELİ.html"),
    os.path.join(BASE_DIR, "Sosyal İmece Sistemi Yönetim ve Denetim PaneliSOSYAL_IMECE_UCLU_KONTROL_PANEL.html"),
]'''
    
    new_candidates = '''PANEL_CANDIDATES = [
    os.path.join(BASE_DIR, "SOSYAL_IMECE_PROJESI_BESLI_KONTROL_PANELI.html"),
    os.path.join(BASE_DIR, "SOSYAL_IMECE_UCLU_KONTROL_PANELI.html"),
]'''
    
    if old_candidates in content:
        content = content.replace(old_candidates, new_candidates)
        print("✅ PANEL_CANDIDATES düzeltildi")
    
    # main() fonksiyonunu düzelt
    old_main = '''def main():
    src = os.path.join(BASE_DIR, "SOSYAL_IMECE_UCLU_KONTROL_PANELI.html")
    dst = os.path.join(BASE_DIR, "SOSYAL_IMECE_UCLU_KONTROL_PANELİ.html")
    if os.path.exists(src) and not os.path.exists(dst):
        try:
            import shutil
            shutil.copy2(src, dst)
        except Exception:
            pass
    app = create_app()'''
    
    new_main = '''def main():
    app = create_app()'''
    
    if old_main in content:
        content = content.replace(old_main, new_main)
        print("✅ main() fonksiyonu düzeltildi")
    
    with open(py_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ kontrol_merkezi.py düzeltildi")

print("\n🎉 DÜZELTME TAMAMLANDI!")
print("👉 Şimdi: python kontrol_merkezi.py")