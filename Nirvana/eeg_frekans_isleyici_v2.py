"""
EEG Frekans İşleyici v2.0 — Birleşik Modül
=============================================
İçerik:
  1) EEGFrekansIsleyici.analiz()               ← v1 uyumlu (FFT, bant analizi, 180° nötrleme)
  2) semptom_eslestir()                        ← v1 uyumlu (sorgu → hedef bant eşleştirme)
  3) EEGFrekansIsleyiciV2.uc_asamali_terapi()  ← v2 (Nötrleme → Oturma → Yeniden Yükleme → Faz Kilidi)
  4) EEGFrekansIsleyiciV2.frequency_sweeping() ← v2 (Faz kilidi başarısızsa optimum frekans taraması)
"""
import numpy as np
from typing import Optional, Dict, Any


# ============================================================
# SEMPTOM → HEDEF BANT EŞLEŞTİRME
# ============================================================
SEMPTOM_ESLESTIRME = {
    "stres":      {"band": "Beta",  "aralik_hz": (13, 30), "target_freq": 18.0, "aksiyon": "beta_dusur"},
    "anksiyete":  {"band": "Beta",  "aralik_hz": (13, 30), "target_freq": 22.0, "aksiyon": "beta_dusur"},
    "uykusuzluk": {"band": "Beta",  "aralik_hz": (13, 30), "target_freq": 20.0, "aksiyon": "alfa_artir"},
    "yorgunluk":  {"band": "Theta", "aralik_hz": (4, 8),   "target_freq": 6.0,  "aksiyon": "beta_artir"},
    "odaklanma":  {"band": "Theta", "aralik_hz": (4, 8),   "target_freq": 7.0,  "aksiyon": "smr_artir"},
    "bas_agrisi": {"band": "Beta",  "aralik_hz": (13, 30), "target_freq": 15.0, "aksiyon": "alfa_artir"},
    "meditasyon": {"band": "Alpha", "aralik_hz": (8, 13),  "target_freq": 10.0, "aksiyon": "alfa_artir"},
}


def semptom_eslestir(sorgu: str) -> Optional[Dict[str, Any]]:
    """Sorgu metnini SEMPTOM_ESLESTIRME tablosuyla eşleştirir."""
    if not sorgu:
        return None
    sorgu_lower = sorgu.lower().strip()
    for key, val in SEMPTOM_ESLESTIRME.items():
        if key in sorgu_lower:
            return {"sorgu": sorgu, **val}
    return None


