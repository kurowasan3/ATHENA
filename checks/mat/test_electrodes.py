"""材料 2 章「電極材料」の講義の主張の検算。"""
import math

import numpy as np

SIG = 0.3
A_SITE = math.pi * (10e-4) ** 2      # 直径 20 µm の記録点（cm²）
RS = 1 / (4 * SIG * 10e-6)


def _z1k(c_per_cm2):
    C = c_per_cm2 * A_SITE
    Zc = 1 / (2 * math.pi * 1e3 * C)
    return Zc, abs(complex(RS, -Zc))


# ---------------- 1 項：白金・イリジウム酸化物 ----------------


def _cv(C=20e-6, q_ads=210e-6, E0=-0.2, width=0.03, v=0.05, lo=-0.6, hi=0.8, n=200001):
    """容量 C（F/cm²）と、E0 のまわりで吸着・脱離する電荷 q_ads（C/cm²）をもつ電極のサイクリックボルタンメトリー。"""
    T = 2 * (hi - lo) / v
    t = np.linspace(0, T, n)
    E = np.where(t < T / 2, hi - v * t, lo + v * (t - T / 2))       # 高い電位から下げて戻る
    theta = 1 / (1 + np.exp((E - E0) / width))                       # 吸着の被覆率（低い電位で 1）
    i = C * np.gradient(E, t) - q_ads * np.gradient(theta, t)        # 還元（陰極）電流を負とする
    return t, E, i


def test_cv_cathodic_charge():
    """−0.6〜0.8 V を 50 mV/s で掃引。陰極側の電荷（負の電流の積分）は、二重層 20 µF/cm² × 1.4 V = 28 µC/cm² と、吸着 210 µC/cm² の和の 238 µC/cm²。
    吸着がなければ 28 µC/cm²。"""
    for q, exp in ((210e-6, 238), (0.0, 28)):
        t, E, i = _cv(q_ads=q)
        qc = -np.trapezoid(np.minimum(i, 0), t)
        assert round(qc * 1e6) == exp


def test_double_layer_window_charge():
    """二重層 20 µF/cm² だけで 0.6 V の範囲に注入できる電荷は 12 µC/cm²（ne 5 章 2 項の微小電極の計算と同じ考え方）。"""
    assert round(20 * 0.6) == 12


# ---------------- 2 項：導電性高分子 ----------------


def test_pedot_impedance():
    """直径 20 µm の記録点（3.14×10⁻⁶ cm²）。平らな白金（20 µF/cm²）なら 62.8 pF、1 kHz の |Z| 2.53 MΩ。
    体積容量 40 F/cm³ の PEDOT を 1 µm 塗ると 4 mF/cm²、12.6 nF で、容量のインピーダンスは 12.7 kΩ、広がり抵抗 83.3 kΩ と合わせて 84.3 kΩ。
    インピーダンスは広がり抵抗で頭打ちになる。"""
    zc, z = _z1k(20e-6)
    assert round(A_SITE * 1e6, 2) == 3.14 and round(zc / 1e6, 2) == 2.53 and round(z / 1e6, 2) == 2.53
    zc2, z2 = _z1k(40 * 1e-4)
    assert round(40 * 1e-4 * 1e3) == 4 and round(zc2 / 1e3, 1) == 12.7 and round(z2 / 1e3, 1) == 84.3
    assert round(RS / 1e3, 1) == 83.3


# ---------------- 3 項：炭素材料 ----------------


def test_fscv_background_current():
    """直径 7 µm、長さ 100 µm の炭素繊維（側面の面積 2.2×10⁻⁵ cm²）、二重層 20 µF/cm² で容量 0.44 nF。
    400 V/s で掃引すると、二重層の充電電流だけで 176 nA。"""
    A = math.pi * 7e-4 * 1e-2
    C = 20e-6 * A
    assert round(A * 1e5, 1) == 2.2 and round(C * 1e9, 2) == 0.44 and round(C * 400 * 1e9) == 176


def test_pedot_ratios():
    """PEDOT 1 µm の容量は平らな白金の 200 倍、1 kHz の全体の |Z| は 1/30。"""
    assert round(40 * 1e-4 / 20e-6) == 200
    assert round(_z1k(20e-6)[1] / _z1k(40 * 1e-4)[1]) == 30
