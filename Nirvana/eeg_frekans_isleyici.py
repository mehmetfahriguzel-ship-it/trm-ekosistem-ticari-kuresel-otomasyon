"""
eeg_frekans_isleyici.py — EEG Beyin Dalgası Simülasyonu, Sinyal Ayrıştırma ve
180° Ters Faz (İnversion) Nötrleme Modülü
=========================================================================
Bu modül üç işi zincirler:

  1. generate_eeg_signal()  → kafa derisinden (scalp) alınan simüle ham EEG
     Delta / Theta / Alpha / Beta bileşenleri + gürültü + 50 Hz şebeke girintisi.
  2. separate_bands()       → sinyali FFT bant-maskesi (veya scipy Butterworth
     band-pass) ile fiziksel bantlarına ayırır; analyze_bands() güç tablosunu verir.
  3. detect_stress_frequency() + invert_frequency_signal() → 12-30 Hz (Beta/stres)
     bandındaki en yüksek genlikli bileşeni bulur, -1 ile çarparak (180° faz
     kaydırma) yıkıcı girişim üreten nötrleme sinyalini üretir.

Bant sınırları bu projede şu şekilde sabitlendi (kullanıcı spesifikasyonu):
  Theta 4-8 Hz, Alpha 8-12 Hz, Beta/Stres 12-30 Hz.
Not: eeg_neuro_feedback.py Alpha'yı 8-13 Hz alır; bu modül 8-12 Hz kullanır,
ikisini karıştırmamak için sınırlar burada tek kaynak olarak tutulur.

UYARI: Üretilen sinyaller SAYISAL SİMÜLASYONDUR. Tıbbi ölçüm, teşhis veya
tedavi yerine geçmez; cihaz çıktısı eğitim/simülasyon amaçlıdır.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field

import numpy as np

# Türkçe karakterlerin Windows konsol kod sayfasında çökmemesi için UTF-8'e geç.
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass

# ------------------------------------------------------------------ sabitler

#: Hz cinsinden EEG bant aralıkları (bu modülün tek kaynak tanımı).
EEG_BANDS = {
    "Delta": (0.5, 4.0),
    "Theta": (4.0, 8.0),
    "Alpha": (8.0, 12.0),
    "Beta": (12.0, 30.0),
}

#: Stres/olumsuz bileşenin arandığı bant.
STRESS_BAND = "Beta"

#: Simülasyonun varsayılan bant genlikleri (µV). stres_level arttıkça Beta büyür.
DEFAULT_BAND_AMPLITUDES = {
    "Delta": 18.0,
    "Theta": 32.0,
    "Alpha": 55.0,
    "Beta": 22.0,
}

#: Semptom/istek anahtar kelimeleri -> hedef bant ve referans frekans (Hz).
#: Değerler proje literatüründen atanmış simülasyon referanslarıdır, klinik ölçüm değildir.
SEMPTOM_ESLESTIRME = {
    "stres": {"band": "Beta", "target_freq": 20.0, "aksiyon": "nötrleme"},
    "stress": {"band": "Beta", "target_freq": 20.0, "aksiyon": "nötrleme"},
    "anksiyete": {"band": "Beta", "target_freq": 22.0, "aksiyon": "nötrleme"},
    "kayg": {"band": "Beta", "target_freq": 22.0, "aksiyon": "nötrleme"},
    "kinik": {"band": "Beta", "target_freq": 18.0, "aksiyon": "nötrleme"},
    "asiri uyarilma": {"band": "Beta", "target_freq": 25.0, "aksiyon": "nötrleme"},
    "uyku": {"band": "Delta", "target_freq": 2.0, "aksiyon": "guclendirme"},
    "uykusuzluk": {"band": "Theta", "target_freq": 6.0, "aksiyon": "guclendirme"},
    "insomnia": {"band": "Theta", "target_freq": 6.0, "aksiyon": "guclendirme"},
    "odak": {"band": "Alpha", "target_freq": 10.0, "aksiyon": "guclendirme"},
    "dikkat": {"band": "Alpha", "target_freq": 10.0, "aksiyon": "guclendirme"},
    "yorgunluk": {"band": "Theta", "target_freq": 7.0, "aksiyon": "guclendirme"},
    "bas agrisi": {"band": "Beta", "target_freq": 16.0, "aksiyon": "nötrleme"},
    "panik": {"band": "Beta", "target_freq": 24.0, "aksiyon": "nötrleme"},
    "meditasyon": {"band": "Alpha", "target_freq": 10.0, "aksiyon": "guclendirme"},
    "sakinlesme": {"band": "Alpha", "target_freq": 10.0, "aksiyon": "guclendirme"},
}

_STRESS_SEVERITY_LABELS = ("NORMAL", "ORTA", "YUKSEK")

#: Türkçe harfleri ASCII'ye katlar; semptom eşleştirmesi yazım varyantından etkilenmez.
_TR_FOLD = str.maketrans({
    "ç": "c", "Ğ": "g", "ğ": "g", "ı": "i", "İ": "i", "ö": "o", "Ö": "o",
    "ş": "s", "Ş": "s", "ü": "u", "Ü": "u", "â": "a", "î": "i", "û": "u",
})


def fold_tr(text):
    """Metni küçük harfli ASCII'ye çevirir (arama/eşleşme için)."""
    return str(text or "").translate(_TR_FOLD).lower()


