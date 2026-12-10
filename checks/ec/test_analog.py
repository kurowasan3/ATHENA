"""電子工学 3 章「アナログ回路」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp
from scipy import signal

UT = 1.380649e-23 * 300 / 1.602176634e-19


# ---------------- 1 項：増幅回路 ----------------


def test_common_source_gain():
    """ソース接地の小信号モデル：電流 g_m v_in が r_o ∥ R_D に流れ、利得 −g_m (r_o ∥ R_D)（記号計算）。"""
    gm, ro, RD, vin = sp.symbols('g_m r_o R_D v_in', positive=True)
    vout = sp.symbols('v_out', real=True)
    sol = sp.solve(sp.Eq(gm * vin + vout / ro + vout / RD, 0), vout)[0]
    assert sp.simplify(sol / vin + gm * ro * RD / (ro + RD)) == 0


def test_intrinsic_gain():
    """固有利得 g_m r_o = (g_m/I)/λ。弱反転（n = 1.5、300 K）、I = 1 µA、λ = 0.1 V⁻¹ で g_m = 25.8 µS、r_o = 10 MΩ、利得 258（48.2 dB）。"""
    I, lam = 1e-6, 0.1
    gm = I / (1.5 * UT)
    ro = 1 / (lam * I)
    assert round(gm * 1e6, 1) == 25.8 and ro == 1e7
    assert round(gm * ro) == 258 and round(20 * math.log10(gm * ro), 1) == 48.2


# ---------------- 2 項：演算増幅器 ----------------


def test_finite_open_loop_gain():
    """非反転増幅（理想の利得 1/β = 100）。開ループ利得 A で閉ループ利得は A/(1 + Aβ)。A = 10⁵ で 99.90（誤差 0.1 %）、A = 10³ で 90.9（誤差 9.1 %）。"""
    G = lambda A: A / (1 + A / 100)
    assert (round(G(1e5), 2), round((1 - G(1e5) / 100) * 100, 1)) == (99.9, 0.1)
    assert (round(G(1e3), 1), round((1 - G(1e3) / 100) * 100, 1)) == (90.9, 9.1)


def test_difference_amplifier_cmrr():
    """差動増幅回路 V_out = V₂·R₄/(R₃ + R₄)·(1 + R₂/R₁) − V₁·R₂/R₁ で、R₁ = R₂ = R₃ = R、R₄ = R(1 + e)。
    同相利得は e/(2 + e)、差動利得は約 1。e = 0.2 % で同相除去比 1001.5（60 dB）。前段で差動利得 100 をかけると 100 dB。"""
    R, e, v1, v2 = sp.symbols('R e v1 v2', positive=True)
    R1 = R2 = R3 = R
    R4 = R * (1 + e)
    vout = v2 * R4 / (R3 + R4) * (1 + R2 / R1) - v1 * R2 / R1
    Acm = sp.simplify(vout.subs({v1: 1, v2: 1}))
    assert sp.simplify(Acm - e / (2 + e)) == 0
    Ad = sp.simplify((vout.subs({v1: -sp.Rational(1, 2), v2: sp.Rational(1, 2)})))
    ev = 0.002
    cmrr = float(Ad.subs(e, ev) / Acm.subs(e, ev))
    assert round(cmrr, 1) == 1001.5 and round(20 * math.log10(cmrr)) == 60
    assert round(20 * math.log10(cmrr * 100)) == 100


# ---------------- 3 項：周波数特性 ----------------


def test_gain_bandwidth():
    """1 極の演算増幅器（利得帯域幅積 1 MHz）で閉ループ利得 10・100・1000 なら帯域 100・10・1 kHz。"""
    assert [1e6 / G for G in (10, 100, 1000)] == [1e5, 1e4, 1e3]


def test_phase_margin_and_overshoot():
    """開ループ A₀ = 10⁵、第 1 極で利得帯域幅積 1 MHz、第 2 極を GBW の 1・2・3 倍に置き、利得 1 の帰還をかける。
    位相余裕は 51.8°・65.5°・72.4°、ステップ応答の行き過ぎは 16.3・4.3・0.4 %。"""
    A0, GBW = 1e5, 2 * np.pi * 1e6
    p1 = GBW / A0
    res = []
    for m in (1, 2, 3):
        p2 = m * GBW
        w = np.logspace(3, 9, 200000)
        L = A0 / ((1 + 1j * w / p1) * (1 + 1j * w / p2))
        i = np.argmin(abs(abs(L) - 1))
        pm = 180 + np.degrees(np.angle(L[i]))
        den = np.polyadd(np.polymul([1 / p1, 1], [1 / p2, 1]), [A0])
        t = np.linspace(0, 20e-6, 20001)
        _, y = signal.step(([A0], den), T=t)
        res.append((round(float(pm), 1), round(float((y.max() / y[-1] - 1) * 100), 1)))
    assert res == [(51.8, 16.3), (65.5, 4.3), (72.4, 0.4)]


def test_phase_margin_rough_approximation():
    """ループ利得が 1 になる周波数を GBW とみなす近似の位相余裕 90° − arctan(1/m) は、m = 1・2・3 で 45.0°・63.4°・71.6°。
    同相除去比 60 dB なら 10 mV の同相雑音は 10 µV 残る。"""
    assert [round(90 - math.degrees(math.atan(1 / m)), 1) for m in (1, 2, 3)] == [45.0, 63.4, 71.6]
    assert math.isclose(10e-3 * 10 ** (-60 / 20), 10e-6)