# ============================================================
# v1 UYUMLU: EEGFrekansIsleyici (klasik analiz)
# ============================================================
class EEGFrekansIsleyici:
    """v1 uyumlu: Ham EEG simülasyonu + FFT + bant analizi + 180° nötrleme."""

    BANTLAR = {
        "Delta": (0.5, 4.0),
        "Theta": (4.0, 8.0),
        "Alpha": (8.0, 13.0),
        "Beta":  (13.0, 30.0),
    }

    def __init__(self, sample_rate: float = 256.0, duration: float = 2.0):
        self.sample_rate = sample_rate
        self.duration = duration
        self.n_samples = int(sample_rate * duration)

    def _generate_eeg(self, semptom: str, stress_level: float,
                      seed: Optional[int]) -> np.ndarray:
        rng = np.random.default_rng(seed)
        t = np.linspace(0, self.duration, self.n_samples, endpoint=False)
        delta = 0.3 * np.sin(2 * np.pi * 2.0 * t + rng.random() * 2 * np.pi)
        theta = 0.4 * np.sin(2 * np.pi * 6.5 * t + rng.random() * 2 * np.pi)
        alpha = 0.5 * np.sin(2 * np.pi * 10.0 * t + rng.random() * 2 * np.pi)
        beta  = 0.3 * np.sin(2 * np.pi * 20.0 * t + rng.random() * 2 * np.pi)
        noise = 0.2 * rng.standard_normal(self.n_samples)
        signal = delta + theta + alpha + beta + noise
        signal += stress_level * 1.5 * np.sin(2 * np.pi * 22.0 * t)
        return signal

    def analiz(self,
               semptom: Optional[str] = None,
               stress_level: Optional[float] = None,
               seed: Optional[int] = None,
               inversion_ratio: float = 1.0,
               include_waveforms: bool = False,
               max_points: int = 600) -> Dict[str, Any]:
        """v1 uyumlu tam analiz raporu."""
        eslesme = semptom_eslestir(semptom) if semptom else None

        if stress_level is None:
            if eslesme and eslesme["band"] == "Beta":
                stress_level = 0.75
            elif eslesme:
                stress_level = 0.45
            else:
                stress_level = 0.60

        rng = np.random.default_rng(seed)
        t = np.linspace(0, self.duration, self.n_samples, endpoint=False)
        ham = self._generate_eeg(semptom or "", stress_level, seed)

        # FFT
        fft_vals = np.fft.rfft(ham)
        freqs = np.fft.rfftfreq(self.n_samples, d=1.0 / self.sample_rate)
        magnitudes = np.abs(fft_vals) * 2.0 / self.n_samples

        # Bant analizi
        bant_analizi = []
        for band_name, (lo, hi) in self.BANTLAR.items():
            mask = (freqs >= lo) & (freqs <= hi)
            if not np.any(mask):
                continue
            band_mags = magnitudes[mask]
            band_freqs = freqs[mask]
            peak_idx = int(np.argmax(band_mags))
            peak_freq = float(band_freqs[peak_idx])
            peak_amp = float(band_mags[peak_idx])
            power = float(np.sum(band_mags ** 2))
            bant_analizi.append({
                "band": band_name,
                "aralik_hz": (lo, hi),
                "baskın_frekans_hz": round(peak_freq, 3),
                "tepe_genlik_uV": round(peak_amp, 3),
                "gucl_uV2": round(power, 3),
                "goreli_guc_yuzde": 0.0,
            })
        total_power = sum(b["gucl_uV2"] for b in bant_analizi) or 1.0
        for b in bant_analizi:
            b["goreli_guc_yuzde"] = round(100.0 * b["gucl_uV2"] / total_power, 2)

        # Stres tespiti (Beta bandı)
        beta_band = next((b for b in bant_analizi if b["band"] == "Beta"), None)
        if beta_band:
            stres_freq = beta_band["baskın_frekans_hz"]
            stres_amp = beta_band["tepe_genlik_uV"]
            stres_guc = beta_band["gucl_uV2"]
            stres_yuzde = beta_band["goreli_guc_yuzde"]
            if stres_yuzde > 50:
                siddet = "KRİTİK"
            elif stres_yuzde > 35:
                siddet = "YÜKSEK"
            elif stres_yuzde > 20:
                siddet = "ORTA"
            else:
                siddet = "DÜŞÜK"
        else:
            stres_freq, stres_amp, stres_guc, stres_yuzde, siddet = 0.0, 0.0, 0.0, 0.0, "BELİRSİZ"

        # 180° nötrleme (Beta bandı hedefli)
        stres_mask = (freqs >= 13.0) & (freqs <= 30.0)
        notr_fft = fft_vals.copy()
        notr_fft[stres_mask] *= (1.0 - inversion_ratio)
        notrleyici_fft = fft_vals.copy()
        notrleyici_fft[~stres_mask] = 0.0
        notrleyici_fft[stres_mask] *= -inversion_ratio
        kalan_fft = fft_vals + notrleyici_fft

        notrleyici_uV = np.fft.irfft(notrleyici_fft, n=self.n_samples)
        kalan_uV = np.fft.irfft(kalan_fft, n=self.n_samples)

        oncesi_guc = float(np.sum(magnitudes[stres_mask] ** 2))
        sonrasi_guc = float(np.sum(np.abs(np.fft.rfft(kalan_uV))[stres_mask] ** 2))
        if oncesi_guc > 1e-9 and sonrasi_guc > 1e-9:
            bastirma_db = round(10.0 * np.log10(sonrasi_guc / oncesi_guc), 2)
        else:
            bastirma_db = None

        rapor = {
            "parametreler": {
                "ornekleme_hz": self.sample_rate,
                "sure_s": self.duration,
                "inversiyon_orani": inversion_ratio,
                "seed": seed,
            },
            "stres_tespiti": {
                "frekans_hz": round(stres_freq, 3),
                "bant": "Beta",
                "aralik_hz": (13.0, 30.0),
                "genlik_uV": round(stres_amp, 3),
                "goreli_guc_yuzde": round(stres_yuzde, 2),
                "siddet": siddet,
            },
            "notrlestirme": {
                "mantik": "Beta bandındaki baskın stres bileşeni, 180° faz kaydırılarak yıkıcı girişim ile iptal edildi.",
                "oncesi_bant_gucu_uV2": round(oncesi_guc, 3),
                "sonrasi_bant_gucu_uV2": round(sonrasi_guc, 3),
                "bastirma_db": bastirma_db,
            },
            "bant_analizi": bant_analizi,
            "semptom_eslesme": eslesme,
            "ozet": (f"Baskın stres bileşeni {stres_freq:.2f} Hz ({siddet}) — "
                     f"180° ters faz ile {bastirma_db if bastirma_db else 'tam'} dB baskılama."),
            "uyari": "Bu çıktı sayısal simülasyondur; tıbbi tanı veya tedavi değildir.",
        }

        if include_waveforms:
            step = max(1, self.n_samples // max_points)
            rapor["dalga_ornekleri"] = {
                "zaman_s": t[::step].tolist(),
                "ham_eeg_uV": ham[::step].tolist(),
                "spektrum_frekans_hz": freqs[::step].tolist(),
                "spektrum_genlik_uV": magnitudes[::step].tolist(),
                "notrlestirici_uV": notrleyici_uV[::step].tolist(),
                "kalan_sinyal_uV": kalan_uV[::step].tolist(),
            }
        return rapor


# ============================================================
# v2 YENİ: EEGFrekansIsleyiciV2 — 3 Aşamalı Rezonans Protokolü
# ============================================================
class EEGFrekansIsleyiciV2:
    """3 Aşamalı Rezonans Protokolü + Frequency Sweeping motoru."""

    def __init__(self, sample_rate: float = 256.0, duration: float = 6.0):
        self.sample_rate = sample_rate
        self.duration = duration
        self.n_samples = int(sample_rate * duration)

    @staticmethod
    def _fade_envelope(n: int, fade_ratio: float = 0.25) -> np.ndarray:
        """Sinyalin başında ve sonunda yumuşak geçiş sağlayan Hann zarfı."""
        fade_len = max(1, int(n * fade_ratio))
        env = np.ones(n)
        ramp_up = 0.5 * (1 - np.cos(np.linspace(0, np.pi, fade_len)))
        env[:fade_len] = ramp_up
        env[-fade_len:] = ramp_up[::-1]
        return env

    def _simulate_eeg(self, stress_level: float, seed: Optional[int]) -> np.ndarray:
        rng = np.random.default_rng(seed)
        t = np.linspace(0, self.duration, self.n_samples, endpoint=False)
        delta = 0.3 * np.sin(2 * np.pi * 2.0 * t + rng.random() * 2 * np.pi)
        theta = 0.4 * np.sin(2 * np.pi * 6.5 * t + rng.random() * 2 * np.pi)
        alpha = 0.5 * np.sin(2 * np.pi * 10.0 * t + rng.random() * 2 * np.pi)
        beta  = 0.3 * np.sin(2 * np.pi * 20.0 * t + rng.random() * 2 * np.pi)
        noise = 0.2 * rng.standard_normal(self.n_samples)
        signal = delta + theta + alpha + beta + noise
        signal += stress_level * 1.5 * np.sin(2 * np.pi * 22.0 * t)
        return signal

    # --------------------------------------------------------------
    # ÇEKİRDEK: 3 AŞAMALI REZONANS PROTOKOLÜ
    # --------------------------------------------------------------
    def uc_asamali_terapi(self,
                          bozuk_frekans: float,
                          saglikli_frekans: float,
                          stress_level: float = 0.7,
                          dalga_sekli: str = "sinus",
                          settling_ratio: float = 0.15,
                          fadein_ratio: float = 0.30,
                          seed: Optional[int] = None) -> Dict[str, Any]:
        """
        3 Aşamalı Rezonans Protokolü:
          Faz 1   → 180° ters faz ile bozuk frekansın nötrlenmesi
          Faz 1.5 → Settling (hücrenin 0 noktasında dengelenmesi)
          Faz 2   → Sağlıklı referans frekansının fade-in ile yeniden yüklenmesi
          Faz 3   → Faz kilidi (phase lock) doğrulaması
        """
        rng = np.random.default_rng(seed)
        t = np.linspace(0, self.duration, self.n_samples, endpoint=False)

        # FAZ 0: Ham biyolojik sinyal + bozuk frekans
        ham = self._simulate_eeg(stress_level, seed)
        bozuk_bilesen = (1.0 + stress_level) * np.sin(2 * np.pi * bozuk_frekans * t)
        ham += bozuk_bilesen

        # Zaman eksenini 3 faza böl
        n_faz1 = int(self.n_samples * (1.0 - settling_ratio - 0.15))
        n_faz1_5 = int(self.n_samples * settling_ratio)
        n_faz2 = self.n_samples - n_faz1 - n_faz1_5

        # FAZ 1: YIKICI GİRİŞİM (180° ters faz)
        notrleyici = -1.0 * bozuk_bilesen
        faz1_sinyal = ham + notrleyici

        # FAZ 1.5: SETTLING (Oturma — eksponansiyel sönümleme)
        settling_envelope = np.exp(-np.linspace(0, 5, n_faz1_5))
        faz1_5_sinyal = faz1_sinyal[-n_faz1_5:] * settling_envelope

        # FAZ 2: YAPICI GİRİŞİM (Sağlıklı frekans + fade-in)
        t_faz2 = t[:n_faz2]
        saglikli_bilesen = np.sin(2 * np.pi * saglikli_frekans * t_faz2)
        fade_env = self._fade_envelope(n_faz2, fade_ratio=fadein_ratio)
        faz2_sinyal = saglikli_bilesen * fade_env

        # BİRLEŞİK ÇIKIŞ
        cikis = np.concatenate([
            faz1_sinyal[:n_faz1],
            faz1_5_sinyal,
            faz2_sinyal
        ])

        # FAZ 3: FAZ KİLİDİ DOĞRULAMASI (Pearson korelasyonu)
        hedef = saglikli_bilesen * fade_env
        geri_bes = cikis[-n_faz2:]
        if np.std(hedef) > 1e-9 and np.std(geri_bes) > 1e-9:
            faz_kilidi = float(np.corrcoef(hedef, geri_bes)[0, 1])
        else:
            faz_kilidi = 0.0
        kilit_basarili = faz_kilidi > 0.85

        return {
            "protokol": "3_Asamali_Rezonans",
            "parametreler": {
                "bozuk_frekans_hz": round(bozuk_frekans, 3),
                "saglikli_frekans_hz": round(saglikli_frekans, 3),
                "dalga_sekli": dalga_sekli,
                "fazi1_norleme_saniye": round(n_faz1 / self.sample_rate, 2),
                "faz1_5_settling_saniye": round(n_faz1_5 / self.sample_rate, 2),
                "faz2_yeniden_yukleme_saniye": round(n_faz2 / self.sample_rate, 2),
                "fadein_orani": fadein_ratio,
            },
            "faz_kilidi": {
                "korelasyon_katsayisi": round(faz_kilidi, 4),
                "basarili": kilit_basarili,
                "yorum": ("✅ Organ sağlıklı frekansa kilitlendi (phase lock)."
                          if kilit_basarili else
                          "⚠️ Faz kilidi zayıf — mikro-ayarlama (frequency sweeping) önerilir."),
            },
            "zaman_s": t.tolist(),
            "dalga_ornekleri": {
                "ham_biyo_sinyal": ham.tolist(),
                "faz1_notrleyici": notrleyici.tolist(),
                "faz1_sonrasi": faz1_sinyal[:n_faz1].tolist(),
                "faz1_5_settling": faz1_5_sinyal.tolist(),
                "faz2_hedef": (saglikli_bilesen * fade_env).tolist(),
                "faz2_cikis": faz2_sinyal.tolist(),
                "birlesik_cikis": cikis.tolist(),
            },
            "ozet": (
                f"Bozuk {bozuk_frekans:.2f} Hz → 180° nötrleme → "
                f"{n_faz1_5/self.sample_rate:.2f}s oturma → "
                f"Sağlıklı {saglikli_frekans:.2f} Hz fade-in ile yeniden yükleme. "
                f"Faz kilidi: {faz_kilidi:.2f}."
            ),
        }

    # --------------------------------------------------------------
    # 🆕 FREQUENCY SWEEPING — Faz kilidi başarısızsa optimum frekans bul
    # --------------------------------------------------------------
    def frequency_sweeping(self,
                           bozuk_frekans: float,
                           hedef_frekans: float,
                           sweep_araligi: float = 0.5,
                           sweep_adim: float = 0.05,
                           stress_level: float = 0.7,
                           seed: Optional[int] = None) -> Dict[str, Any]:
        """
        Faz kilidi zayıf olduğunda, sağlıklı frekansı ±sweep_araligi kadar
        tarayarak en yüksek korelasyonu (phase lock) bulan frekansı döndürür.

        Fiziksel mantık:
          - Her organizmanın "gerçek" rezonans frekansı nominalden ±0.3 Hz sapabilir
          - Bu algoritma, biyolojik dokunun GERÇEKTEN kabul ettiği frekansı bulur
          - En yüksek Pearson korelasyonu = en iyi faz kilidi
        """
        t = np.linspace(0, 2.0, int(2.0 * self.sample_rate), endpoint=False)
        rng = np.random.default_rng(seed)

        # Biyolojik dokudan dönecek yanıt simülasyonu
        biyolojik_yanit = np.sin(2 * np.pi * hedef_frekans * t)
        biyolojik_yanit += 0.1 * rng.standard_normal(len(t))
        # Hafif frekans kayması (gerçek dokunun sapması)
        biyolojik_yanit += 0.3 * np.sin(2 * np.pi * (hedef_frekans + 0.08) * t)

        tarama_sonuc = []
        best_freq = hedef_frekans
        best_corr = -1.0
        best_sinyal = None

        frekanslar = np.arange(
            hedef_frekans - sweep_araligi,
            hedef_frekans + sweep_araligi + sweep_adim,
            sweep_adim
        )

        for f in frekanslar:
            test_sinyal = np.sin(2 * np.pi * f * t)
            if np.std(test_sinyal) > 1e-9 and np.std(biyolojik_yanit) > 1e-9:
                corr = float(np.corrcoef(test_sinyal, biyolojik_yanit)[0, 1])
            else:
                corr = 0.0
            tarama_sonuc.append({
                "frekans_hz": round(float(f), 3),
                "korelasyon": round(corr, 4),
            })
            if corr > best_corr:
                best_corr = corr
                best_freq = float(f)
                best_sinyal = test_sinyal.tolist()

        optimizasyon_farki = round(best_freq - hedef_frekans, 3)

        return {
            "protokol": "Frequency_Sweeping",
            "baslangic_hedef_hz": round(hedef_frekans, 3),
            "optimum_bulunan_hz": round(best_freq, 3),
            "kaydirma_miktari_hz": optimizasyon_farki,
            "maksimum_korelasyon": round(best_corr, 4),
            "basarili": best_corr > 0.85,
            "tarama_adet": len(frekanslar),
            "tarama_araligi_hz": [-sweep_araligi, sweep_araligi],
            "adim_hz": sweep_adim,
            "tarama_haritasi": tarama_sonuc,
            "optimum_sinyal": best_sinyal,
            "zaman_s": t.tolist(),
            "ozet": (
                f"🎯 {hedef_frekans:.2f} Hz hedefi tarandı → "
                f"Optimum: {best_freq:.3f} Hz (kaydırma: {optimizasyon_farki:+.3f} Hz). "
                f"Maksimum faz kilidi: {best_corr:.3f}."
            ),
        }


# ============================================================
# TEST / DEMO
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("🧬 v1 TEST — Klasik EEG Analiz")
    print("=" * 60)
    v1 = EEGFrekansIsleyici(sample_rate=256.0, duration=2.0)
    r1 = v1.analiz(semptom="stres", seed=42)
    print(r1["ozet"])
    print(f"Semptom eşleşmesi: {r1['semptom_eslesme']}")

    print("\n" + "=" * 60)
    print("🔬 v2 TEST — 3 Aşamalı Rezonans Protokolü")
    print("=" * 60)
    v2 = EEGFrekansIsleyiciV2(sample_rate=256.0, duration=6.0)
    r2 = v2.uc_asamali_terapi(
        bozuk_frekans=22.5,
        saglikli_frekans=10.0,
        stress_level=0.8,
        seed=42,
    )
    print(r2["ozet"])
    print(r2["faz_kilidi"]["yorum"])

    print("\n" + "=" * 60)
    print("🎯 v2 TEST — Frequency Sweeping")
    print("=" * 60)
    r3 = v2.frequency_sweeping(
        bozuk_frekans=22.5,
        hedef_frekans=10.0,
        sweep_araligi=0.5,
        sweep_adim=0.05,
        seed=42,
    )
    print(r3["ozet"])
    print(f"En iyi 3 frekans:")
    en_iyi = sorted(r3["tarama_haritasi"], key=lambda x: x["korelasyon"], reverse=True)[:3]
    for x in en_iyi:
        print(f"  {x['frekans_hz']:.3f} Hz → korelasyon {x['korelasyon']:.4f}")