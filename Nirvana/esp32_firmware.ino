/*
 * BioAura Rezonans - ESP32 Firmware v2.0
 * AD9833 DDS Frekans Jeneratörü Kontrolü
 * Wi-Fi WebSocket Server + Biyo-Geribildirim + Harmonik Katmanlama
 * Komut Protokolü: FREQ:[hz];PHASE:[oran];ACTION:[START/STOP]
 */

#include <Wire.h>
#include <Adafruit_AD9833.h>
#include <WiFi.h>
#include <WebSocketsServer.h>

// AD9833 Pin Tanımları
#define FSYNC_PIN  25  // ESP32 GPIO25
#define SDATA_PIN  26  // ESP32 GPIO26 (MOSI)
#define SCLK_PIN   27  // ESP32 GPIO27 (SCK)

// ADS1115 16-bit ADC (I2C) - GSR/biyo-empedans olcumu
#define ADS_SDA_PIN   21  // ESP32 GPIO21 (SDA)
#define ADS_SCL_PIN   22  // ESP32 GPIO22 (SCL)
#define ADS1115_ADDR  0x48
#define ADS1115_CONF  0xC263  // tek atim, A0-GND, +/-6.144V, 128 SPS
bool ads1115Ready = false;

// Seri Port Ayarları
#define BAUD_RATE  115200

// Wi-Fi Ayarları
const char* ssid = "BioAura_Network";
const char* password = "bioaura2025";
const int wifiPort = 81;

// Biyo-Geribildirim Simülasyonu
#define GSR_PIN 34  // GSR sensörü için (simülasyon)
#define PULSE_PIN 35  // Nabız sensörü için (simülasyon)
bool biofeedbackEnabled = false;
float gsrValue = 0.0;
float pulseValue = 0.0;
float stressLevel = 0.0;

// Harmonik Katmanlama
bool harmonicEnabled = false;
float harmonicFreq1 = 0.0;
float harmonicFreq2 = 0.0;

// Seri Port Buffer
#define BUFFER_SIZE 128
char inputBuffer[BUFFER_SIZE];
int bufferIndex = 0;

// WebSocket Server
WebSocketsServer webSocket = WebSocketsServer(wifiPort);

// Değişkenler
Adafruit_AD9833 *ad9833 = nullptr;
float currentFreq = 0.0;
float currentPhase = 0.0;
bool running = false;
bool wifiConnected = false;

// Biyo-Geribildirim Oto-Ayar Döngüsü
unsigned long lastBioCheck = 0;
const unsigned long bioCheckInterval = 1000; // 1 saniye

void setup() {
  Serial.begin(BAUD_RATE);
  
  // Seri port tamponu temizle
  while (Serial.available()) {
    Serial.read();
  }
  
  // Wi-Fi başlat
  Serial.println("Wi-Fi başlatılıyor...");
  WiFi.begin(ssid, password);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    wifiConnected = true;
    Serial.print("OK:WIFI_CONNECTED:");
    Serial.println(WiFi.localIP());
    
    // WebSocket sunucu başlat
    webSocket.begin();
    webSocket.onEvent(webSocketEvent);
    Serial.println("OK:WEBSOCKET_STARTED");
  } else {
    Serial.println("ERROR:WIFI_FAILED");
  }
  
  // Biyo-Geribildirim pinleri
  pinMode(GSR_PIN, INPUT);
  pinMode(PULSE_PIN, INPUT);

  // ADS1115 I2C baslat ve varligini yokla
  Wire.begin(ADS_SDA_PIN, ADS_SCL_PIN);
  Wire.beginTransmission(ADS1115_ADDR);
  ads1115Ready = (Wire.endTransmission() == 0);
  if (ads1115Ready) {
    Serial.println("OK:ADS1115_DETECTED");
  } else {
    Serial.println("WARN:ADS1115_NOT_FOUND");
  }
  
  // AD9833 başlat
  ad9833 = new Adafruit_AD9833(FSYNC_PIN, SDATA_PIN, SCLK_PIN);
  
  if (ad9833) {
    ad9833->begin();
    ad9833->reset();
    delay(100);
    
    // Varsayılan ayarlar
    ad9833->setFrequency(0, 1000.0);  // 1 kHz
    ad9833->setPhase(0, 0.0);         // 0 faz
    ad9833->enableOutput(true);
    
    Serial.println("OK:AD9833_INITIALIZED");
  } else {
    Serial.println("ERROR:AD9833_INIT_FAILED");
  }
  
  Serial.println("READY:BioAura_Firmware_v2.0");
}

