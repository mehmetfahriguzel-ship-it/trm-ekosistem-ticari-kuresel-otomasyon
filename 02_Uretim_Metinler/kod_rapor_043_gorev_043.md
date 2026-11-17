# Görev #043

**Tarih:** 07.11.2026 16:22:19
**Kullanılan Model:** DeepSeek V3 (deepseek/deepseek-chat)
**REA Pipeline Durumu:** ⚡ REA ÇİFT AŞAMA (iyileştirildi) — silent_rea_2_arama
**Token:** 5207
**Etiketler:** -

---

**trm-ekosistem-ticari-kuresel-otomasyon Projesi: Metricool Entegrasyonu ve Hesap Kontrolü**

### Giriş
Bu proje kapsamında, **trm-ekosistem-ticari-kuresel-otomasyon** projesi için Metricool API'si kullanılarak 6 sosyal medya hesabının bağlantı durumlarını kontrol eden ve gerektiğinde yeniden yetkilendirme işlemlerini otomatize eden bir sistem geliştirilecektir. İşlem adımlarını ve gereksinimleri detaylı bir şekilde açıklayalım:

### 1. Metricool API Anahtarları ve Kimlik Bilgilerinin Tanıtılması
Metricool API'sine erişim için gereken `API_KEY` ve kullanıcı kimlik bilgileri, güvenli bir şekilde sisteme tanıtılmalıdır. Bu bilgiler çevre değişkenleri (environment variables) veya yapılandırma dosyaları üzerinden sağlanabilir.

- **Çevre Değişkenleri Kullanımı**:
  - `.env` dosyası oluşturulur ve içine aşağıdaki bilgiler eklenir:
    ```bash
    METRICOOL_API_KEY=your_api_key_here
    ```
  - Python'da `os` modülü ile bu bilgiler okunur:
    ```python
    import os
    API_KEY = os.getenv('METRICOOL_API_KEY')
    ```

- **Yapılandırma Dosyası Kullanımı**:
  - `config.json` dosyası oluşturulur:
    ```json
    {
      "metricool_api_key": "your_api_key_here"
    }
    ```
  - Python'da bu dosya okunur:
    ```python
    import json
    with open('config.json', 'r') as f:
        config = json.load(f)
    API_KEY = config['metricool_api_key']
    ```

### 2. Metricool Hesap Kontrol Betiği (`metricool_hesap_kontrol.py`)
Metricool API'si kullanılarak, kullanıcının 6 sosyal medya hesabının bağlantı ID'leri (connection IDs) ve yetkilendirme durumları sorgulanır. Bu bilgiler konsola raporlanır.

**Örnek Kod:**
```python
import requests
import json
import os

# Metricool API endpoint'i
METRICOOL_API_URL = "https://api.metricool.com/v1/connections"

# API anahtarı
API_KEY = os.getenv('METRICOOL_API_KEY')

# Hesap durumlarını sorgulama fonksiyonu
def check_account_statuses():
    headers = {
        "Authorization": f"Bearer {API_KEY}"
    }
    response = requests.get(METRICOOL_API_URL, headers=headers)
    
    if response.status_code == 200:
        connections = response.json()
        for connection in connections:
            print(f"ID: {connection['id']}, Durum: {connection['status']}")
        return connections
    else:
        print(f"Hata: {response.status_code} - {response.text}")
        return None

# Main fonksiyonu
if __name__ == "__main__":
    account_statuses = check_account_statuses()
```

### 3. Bağlantı Kopmuş veya Yetkisi Düşmüş Hesaplar için Yeniden Yetkilendirme
Bağlantısı kopmuş veya yetkisi düşmüş hesaplar için otomatik yeniden yetkilendirme (re-auth) tetikleyicisi veya yönlendirme protokolü hazırlanır.

**Örnek Kod:**
```python
def reauthorize_account(account_id):
    reauth_url = f"{METRICOOL_API_URL}/{account_id}/reauthorize"
    headers = {
        "Authorization": f"Bearer {API_KEY}"
    }
    response = requests.post(reauth_url, headers=headers)
    
    if response.status_code == 200:
        print(f"Hesap {account_id} için yeniden yetkilendirme başlatıldı.")
    else:
        print(f"Hata: {response.status_code} - {response.text}")

# Bağlantı durumlarını kontrol eden ve gerekirse yeniden yetkilendiren fonksiyon
def manage_accounts():
    connections = check_account_statuses()
    if connections:
        for connection in connections:
            if connection['status'] != 'connected':
                reauthorize_account(connection['id'])

# Main fonksiyonu
if __name__ == "__main__":
    manage_accounts()
```

### 4. Anlık Durumların JSON Dosyasına Kaydedilmesi
İşlem sonunda, 6 hesabın anlık senkronizasyon ve "connected" durumu `data/metricool_hesap_durumlari.json` dosyasına kaydedilir.

**Örnek Kod:**
```python
def save_status_to_json(connections):
    data = {"hesaplar": []}
    for connection in connections:
        data["hesaplar"].append({
            "id": connection['id'],
            "status": connection['status']
        })
    
    with open('data/metricool_hesap_durumlari.json', 'w') as f:
        json.dump(data, f, indent=4)

# Main fonksiyonu
if __name__ == "__main__":
    connections = check_account_statuses()
    if connections:
        save_status_to_json(connections)
```

### 5. Sistemin Tamamlanmış Hali
Tüm bu adımlar birleştirildiğinde, proje aşağıdaki gibi çalışacaktır:

1. Metricool API anahtarı ve kimlik bilgileri `.env` veya `config.json` dosyasından alınır.
2. `metricool_hesap_kontrol.py` betiği çalıştırılır ve hesap durumları sorgulanır.
3. Bağlantısı kopmuş veya yetkisi düşmüş hesaplar için yeniden yetkilendirme tetiklenir.
4. Tüm hesap durumları `data/metricool_hesap_durumlari.json` dosyasına kaydedilir.

### 6. Örnek Çıktılar
- Konsol Çıktısı:
  ```
  ID: 12345, Durum: connected
  ID: 67890, Durum: disconnected
  Hesap 67890 için yeniden yetkilendirme başlatıldı.
  ```

- `metricool_hesap_durumlari.json` Dosyası:
  ```json
  {
      "hesaplar": [
          {
              "id": "12345",
              "status": "connected"
          },
          {
              "id": "67890",
              "status": "disconnected"
          }
      ]
  }
  ```

Bu yapı, kullanıcının sosyal medya hesaplarının Metricool ile entegrasyonunu kolayca yönetmesini sağlar.

---

## 🔗 Bulunan Linkler
- https://api.metricool.com/v1/connections