"""
SANAL ARA KUTU SİMÜLATÖRÜ
Gerçek ESP32'nin yerine geçen program.
Port 8001'de çalışır.
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass
from flask import Flask, request, jsonify
from flask_cors import CORS
import random
import time

app = Flask(__name__)
CORS(app)

# Sanal donanım durumu
sanal_durum = {
    "bagli": True,
    "aktif": False,
    "frekans_hz": 0.0,
    "dalga_sekli": "sinus",
    "empedans_ohm": 45000,  # Başlangıç cilt direnci (~45kΩ)
    "sicaklik_c": 25.0,
    "bobin_durumu": "HAZIR"
}

@app.route('/api/donanim/baglan', methods=['GET'])
def baglan():
    """ESP32 bağlanma simülasyonu"""
    return jsonify({
        "status": "success",
        "mesaj": "✅ Sanal ESP32 bağlandı",
        "versiyon": "v1.0-simulasyon",
        "zaman": time.strftime("%H:%M:%S")
    })

@app.route('/api/donanim/sinyal-uret', methods=['POST'])
def sinyal_uret():
    """Frekans üretme simülasyonu"""
    data = request.json or {}
    sanal_durum["aktif"] = True
    sanal_durum["frekans_hz"] = data.get("frekans_hz", 432)
    sanal_durum["dalga_sekli"] = data.get("dalga_sekli", "sinus")
    
    print(f"🔊 [SANAL DONANIM] {sanal_durum['frekans_hz']} Hz "
          f"{sanal_durum['dalga_sekli']} dalgası ÜRETİLİYOR...")
    
    return jsonify({
        "status": "success",
        "mesaj": f"✅ {sanal_durum['frekans_hz']} Hz sinyal üretildi",
        "bobin_durumu": "AKTİF",
        "guc_tuketimi_w": round(random.uniform(0.5, 2.5), 2)
    })

@app.route('/api/donanim/telemetri', methods=['GET'])
def telemetri():
    """Sensör verisi simülasyonu (empedans, sıcaklık)"""
    # Gerçekçi dalgalanmalar ekle
    sanal_durum["empedans_ohm"] = max(10000, 
        sanal_durum["empedans_ohm"] + random.randint(-500, 500))
    sanal_durum["sicaklik_c"] = 25.0 + (random.random() * 2.0)
    
    return jsonify({
        "status": "success",
        "veriler": {
            "empedans_ohm": sanal_durum["empedans_ohm"],
            "sicaklik_c": round(sanal_durum["sicaklik_c"], 1),
            "aktif": sanal_durum["aktif"],
            "frekans_hz": sanal_durum["frekans_hz"],
            "bobin_durumu": sanal_durum["bobin_durumu"]
        }
    })

@app.route('/api/donanim/durdur', methods=['POST'])
def durdur():
    """Sinyali durdur"""
    sanal_durum["aktif"] = False
    sanal_durum["frekans_hz"] = 0.0
    print("⏹️ [SANAL DONANIM] Sinyal durduruldu.")
    return jsonify({"status": "success", "mesaj": "Donanım durduruldu"})

if __name__ == '__main__':
    print("=" * 50)
    print("🔌 SANAL ARA KUTU SİMÜLATÖRÜ BAŞLATILDI")
    print("🌐 Dinlenen Port: 8001")
    print("📡 Gerçek ESP32 yerine bu program çalışacak")
    print("=" * 50)
    app.run(host='127.0.0.1', port=8001, debug=False)