void loop() {
  // WebSocket loop
  webSocket.loop();
  
  // Seri porttan veri oku
  if (Serial.available() > 0) {
    char c = Serial.read();
    
    // Satır sonu veya tampon doluysa işle
    if (c == '\n' || c == '\r' || bufferIndex >= BUFFER_SIZE - 1) {
      inputBuffer[bufferIndex] = '\0';
      processCommand(inputBuffer);
      bufferIndex = 0;
    } else {
      inputBuffer[bufferIndex++] = c;
    }
  }
  
  // Biyo-Geribildirim Oto-Ayar Döngüsü
  if (running && biofeedbackEnabled && millis() - lastBioCheck >= bioCheckInterval) {
    lastBioCheck = millis();
    biofeedbackLoop();
  }
  
  // Aktif seans durum kontrolü
  if (running && ad9833) {
    // WebSocket'e durum gönder
    if (wifiConnected) {
      sendBiofeedbackData();
    }
  }
  
  delay(10);
}

// WebSocket Event Handler
void webSocketEvent(uint8_t num, WStype_t type, uint8_t * payload, size_t length) {
  switch(type) {
    case WStype_DISCONNECTED:
      Serial.println("WS:Client disconnected");
      break;
    case WStype_CONNECTED:
      Serial.println("WS:Client connected");
      webSocket.sendTXT(num, "OK:CONNECTED");
      break;
    case WStype_TEXT:
      char command[BUFFER_SIZE];
      memcpy(command, payload, length);
      command[length] = '\0';
      Serial.print("WS:Command received: ");
      Serial.println(command);
      processCommand(command);
      break;
  }
}

// WebSocket'e veri gönder
void sendWebSocketMessage(const char* message) {
  webSocket.broadcastTXT(message);
}

// Biyo-Geribildirim Verisi Gönder
void sendBiofeedbackData() {
  char msg[128];
  snprintf(msg, sizeof(msg), "BIO:GSR:%.2f;PULSE:%.2f;STRESS:%.2f", gsrValue, pulseValue, stressLevel);
  sendWebSocketMessage(msg);
}

// ADS1115'ten A0 kanalini oku (0.0 - 1.0 normalize)
float ads1115ReadA0() {
  if (!ads1115Ready) return -1.0;
  Wire.beginTransmission(ADS1115_ADDR);
  Wire.write(0x01);              // config register pointer
  Wire.write(ADS1115_CONF >> 8);
  Wire.write(ADS1115_CONF & 0xFF);
  Wire.endTransmission();
  delay(2);
  Wire.beginTransmission(ADS1115_ADDR);
  Wire.write(0x00);              // conversion register pointer
  Wire.endTransmission();
  Wire.requestFrom((uint8_t)ADS1115_ADDR, (uint8_t)2);
  if (Wire.available() < 2) return -1.0;
  int16_t raw = (Wire.read() << 8) | Wire.read();
  // +/-6.144V -> 0..3.3V normalize icin offset 0.5 varsayimi yerine gercek olcum:
  // Burada tek uclu (A0-GND) oldugundan 0..6.144V -> 0..1 bolgesi normalize edilir
  float volts = raw * 6.144 / 32768.0;
  return constrain(volts / 6.144, 0.0, 1.0);
}

// Biyo-Geribildirim Oto-Ayar Döngüsü
void biofeedbackLoop() {
  // GSR: once ADS1115 A0 (gercek olcum), yoksa GPIO34 simulasyon
  float gsrAds = ads1115ReadA0();
  gsrValue = (gsrAds >= 0.0) ? gsrAds : (analogRead(GSR_PIN) / 4095.0);
  pulseValue = analogRead(PULSE_PIN) / 4095.0;  // 0.0 - 1.0
  
  // Stres seviyesi hesapla
  stressLevel = (gsrValue + pulseValue) / 2.0;
  
  // Oto-Ayar: Stres yükseksece faz kaymasını azalt
  if (stressLevel > 0.7 && currentPhase > 0.5) {
    float newPhase = currentPhase - 0.05;
    if (newPhase >= 0.0) {
      currentPhase = newPhase;
      if (ad9833) {
        ad9833->setPhase(0, currentPhase * 360.0);
      }
      Serial.print("BIO:AUTO_ADJUST:PHASE:");
      Serial.println(currentPhase, 6);
    }
  }
  
  // Harmonik katmanlama aktifse
  if (harmonicEnabled && harmonicFreq1 > 0) {
    // Harmonik frekansları simüle (AD9833 tek kanal olduğu için yazılım tabanlı)
    // Gerçek uygulamada ikinci bir AD9833 veya DDS modülü gerekir
  }
}