# ------------------------------------------------------------- 1) sinyal üretimi

def generate_eeg_signal(duration=2.0, sample_rate=256.0, band_amplitudes=None,
                        stress_level=0.0, noise_level=0.6, line_hum_hz=50.0,
                        line_hum_amplitude=1.5, seed=None):
    """Kafa derisi EEG'sini simüle eden ham sinyal üretir.

    Args:
        duration (float): saniye
        sample_rate (float): Hz; Nyquist nedeniyle 2*kendi en yuksek banttan büyük olmalı
        band_amplitudes (dict): bant -> genlik (µV); None ise DEFAULT_BAND_AMPLITUDES
        stress_level (float): 0.0-1.0. Beta genliğini büyütüp Alpha'yı baskılar,
                              yani "stresli beyin" senaryosunu taklit eder.
        noise_level (float): 0.0-1.0; bant dışı geniş bant gürültü şiddeti
        line_hum_hz (float): şebeke girintisi frekansı (0 -> kapalı)
        line_hum_amplitude (float): şebeke girintisi genliği (µV)
        seed (int): tekrarlanabilirlik için

    Returns:
        (t, signal): zaman ekseni (s) ve ham sinyal (µV), numpy array
    """
    if duration <= 0 or sample_rate <= 0:
        raise ValueError("duration ve sample_rate pozitif olmalı")
    if sample_rate < 2 * EEG_BANDS[STRESS_BAND][1]:
        raise ValueError(
            "sample_rate en az {:.0f} Hz olmalı (Nyquist: {} bandı)".format(
                2 * EEG_BANDS[STRESS_BAND][1], STRESS_BAND)
        )

    rng = np.random.default_rng(seed)
    amplitudes = dict(DEFAULT_BAND_AMPLITUDES)
    if band_amplitudes:
        amplitudes.update(band_amplitudes)

    stress = float(np.clip(stress_level, 0.0, 1.0))
    # Stres senaryosu: Beta şişer, Alpha geriler (klinik gözlemin simülasyon karşılığı).
    amplitudes["Beta"] *= 1.0 + 2.5 * stress
    amplitudes["Alpha"] *= 1.0 - 0.45 * stress

    n_samples = int(round(duration * sample_rate))
    t = np.arange(n_samples) / sample_rate
    signal = np.zeros(n_samples, dtype=np.float64)

    for band, (low, high) in EEG_BANDS.items():
        amplitude = amplitudes.get(band, 0.0)
        if amplitude <= 0:
            continue
        # Her bant, aralık içinde 2-3 tepe frekansla temsil edilir (tek sinüs değil),
        # böylece FFT spektrumu gerçekçi ve ayrıştırılabilir olur.
        peak_count = 2 if band == "Delta" else 3
        peaks = rng.uniform(low, high, peak_count)
        for peak, weight in zip(peaks, rng.uniform(0.5, 1.0, peak_count)):
            # Bant içi dalgalanma (freq modulation) için yavaş genlik zarfı.
            envelope = 1.0 + 0.25 * np.sin(2 * np.pi * rng.uniform(0.2, 1.5) * t + rng.uniform(0, 6.28))
            signal += amplitude * weight * envelope * np.sin(2 * np.pi * peak * t + rng.uniform(0, 6.28))

    if noise_level > 0:
        # Pembemsi gürültü: 1/sqrt(f) ölçeği DC'de patladığı için DC kasıtlı 0 bırakılır
        # (gerçek EEG AC-kupledir, sürekli bileşen taşımaz).
        white = rng.standard_normal(n_samples)
        noise_freqs = np.fft.rfftfreq(n_samples, d=1.0 / sample_rate)
        scale = np.zeros_like(noise_freqs)
        scale[1:] = 1.0 / np.sqrt(noise_freqs[1:])
        pink = np.fft.irfft(np.fft.rfft(white) * scale, n_samples)
        std = float(np.std(pink)) or 1.0
        signal += noise_level * 12.0 * pink / std

    if line_hum_hz > 0 and line_hum_amplitude > 0:
        signal += line_hum_amplitude * np.sin(2 * np.pi * line_hum_hz * t)

    return t, signal


