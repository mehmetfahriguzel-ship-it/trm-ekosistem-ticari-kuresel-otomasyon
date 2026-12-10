# BioAura Rezonans - Tam Otonom Nokta Atışı Patojen Tespiti ve Faz İnversiyonu Sistemi

## 📋 Sistem Özeti

BioAura Rezonans, tam otonom bir patojen tespiti ve 180° faz inversiyonu frekans düzenleyicisidir. Python tabanlı Streamlit arayüzü, ESP32 mikrodenetleyici ve AD9833 DDS frekans jeneratörü ile çalışır.

## 🎯 Temel Özellikler

1. **Hassas Frekans ve Faz Komut Protokolü**
   - `FREQ:[hz];PHASE:[oran];ACTION:START` formatı
   - 6 ondalık hassasiyetli frekans ayarı
   - 0-360° faz kontrolü
   - Gerçek zamanlı seri port haberleşmesi

2. **Seans Zamanlayıcı ve Otomatik Sonlandırma**
   - 1-30 dakika ayarlanabilir seans süresi
   - Geri sayım sayacı ve ilerleme çubuğu
   - Otomatik durdurma ve loglama
   - Manuel durdurma butonu

3. **Görsel Osilogram ve Canlı Sinyal Harmanlama**
   - 3-panel animasyonlu grafik
   - Orijinal sinyal (kırmızı)
   - 180° ters faz sinyal (yeşil)
   - Harmanlanmış nötrlenmiş sinyal (mavi)
   - Plotly dark tema

## 📦 Dosya Yapısı

```
BioAura_Resonance_Klasörü/
├── agent_dashboard.py          # Ana Streamlit arayüzü
├── hastalik_frekanslari.py      # Patojen veritabanı modülü
├── organ_master_matrix.py       # Organ rezonans matrisi
├── signal_processor.py          # Sinyal işleme modülü
├── patogen_database.json        # 50+ patojen frekans arşivi
├── esp32_firmware.ino           # ESP32 Arduino firmware
├── requirements.txt             # Python bağımlılıkları
├── README.md                    # Ana dokümantasyon
└── KURULUM_VE_KULLANIM.md       # Bu dosya
```

## 🚀 Kurulum

### 1. Python Ortamı

```bash
# Sanal ortam oluşturun (önerilir)
python -m venv venv

# Windows'ta aktivasyon
venv\Scripts\activate

# Linux/Mac'te aktivasyon
source venv/bin/activate

# Bağımlılıkları yükleyin
pip install -r requirements.txt
```

### 2. ESP32 Donanım Kurulumu

**Gerekli Bileşenler:**
- ESP32 Dev Module
- AD9833 DDS Frekans Jeneratör Modülü
- Jumper kablolar

**Bağlantılar:**
```
ESP32 GPIO25 → AD9833 FSYNC
ESP32 GPIO26 → AD9833 SDATA (MOSI)
ESP32 GPIO27 → AD9833 SCLK (SCK)
ESP32 3.3V   → AD9833 VCC
ESP32 GND    → AD9833 GND
```

**Arduino IDE Kurulumu:**
1. Arduino IDE'yi indirin ve kurun
2. File → Preferences → Additional Boards Manager URLs
3. ESP32 board URL'sini ekleyin:
   ```
   https://dl.espressif.com/dl/package_esp32_index.json
   ```
4. Tools → Board → Boards Manager → "ESP32" aratın ve yükleyin
5. Library Manager'dan "AD9833" kütüphanesini yükleyin
6. `esp32_firmware.ino` dosyasını açın
7. Tools → Board → ESP32 Dev Module seçin
8. Port'u seçin
9. Upload butonuna tıklayın

### 3. Seri Port Testi

ESP32'niz USB ile bilgisayara bağlıyken:

**Windows:**
```bash
# Mevcut portları listele
mode
# veya Device Manager'dan kontrol edin
```

**Linux/Mac:**
```bash
ls /dev/ttyUSB*
# veya
ls /dev/ttyACM*
```

## 💻 Kullanım

### 1. Python/Streamlit Arayüzü (Tam Özellikli)

ESP32 donanım entegrasyonu ve seans zamanlayıcısı için kullanın:

```bash
streamlit run agent_dashboard.py
```

Tarayıcı otomatik olarak `http://localhost:8501` adresini açacaktır.

