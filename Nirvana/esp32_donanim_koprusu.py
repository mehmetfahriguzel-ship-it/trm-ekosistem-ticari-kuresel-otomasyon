"""
ESP32 Donanım Köprüsü — WebSocket + Simülasyon Modu
=====================================================
Gerçek ESP32 donanımı yoksa, simülasyon modunda çalışır.
Gerçek donanım bağlandığında, seri port veya WebSocket üzerinden
ADC/PPG/EEG verilerini okur ve 3 aşamalı protokol komutlarını gönderir.
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass
import json
import time
import threading
import numpy as np
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class DonanimDurumu:
    """Donanımın anlık durumunu tutar."""
    bagli: bool = False
    mod: str = "simulasyon"  # "simulasyon" | "gercek" | "websocket"
    port: str = ""
    son_veri: Dict[str, Any] = field(default_factory=dict)
    son_guncelleme: Optional[datetime] = None
    sinyal_aktif: bool = False
    aktif_faz: str = "beklemede"  # "beklemede" | "faz1_norleme" | "faz1_5_settling" | "faz2_yeniden_yukleme"
    gonderilen_frekans_hz: float = 0.0
    gonderilen_faz_derece: float = 0.0
    gonderilen_genlik: float = 0.0


class ESP32DonanimKoprusu:
    """
    ESP32 ile iletişim kuran köprü sınıfı.
    - Simülasyon modu: Sahte EEG/PPG verisi üretir
    - WebSocket modu: Gerçek ESP32'ye WebSocket üzerinden komut gönderir
    - Seri port modu: pyserial ile UART üzerinden iletişim kurar
    """

    def __init__(self, mod: str = "simulasyon", port: str = "COM3", baud: int = 115200):
        self.durum = DonanimDurumu(mod=mod, port=port)
        self.baud = baud
        self._callback: Optional[Callable] = None
        self._calisiyor = False
        self._thread: Optional[threading.Thread] = None
        self._ws = None  # websocket istemcisi (gerçek modda)
        self._rng = np.random.default_rng()

    # ----------------------------------------------------------
    # BAĞLANTI YÖNETİMİ
    # ----------------------------------------------------------
    def baglan(self) -> Dict[str, Any]:
        """Donanıma bağlanmayı dener."""
        if self.durum.mod == "simulasyon":
            self.durum.bagli = True
            self._calisiyor = True
            self._thread = threading.Thread(target=self._simulasyon_dongusu, daemon=True)
            self._thread.start()
            return {"status": "ok", "mod": "simulasyon", "mesaj": "Simülasyon modu aktif"}

        elif self.durum.mod == "websocket":
            try:
                import websocket
                self._ws = websocket.create_connection(
                    f"ws://{self.durum.port}", timeout=3
                )
                self.durum.bagli = True
                self._calisiyor = True
                self._thread = threading.Thread(target=self._ws_dongusu, daemon=True)
                self._thread.start()
                return {"status": "ok", "mod": "websocket", "mesaj": "ESP32'ye bağlandı"}
            except Exception as e:
                return {"status": "error", "mesaj": f"WebSocket bağlantı hatası: {e}"}

        elif self.durum.mod == "gercek":
            try:
                import serial
                self._ser = serial.Serial(self.durum.port, self.baud, timeout=1)
                self.durum.bagli = True
                self._calisiyor = True
                self._thread = threading.Thread(target=self._ser_dongusu, daemon=True)
                self._thread.start()
                return {"status": "ok", "mod": "gercek", "mesaj": f"Seri port {self.durum.port} açıldı"}
            except Exception as e:
                return {"status": "error", "mesaj": f"Seri port hatası: {e}"}

        return {"status": "error", "mesaj": f"Bilinmeyen mod: {self.durum.mod}"}

    def baglanti_kes(self):
        """Bağlantıyı keser."""
        self._calisiyor = False
        self.durum.bagli = False
        if self._ws:
            try:
                self._ws.close()
            except:
                pass
        if hasattr(self, '_ser') and self._ser:
            try:
                self._ser.close()
            except:
                pass

    # ----------------------------------------------------------
    # VERİ AKIŞ DÖNGÜLERİ
    # ----------------------------------------------------------
    def _simulasyon_dongusu(self):
        """Simülasyon modunda sahte biyo-sinyal üretir."""
        t0 = time.time()
        while self._calisiyor:
            t = time.time() - t0
            # 4 bantlı sahte EEG (Delta, Theta, Alpha, Beta) + gürültü
            delta = 0.3 * np.sin(2 * np.pi * 2.0 * t)
            theta = 0.4 * np.sin(2 * np.pi * 6.5 * t)
            alpha = 0.5 * np.sin(2 * np.pi * 10.0 * t)
            beta = 0.3 * np.sin(2 * np.pi * 20.0 * t)
            gürültü = 0.15 * self._rng.standard_normal()
            deger = float(delta + theta + alpha + beta + gürültü)

            self.durum.son_veri = {
                "zaman": t,
                "mikrovolt": round(deger * 100, 3),  # µV cinsinden
                "bant_gucleri": {
                    "delta": round(abs(delta) * 100, 2),
                    "theta": round(abs(theta) * 100, 2),
                    "alpha": round(abs(alpha) * 100, 2),
                    "beta": round(abs(beta) * 100, 2),
                },
                "kaynak": "simulasyon",
            }
            self.durum.son_guncelleme = datetime.now()
            if self._callback:
                self._callback(self.durum.son_veri)
            time.sleep(0.02)  # 50 Hz örnekleme

    def _ws_dongusu(self):
        """WebSocket modunda ESP32'den veri okur."""
        while self._calisiyor and self._ws:
            try:
                msg = self._ws.recv()
                veri = json.loads(msg)
                self.durum.son_veri = veri
                self.durum.son_guncelleme = datetime.now()
                if self._callback:
                    self._callback(veri)
            except Exception:
                time.sleep(0.1)

    def _ser_dongusu(self):
        """Seri port modunda ESP32'den veri okur."""
        while self._calisiyor and hasattr(self, '_ser'):
            try:
                satir = self._ser.readline().decode('utf-8').strip()
                if satir:
                    veri = json.loads(satir)
                    self.durum.son_veri = veri
                    self.durum.son_guncelleme = datetime.now()
                    if self._callback:
                        self._callback(veri)
            except Exception:
                time.sleep(0.1)

    # ----------------------------------------------------------
    # SİNYAL GÖNDERME (3 Aşamalı Protokol Komutları)
    # ----------------------------------------------------------
    def sinyal_gonder(self,
                      frekans_hz: float,
                      faz_derece: float = 0.0,
                      genlik: float = 1.0,
                      dalga_sekli: str = "sinus",
                      sure_ms: int = 1000,
                      ramp_up_ms: int = 0) -> Dict[str, Any]:
        """
        ESP32'ye sinyal komutu gönderir.
        Simülasyon modunda sadece durumu günceller.
        """
        komut = {
            "cmd": "sinyal",
            "frekans_hz": frekans_hz,
            "faz_derece": faz_derece,
            "genlik": genlik,
            "dalga_sekli": dalga_sekli,
            "sure_ms": sure_ms,
            "ramp_up_ms": ramp_up_ms,
            "timestamp": datetime.now().isoformat(),
        }

        self.durum.sinyal_aktif = True
        self.durum.gonderilen_frekans_hz = frekans_hz
        self.durum.gonderilen_faz_derece = faz_derece
        self.durum.gonderilen_genlik = genlik

        if self.durum.mod == "simulasyon":
            # Simülasyon: komutu logla ve durumu güncelle
            return {"status": "ok", "mod": "simulasyon", "komut": komut}

        elif self.durum.mod == "websocket" and self._ws:
            try:
                self._ws.send(json.dumps(komut))
                return {"status": "ok", "mod": "websocket", "komut": komut}
            except Exception as e:
                return {"status": "error", "mesaj": str(e)}

        elif self.durum.mod == "gercek" and hasattr(self, '_ser'):
            try:
                self._ser.write((json.dumps(komut) + "\n").encode('utf-8'))
                return {"status": "ok", "mod": "gercek", "komut": komut}
            except Exception as e:
                return {"status": "error", "mesaj": str(e)}

        return {"status": "error", "mesaj": "Donanım bağlı değil"}

    def sinyal_durdur(self) -> Dict[str, Any]:
        """Sinyali durdurur."""
        self.durum.sinyal_aktif = False
        self.durum.aktif_faz = "beklemede"
        return self.sinyal_gonder(frekans_hz=0, genlik=0, sure_ms=0)

    # ----------------------------------------------------------
    # 3 AŞAMALI PROTOKOL OTOMASYONU
    # ----------------------------------------------------------
    def uc_asamali_uygula(self,
                          bozuk_frekans: float,
                          saglikli_frekans: float,
                          faz1_sure_ms: int = 20000,
                          faz1_5_sure_ms: int = 3000,
                          faz2_sure_ms: int = 37000,
                          ramp_up_ms: int = 5000) -> Dict[str, Any]:
        """
        3 aşamalı protokolü ESP32'ye sırayla gönderir.
        Her fazın başında ve sonunda durum güncellenir.
        """
        log = []

        # FAZ 1: Nötrleme (180° ters faz)
        self.durum.aktif_faz = "faz1_norleme"
        r1 = self.sinyal_gonder(
            frekans_hz=bozuk_frekans,
            faz_derece=180.0,
            genlik=1.0,
            dalga_sekli="sinus",
            sure_ms=faz1_sure_ms,
        )
        log.append({"faz": "1_norleme", "sonuc": r1})

        # FAZ 1.5: Settling (sıfır noktası)
        time.sleep(faz1_sure_ms / 1000.0)
        self.durum.aktif_faz = "faz1_5_settling"
        r2 = self.sinyal_durdur()
        log.append({"faz": "1_5_settling", "sonuc": r2})
        time.sleep(faz1_5_sure_ms / 1000.0)

        # FAZ 2: Yeniden yükleme (fade-in ile)
        self.durum.aktif_faz = "faz2_yeniden_yukleme"
        r3 = self.sinyal_gonder(
            frekans_hz=saglikli_frekans,
            faz_derece=0.0,
            genlik=1.0,
            dalga_sekli="sinus",
            sure_ms=faz2_sure_ms,
            ramp_up_ms=ramp_up_ms,
        )
        log.append({"faz": "2_yeniden_yukleme", "sonuc": r3})

        return {
            "status": "ok",
            "protokol": "3_asamali_donanim",
            "log": log,
            "toplam_sure_ms": faz1_sure_ms + faz1_5_sure_ms + faz2_sure_ms,
        }

    # ----------------------------------------------------------
    # FAZ KİLİDİ DOĞRULAMA (Gerçek biyo-geribildirim)
    # ----------------------------------------------------------
    def faz_kilidi_dogrula(self, hedef_frekans: float, tolerans: float = 0.01) -> Dict[str, Any]:
        """
        Son 1 saniyelik biyo-sinyali okuyup, hedef frekansla korelasyonu ölçer.
        Simülasyon modunda sahte bir korelasyon döndürür.
        """
        if self.durum.mod == "simulasyon":
            # Simülasyon: rastgele ama hedefe yakın korelasyon
            corr = float(0.75 + 0.2 * self._rng.random())
            return {
                "korelasyon": round(corr, 4),
                "basarili": corr > 0.85,
                "kaynak": "simulasyon",
            }

        # Gerçek modda: son_veri'deki bant güçlerini kullan
        if not self.durum.son_veri:
            return {"korelasyon": 0.0, "basarili": False, "kaynak": "veri_yok"}

        # Basit yaklaşım: hedef frekansa en yakın bandın gücünü kontrol et
        bantlar = self.durum.son_veri.get("bant_gucleri", {})
        if hedef_frekans < 4:
            hedef_bant = "delta"
        elif hedef_frekans < 8:
            hedef_bant = "theta"
        elif hedef_frekans < 13:
            hedef_bant = "alpha"
        else:
            hedef_bant = "beta"

        hedef_guc = bantlar.get(hedef_bant, 0)
        toplam_guc = sum(bantlar.values()) or 1
        oran = hedef_guc / toplam_guc
        basarili = oran > (1.0 - tolerans)

        return {
            "korelasyon": round(oran, 4),
            "basarili": basarili,
            "hedef_bant": hedef_bant,
            "kaynak": "gercek",
        }

    # ----------------------------------------------------------
    # CALLBACK KAYDI (UI'a canlı veri akışı için)
    # ----------------------------------------------------------
    def set_callback(self, fn: Callable):
        """Her yeni veri geldiğinde çağrılacak fonksiyonu kaydeder."""
        self._callback = fn

    def durum_bilgisi(self) -> Dict[str, Any]:
        """Anlık durumu JSON olarak döndürür."""
        return {
            "bagli": self.durum.bagli,
            "mod": self.durum.mod,
            "port": self.durum.port,
            "sinyal_aktif": self.durum.sinyal_aktif,
            "aktif_faz": self.durum.aktif_faz,
            "gonderilen_frekans_hz": self.durum.gonderilen_frekans_hz,
            "gonderilen_faz_derece": self.durum.gonderilen_faz_derece,
            "gonderilen_genlik": self.durum.gonderilen_genlik,
            "son_veri": self.durum.son_veri,
            "son_guncelleme": self.durum.son_guncelleme.isoformat() if self.durum.son_guncelleme else None,
        }


# ----------------------------------------------------------
# TEST
# ----------------------------------------------------------
if __name__ == "__main__":
    kopru = ESP32DonanimKoprusu(mod="simulasyon")
    print("🔌 Bağlanıyor...")
    print(kopru.baglan())
    time.sleep(1)
    print("\n📊 Durum:", kopru.durum_bilgisi())
    print("\n🔬 3 Aşamalı protokol uygulanıyor...")
    sonuc = kopru.uc_asamali_uygula(
        bozuk_frekans=22.5,
        saglikli_frekans=10.0,
        faz1_sure_ms=2000,
        faz1_5_sure_ms=500,
        faz2_sure_ms=3000,
    )
    print(sonuc)
    print("\n🔒 Faz kilidi doğrulaması:", kopru.faz_kilidi_dogrula(10.0))
    kopru.baglanti_kes()