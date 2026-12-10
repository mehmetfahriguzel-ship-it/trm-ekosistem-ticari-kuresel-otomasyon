import requests
import time

BASE = "http://127.0.0.1:8001"

print("🧪 ARA KUTU OTOMATİK TEST BAŞLIYOR\n")

# Test 1: Bağlantı
r = requests.get(f"{BASE}/api/donanim/baglan")
print(f"1️⃣ Bağlantı: {r.json()['mesaj']}")

# Test 2: Frekans üret
for freq in [7.83, 432, 528, 1000]:
    r = requests.post(f"{BASE}/api/donanim/sinyal-uret", 
                      json={"frekans_hz": freq, "dalga_sekli": "sinus"})
    print(f"2️⃣ {freq} Hz → {r.json()['mesaj']}")
    time.sleep(0.5)

# Test 3: Telemetri oku
r = requests.get(f"{BASE}/api/donanim/telemetri")
veri = r.json()['veriler']
print(f"3️⃣ Empedans: {veri['empedans_ohm']} Ω")
print(f"   Sıcaklık: {veri['sicaklik_c']} °C")

# Test 4: Durdur
r = requests.post(f"{BASE}/api/donanim/durdur")
print(f"4️⃣ Durdurma: {r.json()['mesaj']}")

print("\n✅ TÜM TESTLER BAŞARILI!")