# BioAura Rezonans Sistemi

Organ rezonans takibi ve sinyal işleme için biyorezonans izleme ve analiz sistemi.

## Genel Bakış

BioAura Rezonans, organ rezonans kalıplarını izlemek, analiz etmek ve görselleştirmek için tasarlanmış kapsamlı bir sistemdir. Gerçek zamanlı sinyal işleme, rezonans matrisi hesaplamaları ve sistem kontrolü için interaktif bir kontrol paneli sunar.

## Özellikler

- **Organ Master Matrix**: Yapılandırılabilir frekanslar, genlikler ve harmoniklerle çoklu organlar için rezonans verilerini yönetir
- **Sinyal İşleme**: FFT, filtreleme, tepe tespiti ve harmonik analiz dahil gelişmiş sinyal analizi
- **İnteraktif Kontrol Paneli**: Görselleştirme ve kontrol için gerçek zamanlı Streamlit tabanlı panel
- **Rezonans Analizi**: Matris işlemlerini kullanarak organlar arası rezonans etkileşimlerini hesaplar
- **Patojen Veritabanı**: 50+ hastalık/patojen frekansı ile kapsamlı Rife/Bioresonans veritabanı (JSON tabanlı)
- **Hızlı Arama Motoru**: Binlerce kayıt arasında milisaniyeler içinde arama (kelime bazlı indeksleme)
- **Gelişmiş Filtreleme**: Kategori, frekans aralığı ve anahtar kelime ile çoklu filtreleme
- **Oto-Tarama Laboratuvarı**: Patojen nötrleme ve vücut taraması için özel sekme
- **ESP32 Entegrasyonu**: Donanım haberleşmesi için seri port desteği (pyserial)
- **Hassas Frekans Protokolü**: `FREQ:[hz];PHASE:[oran];ACTION:START` komut yapısı
- **Seans Zamanlayıcı**: Ayarlanabilir seans süresi (1-30 dakika) ve otomatik sonlandırma
- **Gerçek Zamanlı Osilogram**: 3-panel animasyonlu faz inversiyonu grafiği
- **Seans Loglama**: Tüm nötrleme işlemlerinin zaman damgalı kaydı ve rapor indirme
- **Alternatif Frekanslar**: Her patojen için birden fazla frekans seçeneği

## Kurulum

1. Sanal ortam oluşturun (önerilir):
```bash
python -m venv venv
source venv/bin/activate  # Windows'ta: venv\Scripts\activate
```

2. Bağımlılıkları yükleyin:
```bash
pip install -r requirements.txt
```

### HTML Paneli (Tek Başına Kullanım)

BioAura ayrıca tek başına çalışan bir HTML paneli olarak da kullanılabilir:

1. `Bio Rezonans Frekans Düzenleyici Cihaz Paneli.html` dosyasını tarayıcınızda açın (çift tıklayın veya sürükleyip bırakın)
   > Not: Panel butonlarinin calismasi icin backend sunucu gerekir: `python bilgehan_agent.py` (http://localhost:8000) veya `Cihazi_Baslat.bat`. Backend yoksa panel "YEREL YEDEK MOD" ile calisir.
2. Patojen veritabanı (50 kayıt) panelin içine gömülüdür; harici dosya gerekmez
3. Backend olmadan da panel açılır ve tüm görsel simülasyonlar çalışır (YEREL YEDEK MOD)

**HTML Paneli Özellikleri:**
- ✅ 50 patojenlik dahili veritabanı ve detay görünümleri
- ✅ 49 organ matrisi görselleştirmesi ve osiloskoplar
- ✅ Frekans osilatörü, geniş osilatör (0-10 MHz) ve seans süreleri
- ✅ AI Araştırmacı / AI Sağlık Konseyi / Hasta Geçmişi sekmeleri (backend ile)
- ✅ Donanım telemetri ve devre kesici (kill switch) göstergeleri
- ✅ Acil durdurma, rapor indirme ve arşiv listeleme (backend ile)
- ✅ Responsive tasarım (mobil uyumlu)

**Not:** HTML paneli görsel simülasyon için tasarlanmıştır. ESP32 donanım entegrasyonu ve seans zamanlayıcısı için Python/Streamlit panelini (`agent_dashboard.py`) kullanın.

## Kullanım

### Modülleri Ayrı Ayrı Çalıştırma

**Organ Master Matrix:**
```bash
python organ_master_matrix.py
```

**Sinyal İşleyici:**
```bash
python signal_processor.py
```

### Kontrol Panelini Başlatma

İnteraktif kontrol panelini başlatmak için:
```bash
streamlit run agent_dashboard.py
```

Kontrol paneli varsayılan web tarayıcınızda `http://localhost:8501` adresinde açılacaktır

## Modül Açıklamaları

### organ_master_matrix.py

Organ rezonans matrisini yönetir ve şu yeteneklere sahiptir:
- Varsayılan organ rezonans değerlerini başlatır
- Organlar arası rezonans etkileşimlerini hesaplar
- Organ frekanslarını gerçek zamanlı ayarlar
- Rezonans matrisi görselleştirmeleri oluşturur

Ana sınıflar:
- `OrganResonance`: Organ rezonans parametreleri için veri sınıfı
- `OrganMasterMatrix`: Ana matris yönetim sınıfı

### signal_processor.py

Sinyal işleme ve analiz araçları sağlar:
- Sinüs dalgası üretimi
- FFT analizi
- Bant geçiş filtreleme
- Tepe tespiti
- Faz senkronizasyonu hesaplaması
- Harmonik analiz
- Zarf tespiti

Ana sınıflar:
- `SignalProcessor`: Ana sinyal işleme sınıfı

### agent_dashboard.py

İnteraktif Streamlit kontrol paneli şunları içerir:
- Gerçek zamanlı rezonans matrisi ısı haritası
- Bireysel organ durumu görüntüleme
- Sinyal analiz grafikleri (zaman alanı, frekans alanı, zarf, faz)
- Sistem metrikleri genel bakışı
- Parametre ayarlama için interaktif kontroller
- **Oto-Tarama ve Patojen Nötrleme Laboratuvarı** sekmesi
- ESP32 donanım entegrasyonu ve seri port haberleşmesi
- Seans geçmişi ve rapor indirme

Ana sınıflar:
- `AgentDashboard`: Ana kontrol paneli denetleyicisi

### hastalik_frekanslari.py

Patojen ve hastalık frekansları veritabanı modülü:
- 50+ önceden tanımlı patojen (bakteri, virüs, mantar, toksik yükler, metabolik, nörolojik vb.)
- JSON tabanlı toplu veri yapısı (binlerce kayıt destekler)
- Kelime bazlı hızlı arama motoru (indeksleme ile milisaniyelik performans)
- Kategori bazlı filtreleme
- Frekans aralığı araması
- Alternatif frekanslar ve belirtiler desteği
- Seans geçmişi ve loglama
- Metin raporu oluşturma ve indirme
- JSON dışa aktarma ve içe aktarma desteği
- Kullanıcı tanımlı yeni patojen ekleme şablonu

Ana sınıflar:
- `PatojenBilgisi`: Gelişmiş patojen veri sınıfı
- `HastalikFrekanslariVeritabani`: Veritabanı yöneticisi

### patogen_database.json

Kapsamlı patojen frekans arşivi:
- 50+ önceden tanımlı patojen
- 15 farklı kategori
- Her kayıt için detaylı bilgiler:
  - Ad ve kategori
  - Ana frekans ve alternatif frekanslar
  - Zarar açıklaması ve belirtiler
  - Faz inversiyon oranı
  - Rife kodu ve etkinlik derecesi
- Kolay genişletilebilir JSON yapısı
- Meta bilgiler (versiyon, tarih, kayıt sayısı)

### esp32_firmware.ino

ESP32 ve AD9833 DDS modülü için Arduino firmware:
- AD9833 frekans jeneratörü kontrolü
- Seri port komut protokolü (`FREQ:[hz];PHASE:[oran];ACTION:START`)
- Hassas frekans ayarı (6 ondalık hassasiyet)
- Faz inversiyonu kontrolü (0-360°)
- Otomatik başlatma/durdurma
- Gerçek zamanlı durum raporlama

**Komut Protokolü:**
```
FREQ:[frekans_hz];PHASE:[faz_orani];ACTION:[START/STOP]
```

**Örnek Komutlar:**
```
FREQ:7.830000;PHASE:0.950000;ACTION:START
FREQ:15.500000;PHASE:0.970000;ACTION:START
ACTION:STOP
```

**Bağlantılar:**
- ESP32 GPIO25 → AD9833 FSYNC
- ESP32 GPIO26 → AD9833 SDATA (MOSI)
- ESP32 GPIO27 → AD9833 SCLK (SCK)
- ESP32 3.3V → AD9833 VCC
- ESP32 GND → AD9833 GND

**Kurulum:**
1. Arduino IDE'yi açın
2. Library Manager'dan "AD9833" kütüphanesini yükleyin
3. `esp32_firmware.ino` dosyasını açın
4. ESP32 board'ı seçin (Tools → Board → ESP32 Dev Module)
5. Port'u seçin ve yükleyin

## Oto-Tarama Laboratuvarı Kullanımı

### Patojen Nötrleme

1. Kontrol panelinde "🔬 Oto-Tarama Laboratuvarı" sekmesine tıklayın
2. Arama çubuğuna kelime girin veya kategori/frekans filtresi kullanın
3. Listeden nötrlemek istediğiniz patojeni seçin
4. Kullanılacak frekansı seçin (alternatifler varsa)
5. Seans süresini belirleyin (1-30 dakika)
6. "⏱️ Seansı Başlat" veya "🎯 Hızlı Nötrle" butonuna tıklayın
7. İşlem ilerlemesini izleyin ve sonuçları kontrol edin

### Tüm Vücut Oto-Taraması

1. "🔄 Tüm Vücut Oto-Taraması" butonuna tıklayın
2. Sistem tüm patojenleri sırayla tarar
3. Her patojen için ESP32'ye komut gönderilir (bağlıysa)
4. Tarama tamamlandığında özet gösterilir

### ESP32 Entegrasyonu

Donanım ile entegrasyon için:
1. "ESP32 Bağlı" kutusunu işaretleyin
2. Mevcut portlardan seçin veya manuel port adı girin (örn: COM3, /dev/ttyUSB0)
3. Baud rate seçin (9600 veya 115200)
4. "🔌 Bağlan" butonuna tıklayın
5. Bağlantı başarılı olduğunda "🟢 Bağlı" mesajı görünecektir
6. Patojen nötrleme başladığında otomatik komut gönderilir

**Komut Protokolü (seri port):**
```
FREQ:[frekans_hz];PHASE:[faz_orani];ACTION:START
```

**Örnek Komutlar:**
```
FREQ:7.830000;PHASE:0.950000;ACTION:START
FREQ:15.500000;PHASE:0.970000;ACTION:START
ACTION:STOP
```

**ESP32 Firmware Kurulumu:**
1. Arduino IDE'yi açın
2. Library Manager'dan "AD9833" kütüphanesini yükleyin
3. `esp32_firmware.ino` dosyasını açın
4. ESP32 board'ı seçin (Tools → Board → ESP32 Dev Module)
5. Port'u seçin ve yükleyin
6. Bağlantılar:
   - ESP32 GPIO25 → AD9833 FSYNC
   - ESP32 GPIO26 → AD9833 SDATA (MOSI)
   - ESP32 GPIO27 → AD9833 SCLK (SCK)
   - ESP32 3.3V → AD9833 VCC
   - ESP32 GND → AD9833 GND

### Seans Raporu İndirme

1. Seans geçmişi panelinde "📥 Raporu İndir" butonuna tıklayın
2. Rapor otomatik olarak `.txt` formatında indirilir
3. Rapor şunları içerir:
   - Tarih ve zaman damgası
   - Patojen adı ve kategorisi
   - Uygulanan frekans
   - Faz inversiyon oranı
   - Başarı durumu
   - Notlar

### Seans Zamanlayıcı

Otomatik seans yönetimi için:
1. "Seans Süresi (Dakika)" slider'ından süreyi seçin (1-30 dakika)
2. "⏱️ Seansı Başlat" butonuna tıklayın
3. Geri sayım sayacı başlar ve seans aktif olur
4. Süre dolduğunda otomatik olarak:
   - ESP32'ye durdurma komutu gönderilir
   - Seans loglanır
   - Rapor kaydedilir
5. "⏹️ Seansı Durdur" butonu ile manuel durdurma

**Seans Durumu:**
- Aktif seans: ⏱️ Geri sayım göstergesi ve ilerleme çubuğu
- Pasif: ⏸️ Seans aktif değil mesajı
- Butonlar: Seans aktifken devre dışı

### Canlı Osilogram

Faz inversiyonu sinyal simülasyonu:
- **Panel 1**: Orijinal patojen sinyali (kırmızı)
- **Panel 2**: 180° ters faz nötrleme sinyali (yeşil, kesikli)
- **Panel 3**: Harmanlanmış nötrlenmiş sinyal (mavi)

**Özellikler:**
- 3-panel animasyonlu grafik
- Plotly dark tema
- Gerçek zamanlı faz kayması gösterimi
- Genlik ve RMS değerleri
- 200ms zaman penceresi
- Hassas frekans değeri (6 ondalık)

**Metrikler:**
- Maksimum Genlik
- RMS Değeri
- Faz Kayması (derece)

### Yeni Patojen Ekleme

Kendi patojen frekanslarınızı eklemek için `hastalik_frekanslari.py` dosyasının sonundaki şablonu kullanın:

```python
veritabani.patojen_ekle(
    kod="yeni_kod",
    patojen=PatojenBilgisi(
        ad="Patojen Adı",
        kategori="Kategori",
        frekans_hz=12.5,
        zarar_aciklamasi="Açıklama",
        faz_inversiyon_orani=0.95,
        alternatif_frekanslar=[12.0, 13.0],
        belirtiler=["Belirti1", "Belirti2"],
        rife_kodu="R-KOD-001",
        etkinlik_derecesi="Yüksek"
    )
)
```

## Hızlı Arama ve Filtreleme

### Arama Motoru

Sistem kelime bazlı indeksleme kullanarak binlerce kayıt arasında milisaniyeler içinde arama yapabilir:

**Örnek Aramalar:**
- `candida` → Candida ile ilgili tüm patojenler
- `mide ağrısı` → Mide ağrısı belirtisi olan patojenler
- `bakteri` → Tüm bakteri kategorisi
- `fever` → İngilizce kelime de desteklenir

**Arama Kapsamı:**
- Patojen adı
- Zarar açıklaması
- Belirtiler
- Kategori

### Gelişmiş Filtreleme

**Kategori Filtresi:**
- 15 farklı kategori arasından seçim
- Kategori bazlı hızlı filtreleme

**Frekans Aralığı:**
- Min/Max frekans değerleri girerek filtreleme
- Örn: 5.0-10.0 Hz arasındaki patojenler

**Kombine Filtreleme:**
- Kategori + Frekans aralığı + Anahtar kelime birlikte kullanılabilir
- Örn: Kategori=Bakteri, Frekans=8-12 Hz, Kelime="ağız"

### Performans

- **10 kayıt:** < 1ms
- **100 kayıt:** < 5ms
- **1000 kayıt:** < 50ms
- **10000 kayıt:** < 500ms

İndeksleme sistemi sayesinde büyük veritabanlarında bile yüksek performans.

## JSON Veritabanı Genişletme

### Mevcut Veritabanını Düzenleme

`patogen_database.json` dosyasını doğrudan düzenleyerek yeni patojenler ekleyebilirsiniz:

```json
{
  "yeni_patojen_kodu": {
    "ad": "Yeni Patojen Adı",
    "kategori": "Kategori",
    "frekans_hz": 12.5,
    "alternatif_frekanslar": [12.0, 13.0, 13.5],
    "zarar_aciklamasi": "Kısa açıklama",
    "belirtiler": ["Belirti1", "Belirti2", "Belirti3"],
    "faz_inversiyon_orani": 0.95,
    "rife_kodu": "R-KOD-001",
    "etkinlik_derecesi": "Yüksek"
  }
}
```

### Toplu Veri İçe Aktarma

Dış kaynaklardan (Rive veritabanları, biyorezonans arşivleri vb.) büyük JSON dosyalarını içe aktarabilirsiniz:

1. Verilerinizi yukarıdaki formata uygun hale getirin
2. `patogen_database.json` dosyasına ekleyin
3. `meta.toplam_kayit` değerini güncelleyin
4. Uygulamayı yeniden başlatın

Sistem otomatik olarak yeni verileri yükleyecek ve indeksleri güncelleyecektir.

### Veritabanı Yapısı

**meta:** Veritabanı meta bilgileri
- versiyon: Veritabanı versiyonu
- olusturma_tarihi: Oluşturma tarihi
- toplam_kayit: Toplam kayıt sayısı
- kaynak: Veri kaynağı

**kategoriler:** Kategori tanımları
- Her kategori için kısa açıklama

**patogenler:** Patojen verileri
- Her patojen için benzersiz bir kod (anahtar)
- Detaylı frekans ve bilgi verileri

### Kategoriler

Mevcut kategoriler:
- Bakteri
- Virüs
- Mantar
- Parazit
- Gastrointestinal
- Toksik
- Metabolik
- Nörolojik
- Solunum
- Üriner
- Cilt
- Kemik-Eklem
- Hormonal
- Psikolojik
- Diğer

Yeni kategori eklemek için:
1. `kategoriler` bölümüne yeni kategori ekleyin
2. Patojen kaydında `kategori` alanını kullanın

## Varsayılan Organlar

Sistem önceden yapılandırılmış rezonans parametreleri ile 12 varsayılan organ içerir:
- Kalp (7.83 Hz)
- Beyin (10.5 Hz)
- Akciğerler (6.0 Hz)
- Karaciğer (5.5 Hz)
- Böbrekler (4.5 Hz)
- Mide (5.0 Hz)
- Bağırsaklar (4.0 Hz)
- Pankreas (8.0 Hz)
- Dalak (3.5 Hz)
- Tiroid (9.0 Hz)
- Böbrek üstü bezleri (7.0 Hz)
- Hipofiz (11.0 Hz)

## Yapılandırma

Sistem şu yollarla yapılandırılabilir:
- Kontrol paneli yan çubuğu kontrolleri (kontrol paneli çalışırken)
- Doğrudan kod içinde parametre değişikliği
- Yapılandırma dosyaları (gelecek özellik)

## Teknik Detaylar

- **Örnekleme Hızı**: Yapılandırılabilir (varsayılan: 1000 Hz)
- **Matris Boyutu**: Ayarlanabilir (varsayılan: 12x12)
- **Pencere Fonksiyonları**: Hann, Hamming, Blackman
- **Bağımlılıklar**: NumPy, SciPy, Streamlit, Plotly

## Lisans

Bu proje eğitim ve araştırma amaçlı olduğu gibi sunulmaktadır.

## Katkıda Bulunma

Katkılarınız memnuniyetle karşılanır. Lütfen tüm değişikliklerin mevcut modül yapısıyla uyumluluğunu sağlayın.
