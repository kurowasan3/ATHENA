"""sp（信号処理）の問題の正解の再計算。"""
import math

import numpy as np

NUMERIC = {
    "p.sp.signals.0002": lambda: float(np.convolve([1, 1, 1], [1, 2, 3])[2]),
    "p.sp.signals.0003": lambda: abs(1 / (1 + 2j * math.pi * 50 * 0.020)),
    "p.sp.signals.0004": lambda: float(np.sum(0.8 ** np.arange(2000))),
    "p.sp.fourier.0001": lambda: sum(0.5 * (4 / (math.pi * k)) ** 2 for k in (1, 3, 5)),
    "p.sp.fourier.0002": lambda: min(abs(380 - k * 500) for k in range(-3, 4)),
    "p.sp.fourier.0003": lambda: 1 / (2 * math.pi * 0.005),
    "p.sp.dft.0001": lambda: float(np.fft.fftfreq(512, 1 / 256)[37]),
    "p.sp.dft.0003": lambda: 2 * 4 / 500,
    "p.sp.dft.0004": lambda: float(np.fft.rfftfreq(4096, 1 / 1000)[1]),
    "p.sp.filters.0001": lambda: (151 - 1) / 2 / 2000 * 1000,
    "p.sp.filters.0002": lambda: 10 * math.log10(1 / (1 + (80 / 40) ** 8)),
    "p.sp.filters.0003": lambda: 500 / math.pi * math.tan(math.pi * 100 / 500),
    "p.sp.denoise.0001": lambda: 60 / 25,
    "p.sp.denoise.0002": lambda: _car_rank(32),
}


def _car_rank(n):
    x = np.random.default_rng(0).standard_normal((n, 500))
    assert np.linalg.matrix_rank(x) == n
    return float(np.linalg.matrix_rank(x - x.mean(axis=0)))


def _fourier_sanity():
    # 方形波の係数を数値積分でも確かめる（基本波の振幅 4/π）
    t = np.linspace(0, 1, 200001)[:-1]
    x = np.sign(np.sin(2 * np.pi * t))
    b1 = 2 * np.mean(x * np.sin(2 * np.pi * t))
    assert abs(b1 - 4 / math.pi) < 1e-3


_fourier_sanity()


def _hb(p):
    return -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


def _wolpaw(n, p):
    return math.log2(n) + p * math.log2(p) + (1 - p) * math.log2((1 - p) / (n - 1))


def _indep_coherence_mean(k, nfft=64, trials=400, seed=0):
    # 独立な雑音のコヒーレンスの推定値の平均が 1/K に近いことを数値でも確かめる
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(trials):
        x = np.fft.rfft(rng.standard_normal((k, nfft)), axis=1)[:, 5]
        y = np.fft.rfft(rng.standard_normal((k, nfft)), axis=1)[:, 5]
        sxy = np.mean(x * np.conj(y))
        vals.append(abs(sxy) ** 2 / (np.mean(abs(x) ** 2) * np.mean(abs(y) ** 2)))
    m = float(np.mean(vals))
    assert abs(m - 1 / k) < 0.003, m
    return 1 / k


NUMERIC.update({
    "p.sp.wavelet.0001": lambda: 5 / (2 * math.pi * 20) * 1000,
    "p.sp.wavelet.0002": lambda: 1 / (4 * math.pi * 0.020),
    "p.sp.wavelet.0003": lambda: 1 / ((10.5 - 9) / 2),
    "p.sp.info.0001": lambda: _hb(0.2),
    "p.sp.info.0002": lambda: 1 - _hb(0.05),
    "p.sp.info.0003": lambda: 50 * math.log2(1 + 3),
    "p.sp.info.0004": lambda: _wolpaw(2, 0.85) * 60 / 3,
    "p.sp.timeseries.0001": lambda: float(-np.poly([0.9 * np.exp(2j * np.pi * 20 / 200), 0.9 * np.exp(-2j * np.pi * 20 / 200)]).real[1]),
    "p.sp.timeseries.0002": lambda: (2 / 3) ** 2,
    "p.sp.timeseries.0003": lambda: _indep_coherence_mean(40),
    "p.sp.features.0001": lambda: (0.7 ** 2 - 1) * 100,
    "p.sp.features.0002": lambda: ((0.7 ** 2 + 1) - 2) / 2 * 100,
    "p.sp.features.0003": lambda: 4 * 12 / 0.6745,
    "p.sp.neuroinfo.0001": lambda: (8 - 1) / (2 * 50 * math.log(2)),
    "p.sp.neuroinfo.0002": lambda: 1000 * _hb(0.02),
})