# --------------------------------------------------------- 2) ayrıştırma / analiz

def fft_spectrum(signal, sample_rate):
    """Tek taraflı (one-sided) genlik spektrumu döndürür: (frekanslar, genlikler)."""
    signal = np.asarray(signal, dtype=np.float64)
    n = signal.size
    magnitudes = np.abs(np.fft.rfft(signal)) * 2.0 / n
    frequencies = np.fft.rfftfreq(n, d=1.0 / sample_rate)
    return frequencies, magnitudes


def _mask_band(frequencies, low, high):
    return (frequencies >= low) & (frequencies <= high)


def separate_bands(signal, sample_rate, bands=None):
    """Sinyali FFT bant-maskesi ile fiziksel bantlarına ayırır.

    Returns:
        dict: bant adı -> o bandın zaman alanı bileşeni (numpy array)
    """
    signal = np.asarray(signal, dtype=np.float64)
    frequencies = np.fft.rfftfreq(signal.size, d=1.0 / sample_rate)
    spectrum = np.fft.rfft(signal)
    components = {}
    for band, (low, high) in (bands or EEG_BANDS).items():
        masked = np.where(_mask_band(frequencies, low, high), spectrum, 0.0)
        components[band] = np.fft.irfft(masked, n=signal.size)
    return components


