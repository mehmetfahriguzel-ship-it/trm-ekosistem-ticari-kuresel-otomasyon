"""
Signal Processor - Sinyal Üretimi ve FFT Analiz Modülü
"""

import numpy as np

class SignalProcessor:
    def __init__(self, sample_rate=1000.0):
        self.sample_rate = sample_rate

    def generate_sine_wave(self, freq, duration=1.0, amplitude=1.0):
        t = np.linspace(0, duration, int(self.sample_rate * duration), endpoint=False)
        return amplitude * np.sin(2 * np.pi * freq * t)

    def compute_fft(self, signal):
        n = len(signal)
        yf = np.fft.rfft(signal)
        xf = np.fft.rfftfreq(n, 1 / self.sample_rate)
        mag = np.abs(yf)
        return xf, mag