void processCommand(char* command) {
  // Komut ayrıştır
  char* token;
  char freqStr[32] = {0};
  char phaseStr[32] = {0};
  char actionStr[32] = {0};
  
  // FREQ:[hz];PHASE:[oran];ACTION:[START/STOP]
  
  // FREQ ayrıştır
  token = strstr(command, "FREQ:");
  if (token) {
    token += 5;  // "FREQ:" atla
    char* end = strchr(token, ';');
    if (end) {
      int len = end - token;
      if (len < 31) {
        strncpy(freqStr, token, len);
        freqStr[len] = '\0';
      }
    }
  }
  
  // PHASE ayrıştır
  token = strstr(command, "PHASE:");
  if (token) {
    token += 6;  // "PHASE:" atla
    char* end = strchr(token, ';');
    if (end) {
      int len = end - token;
      if (len < 31) {
        strncpy(phaseStr, token, len);
        phaseStr[len] = '\0';
      }
    }
  }
  
  // ACTION ayrıştır
  token = strstr(command, "ACTION:");
  if (token) {
    token += 7;  // "ACTION:" atla
    char* end = strchr(token, ';');
    if (end) {
      int len = end - token;
      if (len < 31) {
        strncpy(actionStr, token, len);
        actionStr[len] = '\0';
      }
    } else {
      // Son parametre olabilir
      strncpy(actionStr, token, 31);
    }
  }
  
  // Frekans ayarla
  if (strlen(freqStr) > 0) {
    float freq = atof(freqStr);
    if (freq > 0 && freq < 12500000) {  // AD9833 max 12.5 MHz
      if (ad9833) {
        ad9833->setFrequency(0, freq);
        currentFreq = freq;
        Serial.print("OK:FREQ_SET:");
        Serial.println(freq, 6);
      }
    } else {
      Serial.println("ERROR:INVALID_FREQ");
      return;
    }
  }
  
  // Faz ayarla
  if (strlen(phaseStr) > 0) {
    float phaseRatio = atof(phaseStr);
    if (phaseRatio >= 0.0 && phaseRatio <= 1.0) {
      if (ad9833) {
        // Faz oranını dereceye çevir (0.0-1.0 -> 0-360°)
        float phaseDegrees = phaseRatio * 360.0;
        ad9833->setPhase(0, phaseDegrees);
        currentPhase = phaseRatio;
        Serial.print("OK:PHASE_SET:");
        Serial.println(phaseRatio, 6);
      }
    } else {
      Serial.println("ERROR:INVALID_PHASE");
      return;
    }
  }
  
  // İşlemi gerçekleştir
  if (strlen(actionStr) > 0) {
    if (strcmp(actionStr, "START") == 0) {
      if (ad9833) {
        ad9833->enableOutput(true);
        running = true;
        Serial.println("OK:STARTED");
        sendWebSocketMessage("OK:STARTED");
      }
    } else if (strcmp(actionStr, "STOP") == 0) {
      if (ad9833) {
        ad9833->enableOutput(false);
        running = false;
        Serial.println("OK:STOPPED");
        sendWebSocketMessage("OK:STOPPED");
      }
    } else if (strcmp(actionStr, "BIO_ON") == 0) {
      biofeedbackEnabled = true;
      Serial.println("OK:BIOFEEDBACK_ENABLED");
      sendWebSocketMessage("OK:BIOFEEDBACK_ENABLED");
    } else if (strcmp(actionStr, "BIO_OFF") == 0) {
      biofeedbackEnabled = false;
      Serial.println("OK:BIOFEEDBACK_DISABLED");
      sendWebSocketMessage("OK:BIOFEEDBACK_DISABLED");
    } else if (strcmp(actionStr, "HARMONIC_ON") == 0) {
      harmonicEnabled = true;
      Serial.println("OK:HARMONIC_ENABLED");
      sendWebSocketMessage("OK:HARMONIC_ENABLED");
    } else if (strcmp(actionStr, "HARMONIC_OFF") == 0) {
      harmonicEnabled = false;
      Serial.println("OK:HARMONIC_DISABLED");
      sendWebSocketMessage("OK:HARMONIC_DISABLED");
    } else {
      Serial.println("ERROR:INVALID_ACTION");
    }
  }
  
  // Durum raporu
  if (running) {
    Serial.print("STATUS:RUNNING:");
    Serial.print(currentFreq, 6);
    Serial.print(",");
    Serial.println(currentPhase, 6);
  } else {
    Serial.println("STATUS:STOPPED");
  }
}

/*
 * Komut Formatı:
 * FREQ:[frekans_hz];PHASE:[faz_orani];ACTION:[START/STOP]
 * 
 * Örnekler:
 * FREQ:7.830000;PHASE:0.950000;ACTION:START
 * FREQ:15.500000;PHASE:0.970000;ACTION:START
 * ACTION:STOP
 * 
 * Yanıt Formatı:
 * OK:[mesaj]
 * ERROR:[hata_mesaji]
 * STATUS:[RUNNING/STOPPED]:[frekans],[faz]
 */

/*
 * AD9833 Kütüphanesi Kurulumu:
 * Arduino IDE'de -> Library Manager -> "AD9833" arat
 * Veya: https://github.com/LowPowerLab/AD9833
 * 
 * Bağlantılar:
 * ESP32 GPIO25 -> AD9833 FSYNC
 * ESP32 GPIO26 -> AD9833 SDATA (MOSI)
 * ESP32 GPIO27 -> AD9833 SCLK (SCK)
 * ESP32 3.3V   -> AD9833 VCC
 * ESP32 GND    -> AD9833 GND
 */