**Özellikler:**
- ✅ ESP32 seri port haberleşmesi
- ✅ Hassas frekans komut protokolü
- ✅ Seans zamanlayıcı (1-30 dakika)
- ✅ Otomatik sonlandırma
- ✅ 3-panel osilogram
- ✅ 50+ patojen veritabanı
- ✅ Hızlı arama motoru
- ✅ Seans loglama ve rapor indirme

### 2. HTML Paneli (Tek Başına / Görsel Simülasyon)

Donanım olmadan görsel simülasyon için kullanın:

1. `Bio Rezonans Frekans Düzenleyici Cihaz Paneli.html` dosyasını tarayıcınızda açın:
   > Not: Panel butonlarinin calismasi icin backend sunucu gerekir: `python bilgehan_agent.py` (http://localhost:8000) veya `Cihazi_Baslat.bat`. Backend yoksa panel "YEREL YEDEK MOD" ile calisir.
   - Çift tıklayın
   - veya tarayıcıya sürükleyip bırakın
   - veya dosya yolunu adres çubuğuna yapıştırın

2. Harici veri dosyası gerekmez; 50 patojenlik veritabanı panelin içindedir

**HTML Paneli Özellikleri:**
- ✅ 50 patojenlik dahili veritabanı ve detay görünümleri
- ✅ 49 organ matrisi ve osiloskop görselleştirmeleri
- ✅ Frekans osilatörü, geniş osilatör (0-10 MHz), seans süreleri
- ✅ AI Araştırmacı / AI Sağlık Konseyi / Hasta Geçmişi (backend :8000 ile)
- ✅ Donanım telemetri, kill switch ve acil durdurma (backend ile)
- ✅ Rapor indirme (JSON) ve arşiv listeleme (backend ile)
- ✅ Responsive tasarım (mobil uyumlu)
- ✅ Bilgehan AI asistanı (backend ile sesli/metin yanıt)

**Sınırlamalar:**
- ❌ Gerçek ESP32/seri port donanım kontrolü yok (simülasyon modu var)
- ❌ Backend (`bilgehan_agent.py`, port 8000) kapalıysa API özellikleri "YEREL YEDEK MOD"a düşer

### Python ve HTML Paneli Birlikte Kullanımı

**Önerilen Çalışma Akışı:**

1. **Geliştirme/Simülasyon:** HTML panelini kullanın
   - Hızlı prototipleme
   - Görsel tasarım testi
   - Eğitim ve demo

2. **Üretim/Donanım:** Python/Streamlit panelini kullanın
   - ESP32 donanım kontrolü
   - Gerçek seans yönetimi
   - Otomatik zamanlayıcı
   - Raporlama ve loglama

### 3. ESP32 Bağlantısı (Sadece Python Paneli)

1. "🔬 Oto-Tarama Laboratuvarı" sekmesine gidin
2. "ESP32 Bağlı" kutusunu işaretleyin
3. Mevcut portlardan seçin veya manuel girin (örn: COM3)
4. Baud rate seçin (115200 önerilir)
5. "🔌 Bağlan" butonuna tıklayın
6. "🟢 Bağlı" mesajını görmelisiniz

### 3. Patojen Arama ve Seçim

**Hızlı Arama:**
- Arama çubuğuna kelime girin (örn: "candida", "mide ağrısı")
- "🔎 Ara / Filtrele" butonuna tıklayın
- Sonuçlar tabloda listelenir

**Gelişmiş Filtreleme:**
- "🎛️ Gelişmiş Filtreleme" panelini açın
- Kategori seçin
- Min/Max frekans girin
- "🔎 Ara / Filtrele" butonuna tıklayın

### 4. Seans Başlatma

**Otomatik Seans (Zamanlayıcı):**
1. Patojen seçin
2. Kullanılacak frekansı seçin
3. "Seans Süresi (Dakika)" slider'ından süreyi ayarlayın
4. "⏱️ Seansı Başlat" butonuna tıklayın
5. Geri sayım başlar
6. Süre dolduğunda otomatik durur

**Hızlı Nötrleme (1 Saniye):**
1. Patojen seçin
2. "🎯 Hızlı Nötrle" butonuna tıklayın
3. 1 saniye içinde komut gönderilir ve durdurulur

### 5. Osilogram İzleme

Seans sırasında veya seçim sonrasında:
- 3-panel osilogram grafiği görünür
- Orijinal sinyal (kırmızı)
- Ters faz sinyal (yeşil)
- Harmanlanmış sinyal (mavi)
- Gerçek zamanlı faz kayması gösterimi

### 6. Seans Geçmişi ve Rapor

- Sağ panelde son 5 seans gösterilir
- "📥 Raporu İndir" butonu ile .txt raporu indirin
- "🗑️ Geçmişi Temizle" ile tüm geçmişi silin

## 🔧 Komut Protokolü

### Python → ESP32

**Format:**
```
FREQ:[frekans_hz];PHASE:[faz_orani];ACTION:[START/STOP]
```

**Örnekler:**
```
FREQ:7.830000;PHASE:0.950000;ACTION:START
FREQ:15.500000;PHASE:0.970000;ACTION:START
ACTION:STOP
```

### ESP32 → Python

**Başarı:**
```
OK:FREQ_SET:7.830000
OK:PHASE_SET:0.950000
OK:STARTED
STATUS:RUNNING:7.830000,0.950000
```

**Hata:**
```
ERROR:INVALID_FREQ
ERROR:INVALID_PHASE
ERROR:INVALID_ACTION
```

## 📊 Teknik Detaylar

### Frekans Hassasiyeti
- Hassasiyet: 6 ondalık
- Aralık: 0.1 Hz - 12.5 MHz (AD9833 limiti)
- Örnek: 7.830000 Hz

### Faz Kontrolü
- Aralık: 0° - 360°
- Oran: 0.0 - 1.0 (0.0 = 0°, 1.0 = 360°)
- 180° inversiyon için: 0.5

### Seri Port Ayarları
- Baud Rate: 115200 (önerilen) veya 9600
- Timeout: 1 saniye
- Write Timeout: 1 saniye

### Seans Zamanlayıcı
- Min: 1 dakika
- Max: 30 dakika
- Çözünürlük: 1 saniye
- Otomatik durdurma: Evet

## 🐛 Sorun Giderme

### ESP32 Bağlantı Sorunu

**Sorun:** "Bağlantı başarısız" hatası

**Çözüm:**
1. USB kablosini kontrol edin
2. Port adını doğrulayın (Device Manager)
3. Baud rate'i değiştirin (9600 deneyin)
4. ESP32'yi resetleyin
5. FTDI sürücüsü yükleyin (gerekirse)

### pyserial Hatası

**Sorun:** "pyserial modülü yüklü değil"

**Çözüm:**
```bash
pip install pyserial
```

### AD9833 Çalışmıyor

**Sorun:** Komut gönderiliyor ama sinyal yok

**Çözüm:**
1. Bağlantıları kontrol edin
2. 3.3V voltajını ölçün
3. AD9833 kütüphanesini güncelleyin
4. ESP32 firmware'i yeniden yükleyin

### Seans Durmuyor

**Sorun:** Süre doldu ama seans devam ediyor

**Çözüm:**
1. "⏹️ Seansı Durdur" butonuna tıklayın
2. ESP32'yi manuel resetleyin
3. Seri bağlantıyı kesip tekrar bağlayın

## 🔮 İleri Özellikler

### Toplu Seans
Tüm vücut taraması ile 50+ patojen sırayla taranır.

### Alternatif Frekanslar
Her patojen için 3 alternatif frekans seçeneği.

### JSON Veritabanı Genişletme
`patogen_database.json` dosyasına yeni kayıtlar ekleyin.

### Rife Kodları
Her patojen için benzersiz Rife kodu.

## 📞 Destek

Sorularınız için:
- README.md dosyasını inceleyin
- GitHub issues (projeyi açtıysanız)
- E-posta destek (iletişim bilgisi ekleyin)

## ⚠️ Güvenlik Uyarıları

1. **Tıbbi Cihaz Değildir:** Bu sistem eğitim ve araştırma amaçlıdır. Tıbbi tavsiye yerine geçmez.
2. **Elektrik Güvenliği:** ESP32'yi 3.3V ile besleyin, 5V kullanmayın.
3. **Seri Port:** Bağlantı sırasında USB kablösünü çıkarmayın.
4. **AD9833:** Maksimum frekansı aşmayın (12.5 MHz).

## 📜 Lisans

Bu proje eğitim ve araştırma amaçlıdır. Ticari kullanım için izin alın.

## 🔄 Güncellemeler

**v1.0 (2025)**
- İlk sürüm
- 50+ patojen veritabanı
- ESP32 entegrasyonu
- Seans zamanlayıcı
- 3-panel osilogram
- Hızlı arama motoru