def bandpass_butterworth(signal, sample_rate, low, high, order=4):
    """scipy varsa zero-phase (filtfilt) Butterworth band-pass; yoksa FFT maskesi."""
    try:
        from scipy.signal import butter, sosfiltfilt
    except ImportError:
        return separate_bands(signal, sample_rate, {"b": (low, high)})["b"]
    sos = butter(order, [low, high], btype="bandpass", fs=sample_rate, output="sos")
    # İlk/son örneklerdeki kenar etkisini azaltmak için kenarları uzatıyoruz.
    pad = min(len(signal) // 2, int(sample_rate))
    return sosfiltfilt(sos, signal, padlen=min(pad, len(signal) - 1))


def band_power(signal, sample_rate, low, high):
    """Bant içi ortalama güç (µV^2 cinsinden, spektral entegral)."""
    frequencies, magnitudes = fft_spectrum(signal, sample_rate)
    return float(np.sum(magnitudes[_mask_band(frequencies, low, high)] ** 2))


def analyze_bands(signal, sample_rate, bands=None):
    """Her bant için baskın frekans, genlik ve toplam güç tablosu üretir."""
    signal = np.asarray(signal, dtype=np.float64)
    bands = bands or EEG_BANDS
    frequencies, magnitudes = fft_spectrum(signal, sample_rate)
    total_power = sum(band_power(signal, sample_rate, *limits) for limits in bands.values()) or 1.0

    report = []
    for band, (low, high) in bands.items():
        window = _mask_band(frequencies, low, high)
        if not window.any():
            continue
        window_freqs = frequencies[window]
        window_mags = magnitudes[window]
        peak_index = int(np.argmax(window_mags))
        power = band_power(signal, sample_rate, low, high)
        report.append({
            "band": band,
            "aralik_hz": [low, high],
            "baskın_frekans_hz": round(float(window_freqs[peak_index]), 2),
            "tepe_genlik_uV": round(float(window_mags[peak_index]), 2),
            "gucl_uV2": round(power, 3),
            "goreli_guc_yuzde": round(100.0 * power / total_power, 2),
        })
    return report


def detect_stress_frequency(signal, sample_rate, stress_band=STRESS_BAND):
    """Stres/olumsuz banttaki (Beta 12-30 Hz) en yüksek genlikli bileşeni bulur.

    Returns:
        dict: frequency_hz, amplitude_uV, relative_power, severity, component (array)
    """
    low, high = EEG_BANDS[stress_band]
    components = separate_bands(signal, sample_rate, {stress_band: (low, high)})
    component = components[stress_band]

    frequencies, magnitudes = fft_spectrum(component, sample_rate)
    window = _mask_band(frequencies, low + 0.5, high)  # kenar taşmasını ele
    if not window.any():
        raise ValueError("Stres bandı için geçerli frekans penceresi yok")

    peak = int(np.argmax(magnitudes[window]))
    frequency_hz = float(frequencies[window][peak])
    amplitude_uv = float(magnitudes[window][peak])

    all_bands = analyze_bands(signal, sample_rate)
    relative = next((b["goreli_guc_yuzde"] for b in all_bands if b["band"] == stress_band), 0.0)
    severity_index = 2 if relative >= 35.0 else (1 if relative >= 25.0 else 0)

    return {
        "bant": stress_band,
        "aralik_hz": [low, high],
        "frekans_hz": round(frequency_hz, 2),
        "genlik_uV": round(amplitude_uv, 2),
        "goreli_guc_yuzde": relative,
        "siddet": _STRESS_SEVERITY_LABELS[severity_index],
        "bileşen": component,
    }


# ------------------------------------------------------ 3) ters faz / nötrleme

def invert_frequency_signal(signal):
    """Sinyali 180° faz kaydırır: -1 ile çarpmak, fazı tam olarak π kaydırır.

    Aynı genlik ve frekansta bu sinyal orijinaliyle toplandığında yıkıcı girişim
    (destructive interference) oluşur ve bileşen sıfıra yaklaşır.
    """
    return -np.asarray(signal, dtype=np.float64)


def build_neutralization(signal, sample_rate, inversion_ratio=1.0, stress_band=STRESS_BAND):
    """Stres bileşenini tespit edip ters fazlı nötrleme sinyalini üretir.

    Args:
        inversion_ratio (float): 0.0-1.0; nötrleme şiddeti (1.0 = tam 180° iptal)

    Returns:
        dict: stress (bilgi), neutralizer, residual, önce/sonra güç ve bastırma dB
    """
    signal = np.asarray(signal, dtype=np.float64)
    stress = detect_stress_frequency(signal, sample_rate, stress_band)
    component = stress["bileşen"]

    neutralizer = inversion_ratio * invert_frequency_signal(component)
    residual = signal + neutralizer

    low, high = EEG_BANDS[stress_band]
    before = band_power(signal, sample_rate, low, high)
    after = band_power(residual, sample_rate, low, high)
    # Tam iptalde after ~1e-25'e iner; orada dB sayısal gürültü olur, None ile işaretlenir.
    if before > 0 and after > before * 1e-10:
        suppression_db = round(float(20.0 * np.log10(after / before)), 2)
    else:
        suppression_db = None

    return {
        "stres": {k: v for k, v in stress.items() if k != "bileşen"},
        "inversiyon_orani": float(inversion_ratio),
        "not": "neutralizer = -1 * stres_bileseni (180° faz); residual = ham + neutralizer",
        "neutralizer": neutralizer,
        "residual": residual,
        "oncesi_bant_gucu_uV2": round(before, 3),
        "sonrasi_bant_gucu_uV2": round(after, 3),
        "bastirma_db": suppression_db,
    }


def semptom_eslestir(text):
    """Serbest Türkçe/İngilizce semptom metnini hedef bant + referans frekansa eşler.

    ASCII'ye katlayarak (ç->c, ş->s ...) yazım varyantlarına duyarsız hale gelir.
    """
    folded = fold_tr(text)
    # En uzun anahtar önce denenir: "uykusuzluk", "uyku"'nun içini doldurur.
    for keyword in sorted(SEMPTOM_ESLESTIRME, key=len, reverse=True):
        if fold_tr(keyword) in folded:
            return dict(SEMPTOM_ESLESTIRME[keyword], eslesen=keyword, sorgu=str(text))
    return {"band": STRESS_BAND, "target_freq": 20.0, "aksiyon": "nötrleme",
            "eslesen": None, "sorgu": str(text), "uyari": "anahtar kelime bulunamadi, varsayilan stres bandi kullanildi"}


def downsample(array, max_points=800):
    """Grafik/API için eşit aralıklı örnekle (numpy -> Python float listesi)."""
    array = np.asarray(array, dtype=np.float64)
    if array.size <= max_points:
        return [round(float(v), 4) for v in array]
    step = int(np.ceil(array.size / max_points))
    return [round(float(v), 4) for v in array[::step]]


# ------------------------------------------------------------------ sınıf sarmalı

@dataclass
class EEGFrekansIsleyici:
    """Ajanların/dashboard'un tek noktadan kullandığı iş akışı sarmalayıcısı.

    Numpy dizileri JSON'a giremeyeceği için analiz() yalnızca JSON-a güvenli veri
    döndürür; dalga formları gerekiyorsa 'dalga_ornegi' altında indirgenmiş haliyle verilir.
    """

    sample_rate: float = 256.0
    duration: float = 2.0
    last_report: dict = field(default_factory=dict, repr=False)

    def analiz(self, semptom=None, stress_level=None, seed=None, inversion_ratio=1.0,
               include_waveforms=True, max_points=600):
        """Uçtan uca akış: semptom -> simülasyon -> ayrıştırma -> nötrleme -> rapor."""
        match = semptom_eslestir(semptom) if semptom else None
        if stress_level is None:
            # Eşleşen semptom aksiyonu stres seviyesini belirler: nötrleme -> yüksek Beta.
            stress_level = 0.75 if (match and match["aksiyon"] == "nötrleme") else 0.25

        t, raw = generate_eeg_signal(duration=self.duration, sample_rate=self.sample_rate,
                                     stress_level=stress_level, seed=seed)
        bands = analyze_bands(raw, self.sample_rate)
        neutral = build_neutralization(raw, self.sample_rate, inversion_ratio=inversion_ratio)

        report = {
            "status": "success",
            "parametreler": {
                "ornekleme_hz": self.sample_rate,
                "sure_sn": self.duration,
                "stres_seviyesi": round(float(stress_level), 2),
                "inversiyon_orani": float(inversion_ratio),
                "tohum": seed,
            },
            "semptom_eslesme": match,
            "bant_analizi": bands,
            "stres_tespiti": neutral["stres"],
            "notrlestirme": {
                "oncesi_bant_gucu_uV2": neutral["oncesi_bant_gucu_uV2"],
                "sonrasi_bant_gucu_uV2": neutral["sonrasi_bant_gucu_uV2"],
                "bastirma_db": neutral["bastirma_db"],
                "mantik": neutral["not"],
            },
            "ozet": (
                "Tespit edilen stres frekansı {:.2f} Hz ({}) -> ters faz nötrleme ile "
                "bant gücü {} -> {} uV^2 ({})".format(
                    neutral["stres"]["frekans_hz"], neutral["stres"]["siddet"],
                    neutral["oncesi_bant_gucu_uV2"], neutral["sonrasi_bant_gucu_uV2"],
                    "{} dB".format(neutral["bastirma_db"]) if neutral["bastirma_db"] is not None else "tam iptal",
                )
            ),
            "uyari": "Sayisal simülasyon verisidir; tibbi ölçum/tedavi degildir.",
        }

        if include_waveforms:
            frequencies, magnitudes = fft_spectrum(raw, self.sample_rate)
            window = (frequencies >= 0.5) & (frequencies <= 40.0)
            report["dalga_ornekleri"] = {
                "zaman_s": downsample(t, max_points),
                "ham_eeg_uV": downsample(raw, max_points),
                "notrlestirici_uV": downsample(neutral["neutralizer"], max_points),
                "kalan_sinyal_uV": downsample(neutral["residual"], max_points),
                "spektrum_frekans_hz": downsample(frequencies[window], max_points),
                "spektrum_genlik_uV": downsample(magnitudes[window], max_points),
            }

        self.last_report = report
        return report


# ------------------------------------------------------------------- konsol demo

def _demo():
    isleyici = EEGFrekansIsleyici(sample_rate=256.0, duration=2.0)

    print("\n" + "=" * 74)
    print(" EEG FREKANS ISLEYICI — KONSOL TEST CIKTISI")
    print("=" * 74)

    print("\n[1] HAM EEG SIMULASYONU (stres seviyesi = 0.85, tohum = 7)")
    t, raw = generate_eeg_signal(duration=2.0, sample_rate=256.0, stress_level=0.85, seed=7)
    print("    Numune sayisi : {}".format(raw.size))
    print("    Vadi/Tepe     : {:.2f} / +{:.2f} uV".format(float(raw.min()), float(raw.max())))
    print("    Standart sapma: {:.2f} uV".format(float(np.std(raw))))

    print("\n[2] BANT AYRISTIRMA (FFT band-maskesi)")
    print("    {:<8} {:<14} {:>16} {:>16} {:>14}".format(
        "Bant", "Aralik (Hz)", "Baskin (Hz)", "Tepe (uV)", "Goreli (%)"))
    for row in analyze_bands(raw, 256.0):
        aralik = "{}-{}".format(*row["aralik_hz"])
        print("    {:<8} {:<14} {:>16.2f} {:>16.2f} {:>14.2f}".format(
            row["band"], aralik, row["baskın_frekans_hz"], row["tepe_genlik_uV"], row["goreli_guc_yuzde"]))

    print("\n[3] STRES FREKANSI TESPITI")
    stress = detect_stress_frequency(raw, 256.0)
    print("    Bant          : {}".format(stress["bant"]))
    print("    Frekans       : {:.2f} Hz".format(stress["frekans_hz"]))
    print("    Genlik        : {:.2f} uV".format(stress["genlik_uV"]))
    print("    Goreli guc    : {:.2f}%  -> Siddet: {}".format(stress["goreli_guc_yuzde"], stress["siddet"]))

    print("\n[4] 180° TERS FAZ NOTRLEME DOGRULAMASI")
    neutral = build_neutralization(raw, 256.0, inversion_ratio=1.0)
    print("    neutralizer = -1 * stres_bileseni  ->  residual = ham + neutralizer")
    print("    Once        : {:.3f} uV^2".format(neutral["oncesi_bant_gucu_uV2"]))
    print("    Sonra       : {:.3f} uV^2".format(neutral["sonrasi_bant_gucu_uV2"]))
    print("    Bastirma    : {}".format(
        "{} dB".format(neutral["bastirma_db"]) if neutral["bastirma_db"] is not None
        else "tam iptal (bant gucu ~0)"
    ))

    print("\n    Secicilik kontrolu — yalnizca stres bandi silinmeli, digerleri kalmali:")
    after_bands = {row["band"]: row["goreli_guc_yuzde"] for row in analyze_bands(neutral["residual"], 256.0)}
    before_bands = {row["band"]: row["goreli_guc_yuzde"] for row in analyze_bands(raw, 256.0)}
    print("    {:<8} {:>14} {:>18}".format("Bant", "Once (%)", "Nodrlemeden sonra (%)"))
    for band in EEG_BANDS:
        print("    {:<8} {:>14.2f} {:>18.2f}".format(band, before_bands.get(band, 0.0), after_bands.get(band, 0.0)))
    print("    Kalan sinyalin std sapmasi: {:.2f} uV (Alpha/Theta/Delta korunuyor)".format(
        float(np.std(neutral["residual"]))))

    print("\n[5] SEMPTOM -> HEDEF FREKANS ESLESTIRMESI")
    for sorgu in ("yogun stres", "uykusuzluk", "konsantrasyon/odak", "baş ağrısı"):
        match = semptom_eslestir(sorgu)
        print("    {:<22} -> {} bandi, {:.1f} Hz, {}".format(
            sorgu, match["band"], match["target_freq"], match["aksiyon"]))

    print("\n[6] UCTAN UCA AKIS (EEGFrekansIsleyici.analiz)")
    report = isleyici.analiz(semptom="stres", seed=42, include_waveforms=False)
    print("    " + report["ozet"])
    print("    JSON alanlari : {}".format(", ".join(report.keys())))

    print("\n" + "=" * 74)
    print(" TEST TAMAMLANDI — tüm adımlar sorunsuz çalıştı")
    print(" NOT: {}".format(report["uyari"]))
    print("=" * 74 + "\n")


if __name__ == "__main__":
    _demo()
