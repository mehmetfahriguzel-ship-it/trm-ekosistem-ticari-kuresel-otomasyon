import sys
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass
import json
import math
import os
import sqlite3
import struct
import threading
import time
import wave
from datetime import datetime
from typing import Optional

# İsteğe bağlı kütüphaneler (varsa devreye girer)
try:
    import numpy as np
except ImportError:
    np = None

try:
    import serial
except ImportError:
    serial = None

try:
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse
    import uvicorn
except ImportError:
    FastAPI = None
    uvicorn = None


DB_PATH = "nirvana3x_seans_ortami.db"
WAV_DIR = "frekans_dalgalari"


class FrekansOsilasyonMotoru:
    """Girilen frekans numarasına göre dalga üretir, WAV/seri port/seans kaydı yönetir."""

    def __init__(self, db_path: str = DB_PATH, wav_dir: str = WAV_DIR):
        self.db_path = db_path
        self.wav_dir = wav_dir
        os.makedirs(self.wav_dir, exist_ok=True)
        self._init_db()
        self.aktif_seans = {
            "calisiyor": False,
            "frekans_hz": 528.0,
            "dalga_turu": "sinus",
            "ters_faz_180": False,
            "sure_sn": 60,
            "baslangic": None,
            "seri_port": None,
            "son_durum": "Hazır",
        }
        self._durdur_olayi = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS seans_kayitlari (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tarih TEXT,
                frekans_hz REAL,
                dalga_turu TEXT,
                ters_faz_180 INTEGER,
                sure_sn INTEGER,
                notlar TEXT
            )
            """
        )
        conn.commit()
        conn.close()

    def dalga_uret_ve_kaydet(
        self,
        frekans_hz: float,
        sure_sn: int = 5,
        dalga_turu: str = "sinus",
        ters_faz_180: bool = False,
        ornek_hizi: int = 44100,
        genlik: float = 0.45,
    ) -> str:
        """Girilen frekans numarasına göre dijital osilasyon WAV dosyası üretir."""
        dosya_adi = (
            f"freq_{frekans_hz}Hz_{dalga_turu}"
            f"{'_inv180' if ters_faz_180 else ''}.wav"
        )
        dosya_yolu = os.path.join(self.wav_dir, dosya_adi)
        toplam_ornek = int(ornek_hizi * sure_sn)
        yon = -1.0 if ters_faz_180 else 1.0

        with wave.open(dosya_yolu, "w") as wav_dosya:
            wav_dosya.setnchannels(1)
            wav_dosya.setsampwidth(2)  # 16-bit PCM
            wav_dosya.setframerate(ornek_hizi)

            kareler = bytearray()
            for n in range(toplam_ornek):
                t = n / ornek_hizi
                faz = 2.0 * math.pi * frekans_hz * t

                if dalga_turu == "kare":
                    deger = 1.0 if math.sin(faz) >= 0 else -1.0
                elif dalga_turu == "ucgen":
                    periyot_ici = (t * frekans_hz) % 1.0
                    deger = 4.0 * abs(periyot_ici - 0.5) - 1.0
                else:  # sinus
                    deger = math.sin(faz)

                ornek = int(max(-32767, min(32767, yon * genlik * deger * 32767)))
                kareler.extend(struct.pack("<h", ornek))

            wav_dosya.writeframes(kareler)

        return dosya_yolu

    def seri_porta_komut_gonder(
        self,
        frekans_hz: float,
        dalga_turu: str = "sinus",
        ters_faz_180: bool = False,
        port: Optional[str] = None,
        baudrate: int = 115200,
    ) -> str:
        """ESP32 / Nirvana 3X seri köprüsüne frekans komut satırı gönderir."""
        komut = json.dumps(
            {
                "cmd": "SET_FREQ",
                "freq_hz": frekans_hz,
                "wave": dalga_turu,
                "phase_inv_180": ters_faz_180,
            }
        ) + "\n"

        if not port or serial is None:
            return f"Simüle Komut -> {komut.strip()}"

        try:
            with serial.Serial(port, baudrate=baudrate, timeout=1) as ser:
                ser.write(komut.encode("utf-8"))
            return f"Seri Port ({port}) Gönderildi -> {komut.strip()}"
        except Exception as exc:
            return f"Seri Port Uyarısı ({port}): {exc} | Komut: {komut.strip()}"

    def seans_baslat(
        self,
        frekans_hz: float,
        sure_sn: int = 60,
        dalga_turu: str = "sinus",
        ters_faz_180: bool = False,
        seri_port: Optional[str] = None,
        notlar: str = "Klasör içi frekans seansı",
    ):
        """Arka planda osilasyon titreşim döngüsünü başlatır ve veritabanına işler."""
        self.seans_durdur()
        self._durdur_olayi.clear()

        wav_yolu = self.dalga_uret_ve_kaydet(
            frekans_hz=frekans_hz,
            sure_sn=min(sure_sn, 15),
            dalga_turu=dalga_turu,
            ters_faz_180=ters_faz_180,
        )
        seri_mesaj = self.seri_porta_komut_gonder(
            frekans_hz=frekans_hz,
            dalga_turu=dalga_turu,
            ters_faz_180=ters_faz_180,
            port=seri_port,
        )

        self.aktif_seans.update(
            {
                "calisiyor": True,
                "frekans_hz": float(frekans_hz),
                "dalga_turu": dalga_turu,
                "ters_faz_180": bool(ters_faz_180),
                "sure_sn": int(sure_sn),
                "baslangic": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "seri_port": seri_port or "Sanal/Bağlı Değil",
                "son_durum": f"{frekans_hz} Hz aktif | {seri_mesaj} | Dalga: {wav_yolu}",
            }
        )

        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO seans_kayitlari
            (tarih, frekans_hz, dalga_turu, ters_faz_180, sure_sn, notlar)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                self.aktif_seans["baslangic"],
                float(frekans_hz),
                dalga_turu,
                1 if ters_faz_180 else 0,
                int(sure_sn),
                notlar,
            ),
        )
        conn.commit()
        conn.close()

        def _dongu():
            hedef_bitis = time.time() + int(sure_sn)
            while not self._durdur_olayi.is_set() and time.time() < hedef_bitis:
                kalan = max(0, int(hedef_bitis - time.time()))
                self.aktif_seans["son_durum"] = (
                    f"Osilasyon Aktif: {frekans_hz} Hz ({dalga_turu}) | Kalan: {kalan} sn"
                )
                time.sleep(1)
            self.aktif_seans["calisiyor"] = False
            self.aktif_seans["son_durum"] = f"Seans Tamamlandı ({frekans_hz} Hz)"

        self._thread = threading.Thread(target=_dongu, daemon=True)
        self._thread.start()
        return dict(self.aktif_seans)

    def seans_durdur(self):
        self._durdur_olayi.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        self.aktif_seans["calisiyor"] = False
        self.aktif_seans["son_durum"] = "Seans Durduruldu"
        return dict(self.aktif_seans)


motor = FrekansOsilasyonMotoru()

if FastAPI is not None:
    app = FastAPI(title="Nirvana 3X Frekans Osilasyon Ortamı")

    @app.get("/", response_class=HTMLResponse)
    def panel():
        return """
        <!DOCTYPE html>
        <html lang="tr">
        <head>
          <meta charset="UTF-8" />
          <title>Frekans Osilasyon ve Seans Ortamı</title>
          <style>
            body { font-family: Arial, sans-serif; background:#0f172a; color:#f1f5f9; padding:24px; }
            .kutu { max-width:680px; margin:auto; background:#1e293b; padding:20px; border-radius:12px; }
            label { display:block; margin-top:12px; font-weight:bold; }
            input, select, button { width:100%; padding:10px; margin-top:6px; border-radius:8px; border:none; }
            button { background:#10b981; color:#06281e; font-weight:bold; cursor:pointer; margin-top:16px; }
            button.durdur { background:#ef4444; color:#fff; margin-top:8px; }
            pre { background:#0f172a; padding:12px; border-radius:8px; margin-top:16px; white-space:pre-wrap; }
          </style>
        </head>
        <body>
          <div class="kutu">
            <h2>Frekans Numarası İle Osilasyon &amp; Seans Ortamı</h2>
            <label>Frekans Değeri (Hz)</label>
            <input id="freq" type="number" step="0.1" value="528" />

            <label>Dalga Formu</label>
            <select id="wave">
              <option value="sinus">Sinüs Dalga</option>
              <option value="kare">Kare Dalga (NE555 / DDS)</option>
              <option value="ucgen">Üçgen Dalga</option>
            </select>

            <label>Süre (Saniye)</label>
            <input id="sure" type="number" value="60" />

            <label>Seri Port (Örn: COM3 veya boş bırakın)</label>
            <input id="port" type="text" placeholder="COM3" />

            <label><input id="inv" type="checkbox" style="width:auto;" /> 180° Ters Faz (Sönümleme Modu)</label>

            <button onclick="baslat()">Osilasyon Seansını Başlat</button>
            <button class="durdur" onclick="durdur()">Durdur</button>
            <pre id="durum">Durum bekleniyor...</pre>
          </div>
          <script>
            async function baslat() {
              const res = await fetch("/baslat", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({
                  frekans_hz: parseFloat(document.getElementById("freq").value),
                  dalga_turu: document.getElementById("wave").value,
                  sure_sn: parseInt(document.getElementById("sure").value),
                  seri_port: document.getElementById("port").value || null,
                  ters_faz_180: document.getElementById("inv").checked
                })
              });
              document.getElementById("durum").textContent = JSON.stringify(await res.json(), null, 2);
            }
            async function durdur() {
              const res = await fetch("/durdur", { method: "POST" });
              document.getElementById("durum").textContent = JSON.stringify(await res.json(), null, 2);
            }
          </script>
        </body>
        </html>
        """

    @app.post("/baslat")
    def api_baslat(veri: dict):
        return motor.seans_baslat(
            frekans_hz=veri.get("frekans_hz", 528.0),
            sure_sn=veri.get("sure_sn", 60),
            dalga_turu=veri.get("dalga_turu", "sinus"),
            ters_faz_180=veri.get("ters_faz_180", False),
            seri_port=veri.get("seri_port"),
        )

    @app.post("/durdur")
    def api_durdur():
        return motor.seans_durdur()


if __name__ == "__main__":
    if FastAPI is not None and uvicorn is not None:
        print("Web paneli http://127.0.0.1:8000 adresinde açılıyor...")
        uvicorn.run(app, host="127.0.0.1", port=8000)
    else:
        giris = input("Frekans numarasını girin (Hz, örn: 528): ").strip()
        frekans = float(giris) if giris else 528.0
        sonuc = motor.seans_baslat(frekans_hz=frekans, sure_sn=10)
        print(json.dumps(sonuc, ensure_ascii=False, indent=2))
        time.sleep(3)
        print(json.dumps(motor.seans_durdur(), ensure_ascii=False, indent=2))