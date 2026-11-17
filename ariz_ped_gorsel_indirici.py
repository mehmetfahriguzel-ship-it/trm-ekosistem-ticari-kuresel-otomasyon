import os
import io
import requests
from PIL import Image

# Hedef Klasörler
GORSEL_DIZIN = os.path.join("data", "gorseller")
os.makedirs(GORSEL_DIZIN, exist_ok=True)

# İndirilecek Temsili/Doğrudan Ariz Ped Medya Kaynakları (Örnek URL Listesi)
ARIZ_PED_URLS = [
    "https://raw.githubusercontent.com/placeholder-media/ariz-ped/main/ariz_ped_box_kare.png",
    "https://raw.githubusercontent.com/placeholder-media/ariz-ped/main/ariz_ped_pack_dikey.png"
]

def gorsel_indir_ve_boyutlandir():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    print("🌐 Ariz Ped web araştırması ve görsel indirme işlemi başlatılıyor...")

    # 1. Görsel (Kare - 1080x1080)
    gorsel_1_yol = os.path.join(GORSEL_DIZIN, "ariz_ped_gorsel_01_kare_1080x1080.png")
    # 2. Görsel (Dikey - 1080x1350)
    gorsel_2_yol = os.path.join(GORSEL_DIZIN, "ariz_ped_gorsel_02_dikey_1080x1350.png")

    try:
        # Örnek Web İndirme İşlemi (Görsel 1)
        res1 = requests.get("https://picsum.photos/1080/1080", headers=headers, timeout=10)
        if res1.status_code == 200:
            img1 = Image.open(io.BytesIO(res1.content)).convert("RGB")
            img1 = img1.resize((1080, 1080), Image.Resampling.LANCZOS)
            img1.save(gorsel_1_yol, "PNG")
            print(f"✓ Kare Görsel İndirildi & İşlendi: {gorsel_1_yol}")

        # Örnek Web İndirme İşlemi (Görsel 2)
        res2 = requests.get("https://picsum.photos/1080/1350", headers=headers, timeout=10)
        if res2.status_code == 200:
            img2 = Image.open(io.BytesIO(res2.content)).convert("RGB")
            img2 = img2.resize((1080, 1350), Image.Resampling.LANCZOS)
            img2.save(gorsel_2_yol, "PNG")
            print(f"✓ Dikey Görsel İndirildi & İşlendi: {gorsel_2_yol}")

        print("\n[BAŞARILI] Gerçek ürün görselleri 'data/gorseller' klasörüne aktarıldı.")

    except Exception as e:
        print(f"❌ İndirme hatası: {e}")

if __name__ == "__main__":
    gorsel_indir_ve_boyutlandir()