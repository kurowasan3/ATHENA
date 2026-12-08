"""3 章「Hodgkin–Huxley モデル」の検算。数値は hh_reference.py（SciPy・高精度）と照合する。"""

import numpy as np
import sympy as sp

import hh_reference as hh


# ---- mn.hh.01 電位固定法 ----

def test_clamp_removes_capacitive_current():
    t = sp.symbols("t", real=True)
    Cm, V1 = sp.symbols("C_m V_1", positive=True)
    I_ion = sp.Function("I_ion")(t)
    I_m = Cm * sp.diff(V1, t) + I_ion  # 一定電位 V1 では dV/dt = 0
    assert sp.simplify(I_m - I_ion) == 0


def test_conductance_from_current():
    g, V, E = sp.symbols("g V E", real=True)
    I = g * (V - E)
    assert sp.simplify(I / (V - E) - g) == 0


# ---- mn.hh.02 ゲート変数 ----

def test_gating_solution():
    t = sp.symbols("t", positive=True)
    a, b, x0 = sp.symbols("alpha beta x_0", positive=True)
    x = sp.Function("x")
    sol = sp.dsolve(sp.Eq(x(t).diff(t), a * (1 - x(t)) - b * x(t)), x(t), ics={x(0): x0}).rhs
    x_inf, tau = a / (a + b), 1 / (a + b)
    assert sp.simplify(sol - (x_inf + (x0 - x_inf) * sp.exp(-t / tau))) == 0


def test_steady_state_values_at_rest():
    s = hh.steady(-65.0)
    assert round(s["m"][0], 3) == 0.053
    assert round(s["h"][0], 3) == 0.596
    assert round(s["n"][0], 3) == 0.318
    assert round(s["m"][1], 2) == 0.24
    assert round(s["h"][1], 1) == 8.5
    assert round(s["n"][1], 1) == 5.5


def test_removable_singularity_limits():
    x, y = sp.symbols("x y", positive=True)
    assert sp.limit(x / (1 - sp.exp(-x / y)), x, 0) == y
    r = hh.rates(-55.0)
    assert abs(r["a_n"] - 0.1) < 1e-12
    r = hh.rates(-40.0)
    assert abs(r["a_m"] - 1.0) < 1e-12
    # 特異点のすぐ近くでも連続
    assert abs(hh.rates(-40.0 + 1e-9)["a_m"] - 1.0) < 1e-6


def test_power_law_delays_onset():
    t = sp.symbols("t", positive=True)
    n0, ninf, tau = sp.Rational(1, 3), sp.Rational(9, 10), sp.Rational(3, 2)
    n = ninf + (n0 - ninf) * sp.exp(-t / tau)
    slope4 = sp.diff(n**4, t).subs(t, 0)
    assert sp.simplify(slope4 - 4 * n0**3 * (ninf - n0) / tau) == 0
    # n^4 の初期の傾きは n の傾きより小さい（n0 < 1 なら 4 n0^3 < 1 のとき）
    assert slope4 < sp.diff(n, t).subs(t, 0)


# ---- mn.hh.03 HH 方程式 ----

def test_resting_state_is_stationary():
    s = hh.steady(-65.0)
    i = hh.ionic_current(-65.0, s["m"][0], s["h"][0], s["n"][0])
    assert abs(i) < 1e-2
    t, v = hh.simulate(0.0, t_max=200.0)
    assert abs(v[-1] - (-65.0)) < 0.05


def test_single_spike_and_repetitive_firing():
    counts = {}
    for amp in [2.0, 5.0, 6.0, 6.5]:
        t, v = hh.simulate(amp)
        counts[amp] = len(hh.spike_times(t, v))
    assert counts[2.0] == 0
    assert counts[5.0] == 1
    assert counts[6.0] <= 2
    assert counts[6.5] > 20
    t, v = hh.simulate(6.5)
    ts = hh.spike_times(t, v)
    late = ts[ts > 200]
    rate = (len(late) - 1) / (late[-1] - late[0]) * 1000
    assert 50 < rate < 60  # 講義では「約 55 Hz」


def test_firing_rate_and_peak_at_10uA():
    t, v = hh.simulate(10.0)
    ts = hh.spike_times(t, v)
    late = ts[ts > 200]
    rate = (len(late) - 1) / (late[-1] - late[0]) * 1000
    assert round(rate) in (67, 68, 69)  # 講義では「約 68 Hz」
    assert 39.0 < v.max() < 41.5        # 講義では「約 +40 mV」
