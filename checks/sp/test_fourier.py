"""信号処理 2 章「フーリエ解析と標本化定理」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp
from scipy import special

# ---------------- 1 項：フーリエ級数 ----------------


def test_square_wave_coefficients():
    """周期 1、振幅 ±1 の方形波（奇関数）の係数は b_k = 4/(πk)（k 奇数）、偶数の k では 0。"""
    t = sp.symbols('t', real=True)
    for k in range(1, 8):
        bk = 2 * (sp.integrate(sp.sin(2 * sp.pi * k * t), (t, 0, sp.Rational(1, 2)))
                  - sp.integrate(sp.sin(2 * sp.pi * k * t), (t, sp.Rational(1, 2), 1)))
        assert sp.simplify(bk - (4 / (sp.pi * k) if k % 2 else 0)) == 0


def test_parseval_and_first_harmonic():
    """方形波の平均パワーは 1。Σ_k (4/πk)²/2 = 1（Parseval）。基本波だけで 81.1 %。"""
    k = sp.symbols('k', integer=True, positive=True)
    total = sp.summation((4 / (sp.pi * (2 * k - 1))) ** 2 / 2, (k, 1, sp.oo))
    assert sp.simplify(total) == 1
    assert round((4 / math.pi) ** 2 / 2, 3) == 0.811


def test_gibbs_overshoot():
    """部分和の最大値は項数を増やしても 1 に近づかず、約 1.179 に近づく（飛び 2 の約 9 % の行き過ぎ）。
    9 次まで 1.182、49 次 1.1791、199 次 1.1790。極限は (2/π) Si(π) = 1.17898。"""
    t = np.linspace(1e-6, 0.5, 200001)

    def peak(K):
        return sum(4 / (math.pi * k) * np.sin(2 * math.pi * k * t) for k in range(1, K + 1, 2)).max()

    assert round(peak(9), 3) == 1.182
    assert round(peak(49), 4) == 1.1791 and round(peak(199), 4) == 1.1790
    lim = 2 / math.pi * special.sici(math.pi)[0]
    assert round(lim, 5) == 1.17898
    assert round((lim - 1) / 2, 3) == 0.089


# ---------------- 2 項：フーリエ変換 ----------------


def test_gaussian_transform_and_width_product():
    """e^{−t²/(2σ²)} のフーリエ変換は σ√(2π) e^{−σ²ω²/2}。幅の積 σ_t σ_ω = 1、Hz では σ_f = 1/(2πσ_t)：
    σ_t = 10 ms で σ_f = 15.9 Hz、σ_t = 100 ms で 1.59 Hz。"""
    t, w, s = sp.symbols('t omega sigma', positive=True)
    F = sp.integrate(sp.exp(-t**2 / (2 * s**2)) * sp.exp(-sp.I * w * t), (t, -sp.oo, sp.oo))
    assert sp.simplify(F - s * sp.sqrt(2 * sp.pi) * sp.exp(-s**2 * w**2 / 2)) == 0
    assert round(1 / (2 * math.pi * 0.010), 1) == 15.9 and round(1 / (2 * math.pi * 0.100), 2) == 1.59


def test_rect_transform_zeros():
    """幅 T の矩形のフーリエ変換は T sinc(fT) = sin(πfT)/(πf)。最初の零点は f = ±1/T：T = 100 ms で 10 Hz、T = 1 s で 1 Hz。"""
    t, f, T = sp.symbols('t f T', positive=True)
    F = sp.integrate(sp.exp(-2 * sp.pi * sp.I * f * t), (t, -T / 2, T / 2))
    assert sp.simplify(sp.expand_complex(F) - sp.sin(sp.pi * f * T) / (sp.pi * f)) == 0
    assert sp.simplify(F.subs(f, 1 / T)) == 0
    assert 1 / 0.1 == 10.0


def test_convolution_theorem_discrete():
    """（巡回）畳み込みの DFT は DFT の積。ゼロを詰めれば通常の畳み込みと一致する。"""
    rng = np.random.default_rng(0)
    x, h = rng.normal(size=50), rng.normal(size=20)
    n = len(x) + len(h) - 1
    y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(h, n), n)
    assert np.allclose(y, np.convolve(x, h))


def test_rc_power_spectrum_lorentzian():
    """受動膜（τ = 10 ms）の |H|² = 1/(1 + (2πfτ)²)：遮断周波数 15.9 Hz で 0.5（−3 dB）、50 Hz で 0.092、100 Hz で 0.025。"""
    for f, v in [(1 / (2 * math.pi * 0.01), 0.5), (50, 0.092), (100, 0.025)]:
        assert round(1 / (1 + (2 * math.pi * f * 0.01) ** 2), 3) == v
    assert round(10 * math.log10(0.5), 2) == -3.01


# ---------------- 3 項：標本化定理とエイリアシング ----------------


def alias(f, fs):
    return abs(f - round(f / fs) * fs)


def test_alias_frequencies():
    """標本化周波数 100 Hz：60 Hz → 40 Hz、90 Hz → 10 Hz、110 Hz → 10 Hz、250 Hz → 50 Hz。
    250 Hz：300 Hz → 50 Hz（電源ノイズの 50 Hz と区別できない）、500 Hz → 0 Hz。"""
    assert [alias(f, 100) for f in (10, 40, 60, 90, 110, 250)] == [10, 40, 40, 10, 10, 50]
    assert [alias(f, 250) for f in (50, 60, 300, 500)] == [50, 60, 50, 0]


def test_aliased_samples_are_identical():
    """100 Hz で標本化すると、60 Hz と 40 Hz の余弦波の標本はまったく同じ値になる。"""
    n = np.arange(200)
    assert np.allclose(np.cos(2 * np.pi * 60 * n / 100), np.cos(2 * np.pi * 40 * n / 100))


def test_sinc_reconstruction():
    """30 Hz の正弦波を 100 Hz で 2 s 標本化し、sinc 補間で 1 kHz の格子に戻す。端から 0.5 s 以上離れた区間の最大誤差は約 0.006、
    端の近く（最初の 0.1 s）では標本が途切れるため約 0.20 になる。"""
    fs, f = 100.0, 30.0
    n = np.arange(200)
    xs = np.sin(2 * np.pi * f * n / fs)
    t = np.linspace(0, 1.99, 1991)
    xr = np.array([np.sum(xs * np.sinc(fs * ti - n)) for ti in t])
    err = np.abs(xr - np.sin(2 * np.pi * f * t))
    mid = (t > 0.5) & (t < 1.49)
    assert round(err[mid].max(), 3) == 0.006
    assert round(err[t < 0.1].max(), 2) == 0.20
