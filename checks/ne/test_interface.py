"""神経工学 2 章「電極—組織界面とインピーダンス」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp
from scipy.integrate import quad
from scipy.optimize import least_squares

SIG, RAD = 0.3, 10e-6
RS = 1 / (4 * SIG * RAD)
AREA_CM2 = math.pi * (RAD * 100) ** 2
CDL = 20e-6 * AREA_CM2
RCT = 1e9


def _z(f, Rs=RS, Q=CDL, n=1.0, Rct=RCT):
    w = 2 * np.pi * np.asarray(f, float)
    return Rs + 1 / (1 / Rct + Q * (1j * w) ** n)


# ---------------- 1 項：界面の等価回路 ----------------


def test_spreading_resistance_and_capacitance():
    """半径 10 µm の円板電極：広がり抵抗 1/(4σa) = 83.3 kΩ（σ = 0.3 S/m）。面積 3.14×10⁻⁶ cm²、
    二重層容量 20 µF/cm² として 62.8 pF。R_s と C_dl の折れ点周波数 1/(2πR_sC_dl) = 30.4 kHz。"""
    assert round(RS / 1e3, 1) == 83.3
    assert round(AREA_CM2 * 1e6, 2) == 3.14 and round(CDL * 1e12, 1) == 62.8
    assert round(1 / (2 * math.pi * RS * CDL) / 1e3, 1) == 30.4


def test_randles_impedance_values():
    """理想的な容量の等価回路（R_s = 83.3 kΩ、C_dl = 62.8 pF、R_ct = 1 GΩ）の |Z| と位相は
    10 Hz：246 MΩ・−75.8°、100 Hz：25.3 MΩ・−88.4°、1 kHz：2.53 MΩ・−88.0°、10 kHz：0.267 MΩ・−71.8°、100 kHz：0.087 MΩ・−16.9°。"""
    exp = {10: (246, -75.8), 100: (25.3, -88.4), 1000: (2.53, -88.0), 10000: (0.267, -71.8), 100000: (0.087, -16.9)}
    for f, (m, ph) in exp.items():
        z = complex(_z(f))
        mag = abs(z) / 1e6
        assert math.isclose(mag, m, rel_tol=0.005) and round(math.degrees(math.atan2(z.imag, z.real)), 1) == ph


def test_impedance_scales_with_area():
    """容量が支配的な周波数では |Z| ≈ 1/(2πfC_dl) で、面積に反比例する。半径を 10 µm → 20 µm（面積 4 倍）にすると 1 kHz の |Z| は約 1/4。"""
    z1 = abs(complex(_z(1000)))
    Rs2 = 1 / (4 * SIG * 20e-6)
    z2 = abs(complex(_z(1000, Rs=Rs2, Q=4 * CDL)))
    assert round(z1 / z2, 2) == 3.99


# ---------------- 2 項：インピーダンス分光 ----------------


def test_cpe_phase_is_constant():
    """定位相要素 Z = 1/(Q(jω)^n) の位相は −90n°（周波数によらない）。n = 0.85 で −76.5°。"""
    w, Q, n = sp.symbols('w Q n', positive=True)
    z = 1 / (Q * (sp.I * w) ** n)
    zz = z.subs({n: sp.Rational(17, 20), Q: 1})
    for wv in (0.1, 7, 1e4):
        assert abs(float(sp.arg(sp.N(zz.subs(w, wv)))) + 0.85 * math.pi / 2) < 1e-12
    assert -90 * 0.85 == -76.5


def test_eis_fit_recovers_parameters():
    """R_s = 83.3 kΩ、Q = 62.8 pF·s^(n−1)、n = 0.85、R_ct = 50 MΩ のスペクトル（1 Hz〜100 kHz、41 点）に 2 % の乗法的な雑音を加え、
    |Z| の対数と位相に最小二乗で当てはめると、R_s 83.2 kΩ、Q 63.0、n 0.850、R_ct 49.8 MΩ が得られる。"""
    f = np.logspace(0, 5, 41)
    rng = np.random.default_rng(0)
    z = _z(f, RS, CDL, 0.85, 50e6)
    zn = z * (1 + 0.02 * rng.normal(size=f.size))

    def res(p):
        m = _z(f, 10 ** p[0], 10 ** p[1], p[2], 10 ** p[3])
        return np.r_[np.log(abs(m)) - np.log(abs(zn)), np.angle(m) - np.angle(zn)]

    x = least_squares(res, [4, -11, 0.7, 7]).x
    assert (round(10 ** x[0] / 1e3, 1), round(10 ** x[1] * 1e12, 1), round(x[2], 3), round(10 ** x[3] / 1e6, 1)) == (83.2, 63.0, 0.85, 49.8)


# ---------------- 3 項：電極雑音 ----------------


def test_thermal_noise_from_real_part():
    """熱雑音の電圧密度は 4kT Re(Z)。37 ℃、300〜5000 Hz で積分すると、上の電極で 2.66 µV rms。
    同じ帯域の 1 MΩ の抵抗なら 8.97 µV rms。雑音を決めるのは |Z| ではなく Re(Z)。"""
    k, T = 1.380649e-23, 310
    v2 = quad(lambda f: 4 * k * T * complex(_z(f)).real, 300, 5000, limit=200)[0]
    assert round(math.sqrt(v2) * 1e6, 2) == 2.66
    assert round(math.sqrt(4 * k * T * 1e6 * 4700) * 1e6, 2) == 8.97


def test_input_impedance_divider():
    """電極インピーダンスと増幅器の入力インピーダンスの分圧。抵抗性の入力 100 MΩ・1 GΩ・10 GΩ で、10 Hz では 0.348・0.920・0.994、
    1 kHz では 0.999・1.000・1.000。入力容量 10 pF は二重層容量 62.8 pF と容量分圧をつくり、周波数によらず約 0.86 に下がる（1 pF なら 0.98）。"""
    div = lambda f, Zin: abs(Zin / (Zin + complex(_z(f))))
    assert [round(div(10, R), 3) for R in (1e8, 1e9, 1e10)] == [0.348, 0.92, 0.994]
    assert [round(div(1000, R), 3) for R in (1e8, 1e9, 1e10)] == [0.999, 1.0, 1.0]
    cin = lambda C, f: div(f, 1 / (1j * 2 * math.pi * f * C))
    assert (round(cin(10e-12, 10), 2), round(cin(10e-12, 1000), 2), round(cin(1e-12, 1000), 2)) == (0.87, 0.86, 0.98)
    assert round(62.83 / (62.83 + 10), 2) == 0.86
