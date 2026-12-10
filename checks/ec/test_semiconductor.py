"""電子工学 1 章「半導体デバイス」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp
from scipy.signal import welch

K, Q = 1.380649e-23, 1.602176634e-19
T = 300
UT = K * T / Q
NI = 1e10           # シリコンの真性キャリア密度（cm⁻³、300 K の目安）
EPS = 11.7 * 8.854e-12


# ---------------- 1 項：pn 接合 ----------------


def test_thermal_voltage():
    """300 K の熱電圧 U_T = kT/q = 25.9 mV。電流が 10 倍になる電圧の増分は U_T ln 10 = 59.5 mV。"""
    assert round(UT * 1e3, 1) == 25.9 and round(UT * math.log(10) * 1e3, 1) == 59.5


def test_builtin_potential_and_depletion():
    """内蔵電位 V_bi = U_T ln(N_A N_D/n_i²)、空乏層の幅 W = √(2εV_bi(1/N_A + 1/N_D)/q)（n_i = 10¹⁰ cm⁻³）。
    N_A = N_D = 10¹⁶：0.714 V、0.43 µm。10¹⁷ と 10¹⁵：0.714 V、0.97 µm。10¹⁸ ずつ：0.952 V、0.05 µm。"""
    rows = []
    for NA, ND in ((1e16, 1e16), (1e17, 1e15), (1e18, 1e18)):
        V = UT * math.log(NA * ND / NI**2)
        W = math.sqrt(2 * EPS * V * (1 / (NA * 1e6) + 1 / (ND * 1e6)) / Q)
        rows.append((round(V, 3), round(W * 1e6, 2)))
    assert rows == [(0.714, 0.43), (0.714, 0.97), (0.952, 0.05)]


def test_diode_equation_slope():
    """I = I_s(e^{V/U_T} − 1) の順方向（e^{V/U_T} ≫ 1）で、d(ln I)/dV = 1/U_T（記号計算）。"""
    V, Is, Ut = sp.symbols('V I_s U_t', positive=True)
    assert sp.simplify(sp.diff(sp.log(Is * sp.exp(V / Ut)), V) - 1 / Ut) == 0


# ---------------- 2 項：MOSFET ----------------


def test_square_law_gm():
    """強反転の I_D = (k/2)(V_GS − V_T)² で g_m = dI_D/dV_GS = 2I_D/V_ov（記号計算）。V_ov = 0.2 V なら g_m/I_D = 10 V⁻¹。"""
    k, v = sp.symbols('k v', positive=True)
    I = k / 2 * v**2
    assert sp.simplify(sp.diff(I, v) - 2 * I / v) == 0
    assert 2 / 0.2 == 10


def test_weak_inversion_gm():
    """弱反転の I_D ∝ e^{V_GS/(nU_T)} で g_m/I_D = 1/(nU_T)。n = 1.5、300 K で 25.8 V⁻¹（強反転の 0.2 V の 2.6 倍）。"""
    v, n, Ut, I0 = sp.symbols('v n U_t I_0', positive=True)
    I = I0 * sp.exp(v / (n * Ut))
    assert sp.simplify(sp.diff(I, v) / I - 1 / (n * Ut)) == 0
    assert round(1 / (1.5 * UT), 1) == 25.8 and round(1 / (1.5 * UT) / 10, 1) == 2.6


# ---------------- 3 項：雑音の物理 ----------------


def test_noise_magnitudes():
    """300 K で、1 kΩ の熱雑音 √(4kTR) = 4.07 nV/√Hz、1 µA のショット雑音 √(2qI) = 0.566 pA/√Hz、
    kT/C 雑音 √(kT/C) は 1 pF で 64.4 µV、10 fF で 644 µV。"""
    assert round(math.sqrt(4 * K * T * 1e3) * 1e9, 2) == 4.07
    assert round(math.sqrt(2 * Q * 1e-6) * 1e12, 3) == 0.566
    assert round(math.sqrt(K * T / 1e-12) * 1e6, 1) == 64.4 and round(math.sqrt(K * T / 10e-15) * 1e6) == 644


def test_ktc_from_equipartition():
    """抵抗の熱雑音 4kTR を RC の低域通過で積分すると、帯域によらず kT/C（記号計算）。"""
    f, R, C, k, T_ = sp.symbols('f R C k T', positive=True)
    S = 4 * k * T_ * R / (1 + (2 * sp.pi * f * R * C) ** 2)
    assert sp.simplify(sp.integrate(S, (f, 0, sp.oo)) - k * T_ / C) == 0


def test_flicker_noise_spectrum():
    """1/f 雑音（係数 1）と白色雑音（密度 1/20）を独立に足した信号。折れ点は 20 Hz。ウェルチ法の傾き（両対数）は
    0.5〜2 Hz で −0.92（理論値 1 Hz で −0.95）、200〜450 Hz で −0.05（理論値 300 Hz で −0.06）。"""
    rng = np.random.default_rng(0)
    N, fs = 2**18, 1000.0
    f = np.fft.rfftfreq(N, 1 / fs)
    f[0] = f[1]
    X1, X2 = np.fft.rfft(rng.normal(size=N)), np.fft.rfft(rng.normal(size=N))
    x = np.fft.irfft(X1 / np.sqrt(f) + X2 / np.sqrt(20.0), n=N)
    ff, P = welch(x, fs, nperseg=8192)
    sl = []
    for lo, hi in ((0.5, 2), (200, 450)):
        m = (ff > lo) & (ff < hi)
        sl.append(round(float(np.polyfit(np.log10(ff[m]), np.log10(P[m]), 1)[0]), 2))
    assert sl == [-0.92, -0.05]
    th = lambda fc: -(1 / fc) / (1 / fc + 1 / 20)
    assert (round(th(1.0), 2), round(th(300.0), 2)) == (-0.95, -0.06)
