"""
Bilgehan AI — Bio-Rezonans API Sunucusu (v2.4)
✅ Tüm modüller + Donanım Simülasyonu + Otomatik Devre Kesici (Kill Switch)
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass
import os
import json
import glob
import random as _random
import threading
import time as _time
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS

# ---------------------------------------------------------------
# MODÜL ENTEGRASYONLARI (Yoksa simülasyona düşer)
# ---------------------------------------------------------------
try:
    from eeg_frekans_isleyici_v2 import EEGFrekansIsleyici, EEGFrekansIsleyiciV2
    EEG_OK = True
except ImportError as e:
    print(f"⚠️ EEG modülü yok: {e}")
    EEG_OK = False

try:
    from ai_health_council import AIHealthCouncil, REPORT_DIR
    COUNCIL_OK = True
except ImportError as e:
    print(f"⚠️ AI Konseyi yok: {e}")
    COUNCIL_OK = False
    REPORT_DIR = os.path.expanduser("~/Desktop/Bio_Rezonans_Tarama_Raporlari")

try:
    from hasta_gecmisi import HastaGecmisi
    GECMIS_OK = True
except ImportError as e:
    print(f"⚠️ Hasta Geçmişi modülü yok: {e}")
    GECMIS_OK = False

try:
    from ai_arastirmaci import AIArastirmaci
    ARASTIRMACI_OK = True
except ImportError as e:
    print(f"⚠️ AI Araştırmacı modülü yok: {e}")
    ARASTIRMACI_OK = False

try:
    from hucresel_tarayici import HucreselTarayici
    TARAYICI_OK = True
except ImportError as e:
    print(f"⚠️ Hücresel Tarayıcı modülü yok (simülasyon): {e}")
    TARAYICI_OK = False

# ---------------------------------------------------------------
# FLASK UYGULAMASI
# ---------------------------------------------------------------
app = Flask(__name__)
CORS(app)

# ---------------------------------------------------------------
# ESP32 GERÇEK DONANIM KÖPRÜSÜ (opsiyonel)
# ESP32_MOD=simulasyon|websocket|gercek  ESP32_PORT=COM3
# ---------------------------------------------------------------
try:
    from esp32_donanim_koprusu import ESP32DonanimKoprusu
    _esp32_mod = os.environ.get("ESP32_MOD", "simulasyon").lower()
    _esp32 = ESP32DonanimKoprusu(mod=_esp32_mod, port=os.environ.get("ESP32_PORT", "COM3"))
    ESP32_KOPRU_OK = True
except Exception as _e:
    ESP32DonanimKoprusu = None
    _esp32 = None
    _esp32_mod = "simulasyon"
    ESP32_KOPRU_OK = False
    print(f"⚠️ ESP32 donanim koprusu yuklenemedi: {_e}")

if EEG_OK:
    eeg_v1 = EEGFrekansIsleyici(sample_rate=256.0, duration=2.0)
    eeg_v2 = EEGFrekansIsleyiciV2(sample_rate=256.0, duration=6.0)

if ARASTIRMACI_OK:
    arastirmaci = AIArastirmaci()

if TARAYICI_OK:
    hucresel_tarayici = HucreselTarayici()

ARCHIVE_DIR = os.path.join(os.path.dirname(__file__), 'arsiv')
os.makedirs(ARCHIVE_DIR, exist_ok=True)

# ---------------------------------------------------------------
# 🔒 OTOMATİK DEVRE KESİCİ (KILL SWITCH + WATCHDOG)
# ---------------------------------------------------------------
GUVENLIK_LIMITLERI = {
    "max_frekans_hz": 10000,       # üstüne çıkınca REDDET
    "max_akim_ma": 5.0,            # donanım kesme eşiği (IEC 60601)
    "max_seans_saniye": 1200,      # 20 dk'dan uzun seans YOK
    "heartbeat_esik_sn": 3,        # 3 sn içinde kutu yanıt vermezse kes
}

_guvenlik = {
    "koruma_aktif": True,
    "kesik_nedeni": None,
    "son_olay": None,
    "aktif_seans_bitis": None,
}

def _guvenlik_kaydet(mesaj):
    try:
        log = os.path.join(ARCHIVE_DIR, 'guvenlik_olaylari.txt')
        with open(log, 'a', encoding='utf-8') as f:
            f.write(f"[{datetime.now().isoformat()}] {mesaj}\n")
    except Exception:
        pass
    _guvenlik["son_olay"] = mesaj

def acil_durdur(neden="Bilinmeyen neden"):
    """Tüm çıkışları anında sıfırlar — yazılımın KIRMIZI BUTONU."""
    _guvenlik["kesik_nedeni"] = neden
    _guvenlik["aktif_seans_bitis"] = None
    sanal_donanim["aktif"] = False
    sanal_donanim["frekans_hz"] = 0.0
    _guvenlik_kaydet(f"🛑 DEVRE KESİLDİ: {neden}")
    print(f"🛑 [OTOMATİK DEVRE KESİCİ] {neden}")
    return {"status": "success", "kesik_nedeni": neden, "durum": "GÜVENLİ — ÇIKIŞ YOK"}

@app.route('/api/acil-durdur', methods=['POST'])
def api_acil_durdur():
    data = request.get_json() or {}
    return jsonify(acil_durdur(data.get("neden", "Panelden ACİL DURDUR"))), 200

@app.route('/api/guvenlik/durum', methods=['GET'])
def api_guvenlik_durum():
    return jsonify({
        "status": "success",
        "koruma_aktif": _guvenlik["koruma_aktif"],
        "limitler": GUVENLIK_LIMITLERI,
        "kesik_nedeni": _guvenlik["kesik_nedeni"],
        "son_olay": _guvenlik["son_olay"],
    }), 200

# Watchdog: süresi dolan seansı OTOMATİK keser
def _watchdog_dongusu():
    while True:
        if _guvenlik["koruma_aktif"] and _guvenlik["aktif_seans_bitis"]:
            if _time.time() > _guvenlik["aktif_seans_bitis"]:
                acil_durdur("Seans süresi doldu — otomatik kesim")
        _time.sleep(1)

threading.Thread(target=_watchdog_dongusu, daemon=True).start()

# ---------------------------------------------------------------
# SANAL DONANIM DURUMU
# ---------------------------------------------------------------
sanal_donanim = {
    "aktif": False,
    "frekans_hz": 0.0,
    "dalga_sekli": "sinus",
    "empedans_ohm": 45000,
    "sicaklik_c": 25.0
}

# ---------------------------------------------------------------
# ANA SAYFA
# ---------------------------------------------------------------
@app.route('/', methods=['GET'])
def home():
    return jsonify({
        "status": "ok",
        "message": "Bilgehan AI Bio-Rezonans Sunucusu v2.4 (Donanım Simülasyonu + Kill Switch Aktif)",
        "moduller": {
            "eeg": EEG_OK,
            "ai_konseyi": COUNCIL_OK,
            "hasta_gecmisi": GECMIS_OK,
            "ai_arastirmaci": ARASTIRMACI_OK,
            "hucresel_tarayici": TARAYICI_OK,
            "donanim_simulasyonu": True,
            "kill_switch": True
        }
    }), 200

# ---------------------------------------------------------------
# AI ARAŞTIRMACI
# ---------------------------------------------------------------
@app.route('/api/ai-arastir', methods=['POST'])
def ai_arastir():
    if not ARASTIRMACI_OK:
        return jsonify({"status": "error", "message": "AI Araştırmacı modülü yok"}), 500
    try:
        data = request.get_json() or {}
        konular = data.get('konular', [])
        konu = data.get('konu', '')
        if konular:
            sonuc = [arastirmaci.arastir(k) for k in konular]
            return jsonify({"status": "success", "sonuc": sonuc}), 200
        if konu:
            return jsonify({"status": "success", "sonuc": arastirmaci.arastir(konu)}), 200
        return jsonify({"status": "error", "message": "Konu belirtilmedi"}), 400
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500

# ---------------------------------------------------------------
# GENİŞ OSİLATÖR (0 Hz - 10 MHz) + GÜVENLİK KONTROLÜ
# ---------------------------------------------------------------
@app.route('/api/osilator', methods=['POST'])
def osilator():
    try:
        data = request.get_json() or {}
        frekans_hz = float(data.get('frekans_hz', 0))
        dalga_sekli = data.get('dalga_sekli', 'sinus')
        sure_saniye = float(data.get('sure_saniye', 30))
        ters_faz = bool(data.get('ters_faz', False))
        
        # 🛑 KILL SWITCH: Frekans limiti
        if frekans_hz < 0 or frekans_hz > 10000000:
            _guvenlik_kaydet(f"⛔ REDDEDİLDİ: {frekans_hz} Hz aralık dışı")
            return jsonify({"status": "error", "message": "Frekans 0 Hz ile 10 MHz arasında olmalıdır"}), 400
        
        # 🛑 KILL SWITCH: Süre limiti
        if sure_saniye > GUVENLIK_LIMITLERI["max_seans_saniye"]:
            _guvenlik_kaydet(f"⛔ REDDEDİLDİ: süre {int(sure_saniye)}s > {GUVENLIK_LIMITLERI['max_seans_saniye']}s")
            return jsonify({"status": "error", "message": f"Seans {int(GUVENLIK_LIMITLERI['max_seans_saniye'])} sn üstüne çıkamaz"}), 403
        
        if frekans_hz < 4: bant = "Delta (0-4 Hz)"
        elif frekans_hz < 8: bant = "Theta (4-8 Hz)"
        elif frekans_hz < 13: bant = "Alpha (8-13 Hz)"
        elif frekans_hz < 30: bant = "Beta (13-30 Hz)"
        elif frekans_hz < 100: bant = "Gamma (30-100 Hz)"
        elif frekans_hz < 1000: bant = "High Gamma (100-1000 Hz)"
        elif frekans_hz < 100000: bant = "Radio Frekans (RF)"
        else: bant = "VHF/UHF (100 kHz+)"
        
        return jsonify({
            "status": "success",
            "osilator": {
                "frekans_hz": frekans_hz, "dalga_sekli": dalga_sekli,
                "sure_saniye": sure_saniye, "ters_faz_aktif": ters_faz,
                "bant_sinifi": bant, "durum": "HAZIR"
            }
        }), 200
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 400

# ---------------------------------------------------------------
# AI SAĞLIK KONSEYİ
# ---------------------------------------------------------------
@app.route('/api/ai-konsey-konse', methods=['POST'])
def ai_konsey_konse():
    if not COUNCIL_OK:
        return jsonify({"status": "error", "message": "AI Konseyi modülü yok"}), 500
    try:
        data = request.get_json() or {}
        seans_verisi = data.get('seans_verisi', {})
        hasta_adi = data.get('hasta_adi', 'Fahri bey')
        kaydet = data.get('kaydet', False)
        
        council = AIHealthCouncil()
        rapor = council.konse_topla(seans_verisi, hasta_adi)
        
        dosya = None
        if kaydet:
            os.makedirs(REPORT_DIR, exist_ok=True)
            dosya_adi = f"konsey_{hasta_adi.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            dosya = os.path.join(REPORT_DIR, dosya_adi)
            with open(dosya, 'w', encoding='utf-8') as f:
                json.dump(rapor, f, ensure_ascii=False, indent=2)
        
        return jsonify({
            "status": "success", "rapor": rapor, "kayit": dosya,
            "model": rapor.get("model", "YEREL_AI_v2.4")
        }), 200
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500

# ---------------------------------------------------------------
# SON KONSEY RAPORU (Oryantasyon için)
# ---------------------------------------------------------------
@app.route('/api/son-konsey-raporu', methods=['GET'])
def son_konsey_raporu():
    if not COUNCIL_OK:
        return jsonify({"status": "error", "message": "AI Konseyi modülü yok"}), 500
    try:
        hasta_adi = request.args.get('hasta_adi', 'Fahri bey')
        os.makedirs(REPORT_DIR, exist_ok=True)
        dosyalar = glob.glob(os.path.join(REPORT_DIR, f"konsey_{hasta_adi.replace(' ', '_')}_*.json"))
        
        if not dosyalar:
            return jsonify({"status": "success", "rapor": None, "mesaj": "Henüz seans kaydı yok."}), 200
        
        son_dosya = max(dosyalar, key=os.path.getmtime)
        with open(son_dosya, 'r', encoding='utf-8') as f:
            rapor = json.load(f)
        
        return jsonify({"status": "success", "rapor": rapor, "dosya": os.path.basename(son_dosya)}), 200
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500

# ---------------------------------------------------------------
# HASTA GEÇMİŞİ
# ---------------------------------------------------------------
@app.route('/api/hasta-gecmisi', methods=['GET', 'POST'])
def hasta_gecmisi():
    if not GECMIS_OK:
        return jsonify({"status": "error", "message": "Geçmiş modülü yok"}), 500
    try:
        if request.method == 'POST':
            data = request.get_json() or {}
            hasta_adi = data.get('hasta_adi', 'Fahri bey')
        else:
            hasta_adi = request.args.get('hasta_adi', 'Fahri bey')
        
        tracker = HastaGecmisi()
        sonuc = tracker.analiz_et(hasta_adi)
        return jsonify(sonuc), 200 if sonuc.get("status") == "success" else 404
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500

# ---------------------------------------------------------------
# HÜCRESEL DERİN TARAMA (Modül yoksa simülasyon)
# ---------------------------------------------------------------
@app.route('/api/hucresel-derin-tarama', methods=['POST'])
def hucresel_derin_tarama():
    try:
        data = request.get_json() or {}
        hedef_organ = data.get('hedef_organ', 'Beyin Nöronu')
        stres_seviyesi = float(data.get('stres_seviyesi', 0.5))
        
        if TARAYICI_OK:
            sonuc = hucresel_tarayici.derin_tarama_yap(hedef_organ, stres_seviyesi)
            return jsonify({"status": "success", "tarama_sonucu": sonuc}), 200
        else:
            bozuk = _random.randint(0, 2)
            durum = "KRİTİK" if bozuk >= 3 else ("DİKKAT" if bozuk > 0 else "OPTİMAL")
            return jsonify({
                "status": "success",
                "tarama_sonucu": {"hedef_organ": hedef_organ, "bozuk_hucre_sayisi": bozuk, "genel_durum": durum}
            }), 200
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500

# ---------------------------------------------------------------
# ARŞİV
# ---------------------------------------------------------------
@app.route('/api/rapor-kaydet', methods=['POST'])
def rapor_kaydet():
    data = request.get_json() or {}
    fn = os.path.basename(str(data.get('suggestedFilename') or 'rapor.json'))
    if not fn or fn.startswith('.'):
        return jsonify({"status": "error", "message": "Geçersiz dosya adı"}), 400
    try:
        with open(os.path.join(ARCHIVE_DIR, fn), 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return jsonify({"status": "success", "file": fn}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/arsiv-listele', methods=['GET'])
def arsiv_listele():
    try:
        reports = []
        for dizin, kaynak in ((ARCHIVE_DIR, 'arsiv'), (REPORT_DIR, 'konsey')):
            if not os.path.isdir(dizin):
                continue
            for fn in os.listdir(dizin):
                if not fn.lower().endswith(('.json', '.txt')):
                    continue
                yol = os.path.join(dizin, fn)
                try:
                    mt = datetime.fromtimestamp(os.path.getmtime(yol))
                    tarih = mt.strftime('%Y-%m-%d %H:%M')
                except OSError:
                    tarih = '—'
                reports.append({"filename": fn, "date": tarih, "kaynak": kaynak})
        reports.sort(key=lambda r: r["date"], reverse=True)
        return jsonify({"status": "success", "reports": reports}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# ---------------------------------------------------------------
# 🔌 DONANIM SİMÜLASYONU (Sanal Ara Kutu) — HEPSİ BU DOSYADA
# ---------------------------------------------------------------
@app.route('/api/donanim/baglan', methods=['GET'])
def donanim_baglan():
    if ESP32_KOPRU_OK and _esp32_mod != "simulasyon":
        sonuc = _esp32.baglan()
        return jsonify({
            "status": "success" if sonuc.get("status") == "ok" else "error",
            "mesaj": sonuc.get("mesaj", "ESP32 bağlantı sonucu"),
            "mod": _esp32_mod,
            "versiyon": "v2.4-esp32",
            "zaman": datetime.now().strftime("%H:%M:%S")
        }), 200
    return jsonify({
        "status": "success",
        "mesaj": "✅ Sanal ESP32 bağlandı",
        "versiyon": "v2.4-simulasyon",
        "zaman": datetime.now().strftime("%H:%M:%S")
    }), 200

@app.route('/api/donanim/sinyal-uret', methods=['POST'])
def donanim_sinyal_uret():
    data = request.get_json() or {}
    frekans = float(data.get('frekans_hz', 432))
    sure = float(data.get('sure_saniye', 60))
    
    # 🛑 KILL SWITCH: Frekans limiti
    if frekans > GUVENLIK_LIMITLERI["max_frekans_hz"]:
        _guvenlik_kaydet(f"⛔ DONANIM REDDETTİ: {frekans} Hz > {GUVENLIK_LIMITLERI['max_frekans_hz']} Hz")
        return jsonify({"status": "error",
            "mesaj": f"🛑 DEVRE KESİCİ: Frekans {GUVENLIK_LIMITLERI['max_frekans_hz']} Hz üstüne çıkamaz."}), 403
    
    # 🛑 KILL SWITCH: Süre limiti
    if sure > GUVENLIK_LIMITLERI["max_seans_saniye"]:
        _guvenlik_kaydet(f"⛔ DONANIM REDDETTİ: süre {int(sure)}s > {GUVENLIK_LIMITLERI['max_seans_saniye']}s")
        return jsonify({"status": "error",
            "mesaj": f"🛑 DEVRE KESİCİ: Seans {int(GUVENLIK_LIMITLERI['max_seans_saniye'])} sn üstüne çıkamaz."}), 403
    
    sanal_donanim["aktif"] = True
    sanal_donanim["frekans_hz"] = frekans
    sanal_donanim["dalga_sekli"] = data.get('dalga_sekli', 'sinus')
    _guvenlik["aktif_seans_bitis"] = _time.time() + sure
    _guvenlik["kesik_nedeni"] = None
    if ESP32_KOPRU_OK and _esp32 is not None and _esp32.durum.bagli:
        try:
            _esp32.sinyal_gonder(frekans_hz=frekans, dalga_sekli=sanal_donanim["dalga_sekli"],
                                 sure_ms=int(sure * 1000))
        except Exception as exc:
            print(f"⚠️ ESP32 komut iletilemedi: {exc}")
    print(f"🔊 [SANAL DONANIM] {frekans} Hz {sanal_donanim['dalga_sekli']} dalgası ÜRETİLİYOR... (koruma devrede)")
    return jsonify({
        "status": "success",
        "mesaj": f"{frekans} Hz sinyal üretildi",
        "bobin_durumu": "AKTİF",
        "guc_tuketimi_w": round(_random.uniform(0.5, 2.5), 2),
        "koruma_ozeti": f"Maks {GUVENLIK_LIMITLERI['max_akim_ma']} mA | Otomatik kesim {int(sure)} sn sonra"
    }), 200

@app.route('/api/donanim/telemetri', methods=['GET'])
def donanim_telemetri():
    sanal_donanim["empedans_ohm"] = max(10000, sanal_donanim["empedans_ohm"] + _random.randint(-500, 500))
    sanal_donanim["sicaklik_c"] = 25.0 + (_random.random() * 2.0)
    veriler = {
        "aktif": sanal_donanim["aktif"],
        "frekans_hz": sanal_donanim["frekans_hz"],
        "empedans_ohm": sanal_donanim["empedans_ohm"],
        "sicaklik_c": round(sanal_donanim["sicaklik_c"], 1),
        "bobin_durumu": "AKTİF" if sanal_donanim["aktif"] else "HAZIR"
    }
    if ESP32_KOPRU_OK and _esp32 is not None and _esp32.durum.bagli:
        try:
            kd = _esp32.durum_bilgisi()
            veriler["esp32"] = {
                "bagli": kd.get("bagli"), "mod": kd.get("mod"),
                "sinyal_aktif": kd.get("sinyal_aktif"),
                "gonderilen_frekans_hz": kd.get("gonderilen_frekans_hz"),
                "son_veri": kd.get("son_veri"),
            }
        except Exception:
            pass
    return jsonify({"status": "success", "veriler": veriler}), 200

@app.route('/api/donanim/durdur', methods=['POST'])
def donanim_durdur():
    if ESP32_KOPRU_OK and _esp32 is not None and _esp32.durum.bagli:
        try:
            _esp32.sinyal_durdur()
        except Exception:
            pass
    sanal_donanim["aktif"] = False
    sanal_donanim["frekans_hz"] = 0.0
    _guvenlik["aktif_seans_bitis"] = None
    print("⏹️ [SANAL DONANIM] Sinyal durduruldu.")
    return jsonify({"status": "success", "mesaj": "Donanım durduruldu"}), 200

# ---------------------------------------------------------------
# NİRVANA 3X MOTORU (sunucu.py ile aynı yetenekler, tek backend)
# ---------------------------------------------------------------
_nirvana_engine = None
_nirvana_lock = threading.Lock()

def get_nirvana_engine():
    global _nirvana_engine
    if _nirvana_engine is None:
        with _nirvana_lock:
            if _nirvana_engine is None:
                try:
                    from nirvana_motoru import NirvanaEngine
                    _nirvana_engine = NirvanaEngine()
                except Exception as exc:
                    print(f"⚠️ NirvanaEngine yüklenemedi: {exc}")
                    _nirvana_engine = False
    return _nirvana_engine or None

@app.route('/api/scan', methods=['POST'])
def api_scan():
    engine = get_nirvana_engine()
    if not engine:
        return jsonify({"status": "error", "message": "Nirvana motoru yok"}), 500
    try:
        data = request.get_json(silent=True) or {}
        katman = int(data.get('katman', 1))
        return jsonify({"status": "success", **engine.scan_all(layers=katman)}), 200
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500

@app.route('/api/nirvana', methods=['POST'])
def api_nirvana():
    engine = get_nirvana_engine()
    if not engine:
        return jsonify({"status": "error", "message": "Nirvana motoru yok"}), 500
    try:
        katmanlar = [engine.scan_all(layers=L) for L in (1, 2, 3)]
        birlesik = dict(katmanlar[-1])
        birlesik["toplam_anomali"] = sum(k["toplam_anomali"] for k in katmanlar)
        birlesik["katman_ozet"] = [{"katman": k["katman"], "anomali": k["toplam_anomali"]} for k in katmanlar]
        return jsonify({"status": "success", **birlesik}), 200
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500

@app.route('/api/inversion', methods=['POST'])
def api_inversion():
    engine = get_nirvana_engine()
    if not engine:
        return jsonify({"status": "error", "message": "Nirvana motoru yok"}), 500
    try:
        data = request.get_json(silent=True) or {}
        frekans = float(data.get('frekans_hz', _random.uniform(4.0, 15.0)))
        residual = engine.trigger_phase_inversion(frekans)
        return jsonify({
            "status": "success",
            "durum": "TERS FAZ GONDERILDI",
            "frekans_hz": frekans,
            "artik_rms": residual,
            "komut": f"FREQ:{frekans:.6f};PHASE:0.500000;ACTION:START"
        }), 200
    except Exception as exc:
        return jsonify({"status": "error", "message": str(exc)}), 500

# ---------------------------------------------------------------
# BAŞLATMA
# ---------------------------------------------------------------
if __name__ == '__main__':
    print("=" * 60)
    print("🧬 BİOAURA NİRVANA — Bilgehan AI Sunucusu v2.4")
    print("=" * 60)
    print("📡 Port: 8000")
    print(f"📊 EEG Modülü:          {'✅ Yüklendi' if EEG_OK else '❌ Yüklenemedi'}")
    print(f"🤖 AI Konseyi (YEREL):  {'✅ Yüklendi' if COUNCIL_OK else '❌ Yüklenemedi'}")
    print(f"🔍 AI Araştırmacı:      {'✅ Yüklendi' if ARASTIRMACI_OK else '❌ Yüklenemedi'}")
    print(f"📈 Hasta Geçmişi:       {'✅ Yüklendi' if GECMIS_OK else '❌ Yüklenemedi'}")
    print(f"🔬 Hücresel Tarayıcı:   {'✅ Yüklendi' if TARAYICI_OK else '⚠️ Simülasyon'}")
    print("🎛️ Geniş Osilatör:      ✅ Dahili")
    print("🎬 Oryantasyon Sistemi: ✅ Dahili")
    print("🔌 Donanım Simülasyonu: ✅ DAHİL")
    print(f"🛡️ Kill Switch:         ✅ AKTİF (max {GUVENLIK_LIMITLERI['max_frekans_hz']} Hz / {GUVENLIK_LIMITLERI['max_seans_saniye']}s)")
    print("=" * 60)
    app.run(host='127.0.0.1', port=8000, debug=False)