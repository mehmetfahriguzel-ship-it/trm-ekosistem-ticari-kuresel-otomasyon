import re

html_file = r"C:\Users\Habitat\Desktop\sosyal_imece_kuresel_ekosistem\SOSYAL_IMECE_PROJESI_BESLI_KONTROL_PANELI.html"

with open(html_file, 'r', encoding='utf-8') as f:
    content = f.read()

# 1) </body> etiketini bul
body_idx = content.rfind('</body>')
if body_idx < 0:
    print("❌ </body> bulunamadı!")
    exit(1)

# 2) </body>'den sonrasını kes
clean = content[:body_idx + 7]  # </body> dahil

# 3) </html> ekle
if '</html>' not in clean:
    clean += '\n</html>'

# 4) Kaydet
with open(html_file, 'w', encoding='utf-8') as f:
    f.write(clean)

print(f"✅ HTML temizlendi! Boyut: {len(clean):,} karakter")
print("👉 Şimdi: python kontrol_merkezi.py")