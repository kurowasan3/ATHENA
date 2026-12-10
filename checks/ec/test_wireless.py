"""電子工学 7 章「無線通信」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp
from scipy.optimize import brentq
from scipy.special import erfc


def _q(x):
    return 0.5 * erfc(x / math.sqrt(2))


# ---------------- 1 項：変調 ----------------


def test_bpsk_ber():
    """BPSK の誤り率 Q(√(2E_b/N_0))。E_b/N_0 = 4・6・8 dB で 1.25×10⁻²・2.39×10⁻³・1.91×10⁻⁴。
    200 万ビットのシミュレーションでは 1.25×10⁻²・2.41×10⁻³・1.98×10⁻⁴。誤り率 10⁻³ には 6.8 dB が要る。"""
    rng = np.random.default_rng(0)
    th, sim = [], []
    for db in (4, 6, 8):
        g = 10 ** (db / 10)
        th.append(float('%.3g' % _q(math.sqrt(2 * g))))
        b = rng.integers(0, 2, 2_000_000) * 2 - 1
        r = b + rng.normal(0, math.sqrt(1 / (2 * g)), b.size)
        sim.append(float('%.3g' % np.mean(np.sign(r) != b)))
    assert th == [0.0125, 0.00239, 0.000191]
    assert sim == [0.0125, 0.00241, 0.000198]
    assert round(brentq(lambda d: _q(math.sqrt(2 * 10 ** (d / 10))) - 1e-3, 0, 15), 1) == 6.8


def test_ook_needs_more_energy():
    """オン・オフ変調（OOK、振幅 0 と A、しきい値は A/2）の誤り率は、平均のビットエネルギー E_b = A²/2 で Q(√(E_b/N_0))。
    BPSK と同じ誤り率に 2 倍（3.01 dB）のエネルギーが要る。E_b/N_0 = 9.8 dB で、200 万ビットのシミュレーションの誤り率は 0.997×10⁻³（式で 1.00×10⁻³）。"""
    rng = np.random.default_rng(1)
    g = 10 ** (9.8 / 10)
    A = math.sqrt(2 * g)            # N_0 = 1 として E_b = A²/2
    b = rng.integers(0, 2, 2_000_000)
    r = A * b + rng.normal(0, math.sqrt(0.5), b.size)
    ber = float(np.mean((r > A / 2) != b))
    assert round(_q(math.sqrt(g)) * 1e3, 2) == 1.0
    assert round(ber * 1e3, 3) == 0.997
    assert round(10 * math.log10(2), 2) == 3.01


# ---------------- 2 項：無線電力伝送 ----------------


def test_resonant_link_efficiency():
    """共振させた 2 つのコイル（1 次側の損失 R₁、2 次側の損失 R₂、負荷 R_L = aR₂、x = k²Q₁Q₂ = (ωM)²/(R₁R₂)）の効率は
    η = x/(1 + a + x) · a/(1 + a)。a で最大化すると a = √(1 + x)、η_max = x/(1 + √(1 + x))²（記号計算）。"""
    x, a = sp.symbols('x a', positive=True)
    eta = x / (1 + a + x) * a / (1 + a)
    sol = sp.solve(sp.diff(eta, a), a)
    assert sol == [sp.sqrt(1 + x)]
    assert sp.simplify(eta.subs(a, sol[0]) - x / (1 + sp.sqrt(1 + x)) ** 2) == 0


def test_link_efficiency_limits():
    """x ≫ 1 で η_max ≈ 1 − 2/√x、x ≪ 1 で η_max ≈ x/4。x = 100 で 0.819（近似 0.8）、x = 0.04 で 0.0098（近似 0.01）。"""
    eta = lambda x: x / (1 + math.sqrt(1 + x)) ** 2
    assert (round(eta(100), 3), round(eta(0.04), 4)) == (0.819, 0.0098)


# ---------------- 3 項：通信帯域 ----------------


def test_shannon_bandwidth():
    """シャノンの容量 C = B log₂(1 + SNR)。SNR 10 dB で、46.08 Mbit/s に 13.3 MHz、38.4 kbit/s に 11.1 kHz の帯域が最低限要る。"""
    assert round(46.08e6 / math.log2(11) / 1e6, 1) == 13.3
    assert round(38.4e3 / math.log2(11) / 1e3, 1) == 11.1


def test_link_budget_numbers():
    """403 MHz の波長は 0.744 m。自由空間の伝搬損失 20 log₁₀(4πd/λ) は 1 m で 24.5 dB。熱雑音 kTB（290 K）は 1 MHz で −114 dBm。"""
    lam = 3e8 / 403e6
    assert round(lam, 3) == 0.744 and round(20 * math.log10(4 * math.pi / lam), 1) == 24.5
    assert round(10 * math.log10(1.380649e-23 * 290 * 1e6 * 1e3)) == -114
