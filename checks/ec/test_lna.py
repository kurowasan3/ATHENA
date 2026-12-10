"""電子工学 5 章「低雑音増幅器」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp
from scipy.signal import butter, sosfiltfilt

K, Q, T = 1.380649e-23, 1.602176634e-19, 300
UT = K * T / Q
WHITE = 20e-9  # 入力換算の白色雑音（V/√Hz）


# ---------------- 1 項：熱雑音 ----------------


def test_differential_pair_noise():
    """差動対は入力のトランジスタが 2 個なので、入力換算の雑音電力は 1 個の 2 倍（電圧で √2 倍）。
    能動負荷の雑音も g_m,負荷/g_m,入力 の割合で加わる：同じ g_m なら 2 × (1 + 1) = 4 倍（電圧で 2 倍）。"""
    gin, gl = sp.symbols('g_in g_l', positive=True)
    one = 1 / gin  # 1 個の入力換算の雑音電力（4kTγ を省いた相対値）
    pair = 2 * one * (1 + gl / gin)
    assert sp.simplify(pair.subs(gl, gin) / one) == 4
    assert sp.simplify(pair.subs(gl, 0) / one) == 2


def test_nef():
    """雑音効率係数 NEF = v_rms √(2I/(πU_T·4kT·BW))。2 µV rms、帯域 10 kHz、総電流 8 µA で NEF = 2.18（300 K）。
    1 個のバイポーラトランジスタの理論上の下限が NEF = 1 になるように定義されている。"""
    nef = lambda v, I: v * math.sqrt(2 * I / (math.pi * UT * 4 * K * T * 10e3))
    assert round(nef(2e-6, 8e-6), 2) == 2.18


# ---------------- 2 項：1/f 雑音 ----------------


def _band(f1, f2, fc):
    return math.sqrt(WHITE**2 * ((f2 - f1) + fc * math.log(f2 / f1)))


def test_flicker_integration():
    """密度 S(f) = S_w(1 + f_c/f) の雑音を f₁〜f₂ で積分すると S_w[(f₂ − f₁) + f_c ln(f₂/f₁)]（記号計算）。"""
    f, f1, f2, fc, Sw = sp.symbols('f f1 f2 f_c S_w', positive=True)
    assert sp.simplify(sp.integrate(Sw * (1 + fc / f), (f, f1, f2)) - Sw * ((f2 - f1) + fc * sp.log(f2 / f1))) == 0


def test_band_noise_with_flicker():
    """白色 20 nV/√Hz、折れ点 1 kHz。1〜300 Hz（LFP）の雑音は 1.55 µV rms（白色だけなら 0.35）、300〜5000 Hz（スパイク）は 1.73 µV rms（白色だけなら 1.37）。
    入力のトランジスタの面積を 4 倍にして折れ点を 250 Hz に下げると、LFP の帯域は 0.83 µV rms。"""
    assert (round(_band(1, 300, 1000) * 1e6, 2), round(WHITE * math.sqrt(299) * 1e6, 2)) == (1.55, 0.35)
    assert (round(_band(300, 5000, 1000) * 1e6, 2), round(WHITE * math.sqrt(4700) * 1e6, 2)) == (1.73, 1.37)
    assert round(_band(1, 300, 250) * 1e6, 2) == 0.83


# ---------------- 3 項：チョッパ安定化 ----------------


def test_chopper_removes_offset_and_flicker():
    """200 kS/s、20 Hz・10 µV の信号に、増幅器の入力換算の雑音（白色 20 nV/√Hz、折れ点 2 kHz の 1/f）と 1 mV のオフセットが加わる。
    200 Hz の低域通過で取り出すと、チョッパなしでは誤差の平均 1000.6 µV・揺らぎ 2.14 µV rms。
    20 kHz で入力を変調し、増幅の後で復調すると、平均 0.14 µV・揺らぎ 0.27 µV rms（白色雑音だけの 200 Hz 帯域の 0.28 µV と同程度）。"""
    rng = np.random.default_rng(0)
    fs, N = 200e3, 2**20
    t = np.arange(N) / fs
    sig = 10e-6 * np.sin(2 * np.pi * 20 * t)
    f = np.fft.rfftfreq(N, 1 / fs)
    f[0] = f[1]
    X1, X2 = np.fft.rfft(rng.normal(size=N)), np.fft.rfft(rng.normal(size=N))
    namp = np.fft.irfft(X1 * np.sqrt(2000 / f) + X2, n=N) * WHITE * math.sqrt(fs / 2) + 1e-3
    m = np.sign(np.sin(2 * np.pi * 20e3 * t + 1e-9))
    sos = butter(4, 200, fs=fs, output='sos')
    ref = sosfiltfilt(sos, sig)
    res = []
    for y in (sosfiltfilt(sos, sig + namp), sosfiltfilt(sos, m * (m * sig + namp))):
        e = y - ref
        res.append((round(float(e.mean()) * 1e6, 2), round(float(e[N // 10:-N // 10].std()) * 1e6, 2)))
    assert res == [(1000.58, 2.14), (0.14, 0.27)]
    assert round(WHITE * math.sqrt(200) * 1e6, 2) == 0.28
