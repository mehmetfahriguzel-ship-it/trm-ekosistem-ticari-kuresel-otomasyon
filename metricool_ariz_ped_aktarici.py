import os
import csv
from datetime import datetime, timedelta

# Dizinler ve Çıktı Dosyası
OUTPUT_CSV = os.path.join("data", "metricool_ariz_ped_takvim.csv")
os.makedirs("data", exist_ok=True)

# Metricool İçerik Taslağı (Tarih, Metin, Medya Bağlantısı/Dosyası)
# Metricool CSV Formatı: Text, Date (YYYY-MM-DD HH:MM), Image/Video URL or File Name
kampanya_icerikleri = [
    {
        "metin": "Ariz Ped ile gün boyu kesintisiz konfor ve doğal koruma! 🌿✨ Detaylı bilgi ve sipariş için profilimizdeki bağlantıyı ziyaret edin. #ArizPed #Tiens #KadınSağlığı #DoğalKoruma",
        "tarih_ofset_saat": 2,  # 2 saat sonra
        "gorsel": "data/gorseller/ariz_ped_gorsel_01_kare_1080x1080.png"
    },
    {
        "metin": "Yenilikçi negatif iyon teknolojisiyle tanıştınız mı? Ariz Ped sağlığınızı ve rahatlığınızı ön planda tutar. 💫 #ArizPed #HijyenikPed #SağlıklıYaşam",
        "tarih_ofset_saat": 24, # 1 gün sonra
        "gorsel": "data/videolar/ariz_ped_tanitim_9x16.gif"
    }
]

def metricool_csv_olustur():
    simdi = datetime.now()
    
    with open(OUTPUT_CSV, mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        # Metricool başlık satırı
        writer.writerow(["Text", "Date", "Media"])
        
        for item in kampanya_icerikleri:
            paylasim_tarihi = simdi + timedelta(hours=item["tarih_ofset_saat"])
            tarih_str = paylasim_tarihi.strftime("%Y-%m-%d %H:%M")
            writer.writerow([item["metin"], tarih_str, item["gorsel"]])
            
    print(f"✓ Metricool toplu yükleme dosyası oluşturuldu: {OUTPUT_CSV}")
    print("📌 Bu CSV dosyasını Metricool paneline giderek 'Planning -> Autolists' veya 'Bulk Upload' kısmından direkt yükleyebilirsiniz.")

if __name__ == "__main__":
    metricool_csv_olustur()