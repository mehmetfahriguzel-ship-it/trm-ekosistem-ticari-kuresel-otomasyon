# bilgehan_frekans_arastirici_ajani.py
# Bilgehan Global Frekans Araştırmacısı & Kuantum Sinyal Üreteci · Backend Modülü

import sys
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import datetime
import os
import math

# EEG frekans işleyici: simüle EEG -> FFT bant ayrıştırma -> 180° ters faz nötrleme
from eeg_frekans_isleyici import EEGFrekansIsleyici, semptom_eslestir

app = FastAPI(title="Bilgehan Kuantum Sinyal Üreteci ve Ajan", version="1.3")

# Ajanın EEG analiz hattı (örnekleme 256 Hz -> Beta bandı 12-30 Hz güvenle ölçülür)
eeg_isleyici = EEGFrekansIsleyici(sample_rate=256.0, duration=2.0)

# Arşiv her zaman bu dosyanın yanındaki klasöre yazılır; CWD değiştikçe ikiye bölünmesin.
ARSIV_DIZINI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'arsiv')

# Flask bilgehan_agent.py 8000'i kullanır; iki ajan aynı portu kapmasın.
PORT = int(os.environ.get("BILGEHAN_FASTAPI_PORT", "8010"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str
    guest: dict = None
    context: str = None
    timestamp: str = None

class SignalRequest(BaseModel):
    waveType: str  # sine, square, triangle, sawtooth
    frequency: float  # Hz
    amplitude: float  # 0.0 - 1.0
    duration: int = 5  # saniye

class ReportRequest(BaseModel):
    guest: dict
    terminalLogs: list
    summary: str
    timestamp: str

class EEGAnalizRequest(BaseModel):
    semptom: str = None          # serbest Türkçe metin: "stres", "uykusuzluk", "odak"...
    stressLevel: float = None    # 0.0-1.0; verilmezse semptom eşleşmesinden türetilir
    inversionRatio: float = 1.0  # 0.0-1.0; ters faz nötrleme şiddeti
    seed: int = None             # tekrarlanabilir simülasyon
    waveforms: bool = False      # dalga örneklerini de döndür (panel çizimi için)

@app.get("/")
def read_root():
    return {"status": "Bilgehan Kuantum Sinyal Üreteci ve Ajan Çevrimiiçi", "version": "1.3"}

@app.post("/api/bilgehan-arastir")
def research_frequency(req: QueryRequest):
    q = req.query.lower()
    if q == "ping":
        return {"status": "ok"}

    # Semptom/stres talebi EEG hattına bağlanır: hedef bant + tespit edilen frekans + nötrleme
    eslesme = semptom_eslestir(req.query)
    try:
        analiz = eeg_isleyici.analiz(semptom=req.query, include_waveforms=False)
        stres = analiz["stres_tespiti"]
        notr = analiz["notrlestirme"]
        eeg_bloku = {
            "hedefBant": eslesme["band"],
            "referansFrekansHz": eslesme["target_freq"],
            "aksiyon": eslesme["aksiyon"],
            "tespitEdilenStresHz": stres["frekans_hz"],
            "stresGenlikuV": stres["genlik_uV"],
            "stresSiddeti": stres["siddet"],
            "goreliGucYuzde": stres["goreli_guc_yuzde"],
            "oncesiBantGucu": notr["oncesi_bant_gucu_uV2"],
            "sonrasiBantGucu": notr["sonrasi_bant_gucu_uV2"],
            "bastirmaDb": notr["bastirma_db"],
        }
        cevap = (
            f"Küresel veritabanına göre '{req.query}' için en uygun dalga boyu harmonik rezonans "
            f"ile desteklenmektedir. EEG simülasyonunda {eslesme['band']} bandında "
            f"{stres['frekans_hz']} Hz stres bileşeni ({stres['siddet']}) ölçüldü; aynı genlikte "
            f"180° ters faz sinyali üretilerek bant gücü {notr['oncesi_bant_gucu_uV2']} -> "
            f"{notr['sonrasi_bant_gucu_uV2']} uV^2 değerine indirildi (yıkıcı girişim)."
        )
    except Exception as exc:
        eeg_bloku = {"hata": str(exc)}
        cevap = f"Küresel veritabanına göre '{req.query}' için EEG analizi üretilemedi."

    return {
        "status": "success",
        "timestamp": datetime.datetime.now().strftime("%H:%M:%S"),
        "researcher": "Bilgehan · Sinyal ve Frekans Uzmanı",
        "title": f"Frekans Analizi: {req.query}",
        "answer": cevap,
        "eeg": eeg_bloku
    }

@app.post("/api/eeg-analiz")
def eeg_analiz(req: EEGAnalizRequest):
    """Tam EEG raporu: bant analizi, stres tespiti ve ters faz nötrleme sonuçları."""
    try:
        return eeg_isleyici.analiz(
            semptom=req.semptom,
            stress_level=req.stressLevel,
            seed=req.seed,
            inversion_ratio=req.inversionRatio,
            include_waveforms=req.waveforms,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.post("/api/sinyal-uret")
def generate_signal(req: SignalRequest):
    try:
        # Dalga tipine göre biyolojik etki ve açıklama sentezle
        effects = {
            "sine": "Sinüs dalgası aktif: Pürüzsüz akım ile Schumann (7.83 Hz) ve hücre içi dengeleme sağlanıyor.",
            "square": "Kare dalgası aktif: Keskin darbe ile hücre zarı iyon kanalları uyarılıyor ve patojen zarları hedefleniyor.",
            "triangle": "Üçgen dalgası aktif: Derin dokulara ve iskelet/eklem sistemine nüfuz ediliyor.",
            "sawtooth": "Testere dişi dalgası aktif: Zengin harmonik spektrum ile enerji blokajları çözülüyor ve lenf akışı tetikleniyor."
        }
        
        description = effects.get(req.waveType, "Özel dalga formu uygulandı.")
        
        # Loglama
        os.makedirs(ARSIV_DIZINI, exist_ok=True)
        log_entry = f"[{datetime.datetime.now().strftime('%H:%M:%S')}] SİNYAL ÜRETİLDİ -> Tip: {req.waveType}, Frekans: {req.frequency} Hz, Genlik: {req.amplitude}\n"
        with open(os.path.join(ARSIV_DIZINI, "sinyal_log.txt"), "a", encoding="utf-8") as f:
            f.write(log_entry)
            
        return {
            "status": "success",
            "message": f"{req.frequency} Hz değerinde {req.waveType.upper()} dalgası başarıyla üretildi.",
            "biologicalEffect": description,
            "parameters": {
                "waveType": req.waveType,
                "frequency": req.frequency,
                "amplitude": req.amplitude,
                "cycleTimeMs": round(1000 / req.frequency, 2) if req.frequency > 0 else 0
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/rapor-kaydet")
def save_session_report(req: ReportRequest):
    try:
        os.makedirs(ARSIV_DIZINI, exist_ok=True)
        guest_info = req.guest
        fname = guest_info.get("firstName", "Misafir")
        lname = guest_info.get("lastName", "")
        title = guest_info.get("title", "Bay")
        
        filename_safe = f"{title}_{fname}_{lname}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        filename_safe = filename_safe.replace(" ", "_")
        filepath = os.path.join(ARSIV_DIZINI, filename_safe)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("============================================================\n")
            f.write(" BİO REZONANS FREKANS DÜZENLEYİCİ CİHAZ · SEANS ARŞİV RAPORU\n")
            f.write("============================================================\n")
            f.write(f"Tarih/Saat: {req.timestamp}\n")
            f.write(f"Misafir: {title} {fname} {lname}\n")
            f.write("------------------------------------------------------------\n")
            f.write(" SİSTEM TERMİNAL LOGLARI:\n")
            for log in req.terminalLogs:
                f.write(f"{log}\n")
            f.write("============================================================\n")
            
        return {"status": "success", "message": f"Rapor başarıyla kaydedildi: {filepath}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=PORT)
