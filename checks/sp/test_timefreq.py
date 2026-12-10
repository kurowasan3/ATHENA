"""信号処理 6 章「時間周波数解析とウェーブレット」の講義の主張の検算。f_s = 250 Hz を主に使う。"""
import math

import numpy as np
from scipy import signal
from scipy.signal import find_peaks

FS = 250
T = np.arange(0, 8, 1 / FS)


def _peaks(f, P, lo=8, hi=14, rel=0.3):
    m = (f >= lo) & (f <= hi)
    pk, _ = find_peaks(P[m])
    return [round(float(f[m][p]), 2) for p in pk if P[m][p] > rel * P[m].max()]


# ---------------- 1 項：短時間フーリエ変換 ----------------


def test_stft_frequency_resolution():
    """10 Hz と 12 Hz の和（8 s）。Hann 窓の長さ 0.25 s・0.5 s では 1 つの山（10.99 Hz）、1 s では 10.31 Hz と 11.66 Hz（位置がずれる）、
    2 s で 10.01 Hz と 12.02 Hz に正しく分かれる。"""
    x = np.sin(2 * np.pi * 10 * T) + np.sin(2 * np.pi * 12 * T)
    got = {}
    for nper in (62, 125, 250, 500):
        f, _, S = signal.spectrogram(x, FS, window='hann', nperseg=nper, noverlap=nper // 2, nfft=4096)
        got[nper] = _peaks(f, S.mean(1))
    assert got[62] == [10.99] and got[125] == [10.99]
    assert got[250] == [10.31, 11.66]
    assert got[500] == [10.01, 12.02]


def test_stft_time_resolution():
    """t = 4 s の 1 点のインパルスを、40 Hz の成分で見たときの時間方向の広がり（標準偏差）：窓 0.25 s で 35.1 ms、1 s で 141.4 ms。"""
    y = np.zeros_like(T)
    y[1000] = 1
    res = []
    for nper in (62, 250):
        f, tt, S = signal.spectrogram(y, FS, window='hann', nperseg=nper, noverlap=nper - 1)
        p = S[np.argmin(np.abs(f - 40))]
        p = p / p.sum()
        mu = (p * tt).sum()
        res.append(round(math.sqrt((p * (tt - mu) ** 2).sum()) * 1000, 1))
        assert round(mu, 2) == 4.0
    assert res == [35.1, 141.4]


# ---------------- 2 項：ウェーブレット ----------------


def morlet_power(x, f, n=7):
    st = n / (2 * math.pi * f)
    tw = np.arange(-4 * st, 4 * st + 1 / FS, 1 / FS)
    w = np.exp(2j * math.pi * f * tw) * np.exp(-tw**2 / (2 * st**2))
    w /= np.sum(np.abs(w))
    return np.abs(np.convolve(x, w, mode='same')) ** 2


def test_morlet_widths():
    """Morlet（n サイクル）の時間の幅 σ_t = n/(2πf)、周波数の幅 σ_f = f/n。
    n = 7：10 Hz で 111.4 ms・1.43 Hz、40 Hz で 27.9 ms・5.71 Hz。n = 3、10 Hz：47.7 ms・3.33 Hz。n = 12、10 Hz：191.0 ms・0.83 Hz。"""
    for n, f, st, sf in [(7, 10, 111.4, 1.43), (7, 40, 27.9, 5.71), (3, 10, 47.7, 3.33), (12, 10, 191.0, 0.83)]:
        assert round(n / (2 * math.pi * f) * 1000, 1) == st and round(f / n, 2) == sf


def test_morlet_click_spread_scales_with_frequency():
    """インパルスのパワーの時間方向の広がりは σ_t/√2：n = 7 で 10 Hz なら 78.8 ms、40 Hz なら 19.7 ms（周波数に反比例）。"""
    y = np.zeros_like(T)
    y[1000] = 1
    for f, sd in [(10, 78.8), (40, 19.7)]:
        p = morlet_power(y, f)
        p /= p.sum()
        mu = (p * T).sum()
        got = math.sqrt((p * (T - mu) ** 2).sum()) * 1000
        assert round(got, 1) == sd
        assert round(7 / (2 * math.pi * f) / math.sqrt(2) * 1000, 1) == sd


def test_morlet_frequency_resolution_needs_cycles():
    """10 Hz と 12 Hz：n = 7 では 1 つの山（11.35 Hz）、n = 12 で 10.0 Hz と 11.95 Hz、n = 20 で 10.0 Hz と 12.0 Hz に分かれる。"""
    x = np.sin(2 * np.pi * 10 * T) + np.sin(2 * np.pi * 12 * T)
    fr = np.arange(8, 14.01, 0.05)
    P7 = np.array([morlet_power(x, f)[500:1500].mean() for f in fr])
    assert _peaks(fr, P7) == [11.35]
    for n, exp in [(12, [10.0, 11.95]), (20, [10.0, 12.0])]:
        P = np.array([morlet_power(x, f, n)[600:1400].mean() for f in fr])
        assert _peaks(fr, P) == exp


def test_morlet_amplitude_normalization():
    """係数の絶対値の和で割った Morlet では、振幅 1 の正弦波のパワーが (1/2)² = 0.25 になる。"""
    assert round(morlet_power(np.sin(2 * np.pi * 10 * T), 10)[1000], 4) == 0.25


# ---------------- 3 項：不確定性 ----------------


def tf_product(w, fs=1000):
    t = (np.arange(len(w)) - (len(w) - 1) / 2) / fs
    p = w**2 / np.sum(w**2)
    st = math.sqrt(np.sum(p * t**2))
    Z = len(w) * 64
    W = np.fft.fftshift(np.abs(np.fft.fft(w, Z)) ** 2)
    f = np.fft.fftshift(np.fft.fftfreq(Z, 1 / fs))
    q = W / W.sum()
    return st, math.sqrt(np.sum(q * f**2))


def test_gabor_limit():
    """エネルギー密度で測った幅の積 σ_t σ_f ≥ 1/(4π) = 0.0796。ガウス窓で等号（0.0796）、Hann 窓で 0.0817。
    矩形窓は周波数のすそが重く、理論上 σ_f が発散する（数値では計算の細かさに依存して大きくなる）。"""
    from scipy.signal import windows
    assert round(1 / (4 * math.pi), 4) == 0.0796
    st, sf = tf_product(windows.gaussian(2001, 100))
    assert round(st * sf, 4) == 0.0796
    st, sf = tf_product(windows.hann(201))
    assert round(st * sf, 4) == 0.0817
    st, sf = tf_product(np.ones(201))
    assert st * sf > 1.0


def test_gabor_limit_symbolic():
    """ガウス関数 e^{−t²/(2s²)} のエネルギー密度の幅は s/√2、フーリエ変換のエネルギー密度の幅は 1/(2π s √2)。積は 1/(4π)。"""
    import sympy as sp
    t, f, s = sp.symbols('t f s', positive=True)
    g2 = sp.exp(-t**2 / s**2)
    var_t = sp.integrate(t**2 * g2, (t, -sp.oo, sp.oo)) / sp.integrate(g2, (t, -sp.oo, sp.oo))
    G2 = sp.exp(-4 * sp.pi**2 * s**2 * f**2)
    var_f = sp.integrate(f**2 * G2, (f, -sp.oo, sp.oo)) / sp.integrate(G2, (f, -sp.oo, sp.oo))
    assert sp.simplify(sp.sqrt(var_t * var_f) - 1 / (4 * sp.pi)) == 0
