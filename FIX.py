# FIX.py — Kökten temizleyici. Dosyayı aç, çöpü sil, doğru ada kaydet.
import os, re, shutil

KLSOR = r"C:\Users\Habitat\Desktop\sosyal_imece_kuresel_ekosistem"

# 1) Mevcut HTML'i bul (hangi adda olursa olsun)
candidates = [f for f in os.listdir(KLSOR) if f.lower().endswith(".html") and "sosyal" in f.lower()]
if not candidates:
    print("❌ HTML dosyası bulunamadı!")
    input("Çıkmak için Enter...")
    exit(1)

src = os.path.join(KLSOR, candidates[0])
print(f"📄 Bulunan dosya: {candidates[0]}")

# 2) Yedek al
shutil.copy2(src, src + ".ONCESI_YEDEK")
print(f"💾 Yedek alındı: {candidates[0]}.ONCESI_YEDEK")

# 3) Dosyayı oku
with open(src, "r", encoding="utf-8") as f:
    html = f.read()

print(f"📏 Orijinal boyut: {len(html):,} karakter")

# 4) JARVIS v7.1 PORT 5001 bloğunu sil (açık kalan yorum + script)
html = re.sub(
    r'<!--\s*=+\s*JARVIS v7\.1.*?-->.*?(?=<script>\s*\(function\(\)\s*\{\s*\'use strict\';\s*const API_5001)',
    '', html, flags=re.DOTALL
)

# 5) Port 5001 script'lerini sil (API_5001 içerenler)
html = re.sub(
    r'<script>\s*\(function\(\)\s*\{\s*\'use strict\';\s*const API_5001.*?^\}\)\(\);\s*</script>',
    '', html, flags=re.DOTALL | re.MULTILINE
)

# 6) v6 motorunu sil
html = re.sub(
    r'<!--\s*═+\s*TRM · 10 KULE NEON MOTORU v6.*?<!--\s*═+\s*TRM · 10 KULE NEON MOTORU v6 · son\s*═+\s*-->',
    '', html, flags=re.DOTALL
)

# 7) NIRVANA v1.0 bloklarını sil (3 tane var)
html = re.sub(
    r'<!--\s*=+\s*TRM NIRVANA DİNAMİK KULE İZLEME v1\.0\s*=+\s*-->.*?<!--\s*=+\s*TRM NIRVANA DİNAMİK KULE İZLEME BİTİŞ\s*=+\s*-->',
    '', html, flags=re.DOTALL
)

# 8) nrvFix fonksiyonlarını sil (birden fazla var)
html = re.sub(
    r'<style>\s*\.nrv-kule-kart\{display:flex.*?</style>\s*<script>\s*\(function\(\)\s*\{\s*function nrvFix\(\).*?</script>',
    '', html, flags=re.DOTALL
)

# 9) nrv_countdown_box ve nrv_emergencyBtn div'lerini sil
html = re.sub(
    r'<div id="nrv_countdown_box".*?</div>\s*</div>\s*<button id="nrv_emergencyBtn".*?</button>',
    '', html, flags=re.DOTALL
)

# 10) nrv_updateCountdown script'ini sil
html = re.sub(
    r'<script>\s*\(function\(\)\s*\{\s*function nrv_updateCountdown.*?\}\)\(\);\s*</script>',
    '', html, flags=re.DOTALL
)

# 11) Tekrarlanan ledPulse keyframe'lerini temizle (3+ tane var, 1 tane kalsın)
ledpulse_count = len(re.findall(r'@keyframes ledPulse', html))
if ledpulse_count > 1:
    # İlkini bırak, gerisini sil
    first = html.index('@keyframes ledPulse')
    after_first = html[first + 20:]
    html = html[:first + 20] + re.sub(r'/\* LED Lamba.*?@keyframes ledPulse\s*\{[^}]*\}\s*', '', after_first, flags=re.DOTALL)
    print(f"🧹 {ledpulse_count - 1} tekrarlanan ledPulse animasyonu silindi")

# 12) "</body>\n============================================================ -->" gibi çöp satırları sil
html = re.sub(r'</body>\s*=+\s*-->', '</body>', html)

# 13) "</body>" den sonra gelen her şeyi sil (çünkü dosya bozuk, </body> sonrası çöp)
body_idx = html.rfind('</body>')
if body_idx > 0:
    html = html[:body_idx + 7] + '\n</html>'
    print(f"✂️ </body> sonrası {len(html) - body_idx} karakter çöp silindi")

# 14) Doğru dosya adına kaydet (backend'in aradığı isim)
target_name = "SOSYAL_IMECE_UCLU_KONTROL_PANELI.html"
target_path = os.path.join(KLSOR, target_name)

with open(target_path, "w", encoding="utf-8") as f:
    f.write(html)

print(f"\n{'='*60}")
print(f"✅ TEMİZLEME TAMAMLANDI!")
print(f"{'='*60}")
print(f"📄 Kaydedilen: {target_name}")
print(f"📏 Yeni boyut: {len(html):,} karakter")
print(f"🗑️  Silinenler: v6 motoru, NIRVANA x3, nrvFix x4, JARVIS v7.1 port 5001, countdown, ledPulse tekrarları")
print(f"💾 Yedek: {candidates[0]}.ONCESI_YEDEK")
print(f"\n👉 ŞİMDİ:")
print(f"   1. python app.py  (backend'i başlat)")
print(f"   2. Tarayıcıda http://localhost:5000/ aç")
print(f"   3. Ctrl+F5 (hard refresh)")
print(f"{'='*60}")

input("\nÇıkmak için Enter'a bas...")