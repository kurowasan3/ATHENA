"""数理神経科学 5 章「簡約モデルと相平面解析」の講義の主張の検算。

FitzHugh–Nagumo（a = 0.7, b = 0.8, ε = 0.08）と Morris–Lecar（Rinzel–Ermentrout の 2 つのパラメータの組）。
数値はすべてこのファイルで計算し直す。
"""
import math
import sys
from pathlib import Path

import numpy as np
import sympy as sp
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hh_reference as hh  # noqa: E402

A, B, EPS = 0.7, 0.8, 0.08


def fhn_rhs(t, y, I):
    v, w = y
    return [v - v**3 / 3 - w + I, EPS * (v + A - B * w)]


def fhn_fixed_point(I):
    v = brentq(lambda v: v - v**3 / 3 - (v + A) / B + I, -3, 3)
    return v, (v + A) / B


def fhn_jacobian(v):
    return np.array([[1 - v * v, -1.0], [EPS, -EPS * B]])


# ---------------- 1 項：相平面とヌルクライン ----------------

def test_fhn_nullclines_and_unique_fixed_point():
    """v ヌルクライン w = v − v³/3 + I（3 次関数）、w ヌルクライン w = (v + a)/b（直線）。
    b < 1 なので直線の傾き 1/b = 1.25 は 3 次関数の最大の傾き 1 より大きく、交点（固定点）はつねに 1 つ。"""
    assert 1 / B > 1
    for I in np.linspace(-2, 3, 51):
        f = lambda v: v - v**3 / 3 - (v + A) / B + I
        vs = np.linspace(-4, 4, 8001)
        assert np.sum(np.diff(np.sign(f(vs))) != 0) == 1
    v, w = fhn_fixed_point(0.0)
    assert abs(v - (-1.1994)) < 1e-4 and abs(w - (-0.6243)) < 1e-4


def test_fhn_flow_directions():
    """v ヌルクラインの上（w が大きい側）では dv/dt < 0、下では dv/dt > 0。w ヌルクラインの右では dw/dt > 0。"""
    v = 0.5
    wn = v - v**3 / 3
    assert fhn_rhs(0, [v, wn + 0.1], 0)[0] < 0 and fhn_rhs(0, [v, wn - 0.1], 0)[0] > 0
    assert fhn_rhs(0, [1.0, 0.0], 0)[1] > 0 and fhn_rhs(0, [-2.0, 0.0], 0)[1] < 0


# ---------------- 2 項：固定点の安定性と興奮性 ----------------

def test_trace_determinant_classification():
    """2 次元の線形系の固有値 λ² − (tr J)λ + det J = 0。det > 0・tr < 0 で安定、tr² < 4 det で回転（焦点）。"""
    tr, det, lam = sp.symbols("tr det lambda")
    roots = sp.solve(lam**2 - tr * lam + det, lam)
    assert sp.simplify(roots[0] + roots[1] - tr) == 0 and sp.simplify(roots[0] * roots[1] - det) == 0


def test_fhn_rest_is_stable_focus():
    """I = 0 の固定点：tr = −0.503、det = 0.108、固有値 −0.251 ± 0.212i（安定な焦点）。"""
    v, _ = fhn_fixed_point(0.0)
    J = fhn_jacobian(v)
    tr, det = np.trace(J), np.linalg.det(J)
    lam = np.linalg.eigvals(J)
    assert abs(tr - (-0.503)) < 1e-3 and abs(det - 0.108) < 1e-3
    assert np.all(lam.real < 0) and abs(abs(lam[0].imag) - 0.212) < 1e-3
    assert tr**2 < 4 * det


def test_fhn_hopf_currents():
    """tr J = 1 − v² − εb = 0 となる v = ±√(1 − εb) ≈ ±0.967 で安定性が変わる。対応する電流は I ≈ 0.331 と 1.419。
    その間では反復発火（振幅 約 3.8）、外では静止。"""
    vh = math.sqrt(1 - EPS * B)
    I1 = -(-vh - (-vh) ** 3 / 3) + (-vh + A) / B
    I2 = -(vh - vh**3 / 3) + (vh + A) / B
    assert abs(vh - 0.9675) < 1e-4 and abs(I1 - 0.3313) < 1e-4 and abs(I2 - 1.4187) < 1e-4
    # det はこのとき正（固有値は純虚数）
    assert np.linalg.det(fhn_jacobian(-vh)) > 0
    def amp(I):
        v0, w0 = fhn_fixed_point(I)
        s = solve_ivp(fhn_rhs, [0, 1000], [v0 + 0.01, w0], args=(I,), max_step=0.5, rtol=1e-8)
        late = s.y[0][s.t > 600]
        return late.max() - late.min()
    assert amp(0.30) < 0.01 and amp(1.5) < 0.01
    assert abs(amp(0.5) - 3.8) < 0.1 and amp(0.34) > 3.5


def test_fhn_quasi_threshold():
    """静止状態から v を急に Δv 上げる：0.55 では小さな応答、0.6 では大きな活動電位（頂点 約 1.7）。
    応答は Δv ≈ 0.556 付近の狭い範囲で急に切り替わる（厳密な閾値ではない）。"""
    v0, w0 = fhn_fixed_point(0.0)
    peak = lambda dv: solve_ivp(fhn_rhs, [0, 100], [v0 + dv, w0], args=(0.0,), max_step=0.05, rtol=1e-10, atol=1e-12).y[0].max()
    assert peak(0.55) < -0.4 and peak(0.56) > 1.6 and peak(0.6) > 1.6
    lo, hi = 0.55, 0.6
    while hi - lo > 1e-6:
        m = (lo + hi) / 2
        if peak(m) > 0.5:
            hi = m
        else:
            lo = m
    assert abs(hi - 0.5555) < 0.0005
    # 境目から 1e-4〜1e-8 ずらすと、最大値が −0.2〜1.5 の中間の値になる（全か無かは近似）
    lo, hi = 0.555, 0.556
    while hi - lo > 1e-10:
        m = (lo + hi) / 2
        if peak(m) > 0.5:
            hi = m
        else:
            lo = m
    mids = [peak(hi + d) for d in (-1e-4, -1e-6, -1e-8, 1e-8, 1e-6, 1e-4)]
    assert mids == sorted(mids)
    assert -0.25 < mids[0] < -0.1 and 1.4 < mids[-1] < 1.6
    assert sum(0.0 < x < 1.3 for x in mids) >= 3  # 中間の値が複数


# ---------------- 3 項：Morris–Lecar と HH からの簡約 ----------------

ML_BASE = dict(vk=-84.0, vl=-60.0, vca=120.0, gk=8.0, gl=2.0, c=20.0, v1=-1.2, v2=18.0)
ML_HOPF = dict(v3=2.0, v4=30.0, phi=0.04, gca=4.4)
ML_SNIC = dict(v3=12.0, v4=17.4, phi=1 / 15, gca=4.0)


def ml(params):
    p = {**ML_BASE, **params}
    minf = lambda v: 0.5 * (1 + np.tanh((v - p["v1"]) / p["v2"]))
    winf = lambda v: 0.5 * (1 + np.tanh((v - p["v3"]) / p["v4"]))
    tauw = lambda v: 1 / np.cosh((v - p["v3"]) / (2 * p["v4"]))
    F = lambda v, w, I: (I - p["gca"] * minf(v) * (v - p["vca"]) - p["gk"] * w * (v - p["vk"]) - p["gl"] * (v - p["vl"])) / p["c"]
    G = lambda v, w: p["phi"] * (winf(v) - w) / tauw(v)

    def fixed_points(I):
        f = lambda v: F(v, winf(v), I)
        vs = np.linspace(-80, 60, 14001)
        fv = f(vs)
        return [brentq(f, vs[k], vs[k + 1]) for k in np.nonzero(fv[:-1] * fv[1:] < 0)[0]]

    return F, G, winf, fixed_points


def _ml_rate(params, I, t_max=8000.0):
    F, G, winf, _ = ml(params)
    s = solve_ivp(lambda t, y: [F(y[0], y[1], I), G(y[0], y[1])], [0, t_max], [-20.0, winf(-20.0)],
                  max_step=1.0, rtol=1e-9, atol=1e-9)
    v, t = s.y[0], s.t
    cr = t[1:][(v[:-1] < 0) & (v[1:] >= 0)]
    cr = cr[cr > t_max / 4]
    return 0.0 if len(cr) < 3 else (len(cr) - 1) / (cr[-1] - cr[0]) * 1000


def test_ml_rest_points():
    """I = 0：Hopf の組は固定点 1 つ（約 −60.9 mV）、SNIC の組は 3 つ（約 −59.5、−9.5、0.2 mV）。"""
    assert [round(v, 1) for v in ml(ML_HOPF)[3](0.0)] == [-60.9]
    assert [round(v, 1) for v in ml(ML_SNIC)[3](0.0)] == [-59.5, -9.5, 0.2]


def test_ml_hopf_onset_finite_frequency():
    """Hopf の組：静止状態は I ≈ 93.9 μA/cm²（約 −25.3 mV）で安定でなくなり、反復発火は約 11 Hz の有限の頻度で始まる。"""
    F, G, winf, fps = ml(ML_HOPF)

    def trace(I):
        v = fps(I)[0]
        w, e = winf(v), 1e-6
        return (F(v + e, w, I) - F(v - e, w, I)) / (2 * e) + (G(v, w + e) - G(v, w - e)) / (2 * e)
    IH = brentq(trace, 60, 120)
    assert abs(IH - 93.86) < 0.05 and abs(fps(IH)[0] - (-25.27)) < 0.05
    assert abs(_ml_rate(ML_HOPF, 95.0, 3000.0) - 11.0) < 0.3
    # 双安定：I = 92 では静止状態の近くからは静止したまま、大きく脱分極させてからは約 10.3 Hz で発火し続ける
    v0 = fps(92.0)[0]
    s = solve_ivp(lambda t, y: [F(y[0], y[1], 92.0), G(y[0], y[1])], [0, 3000], [v0 + 0.5, winf(v0)], max_step=1.0, rtol=1e-9)
    late = s.y[0][s.t > 1500]
    assert late.max() - late.min() < 0.1
    assert abs(_ml_rate(ML_HOPF, 92.0, 3000.0) - 10.3) < 0.2
    # 反復発火が現れるのは約 91.3 から、そのとき約 10 Hz
    assert _ml_rate(ML_HOPF, 91.25, 3000.0) == 0.0 and abs(_ml_rate(ML_HOPF, 91.3, 4000.0) - 10.2) < 0.2


def test_hh_hopf_and_bistability():
    """HH モデルの静止状態は約 9.78 μA/cm²（約 −59.7 mV）の Hopf 分岐で安定でなくなる。8 μA/cm² では静止状態と反復発火が共存する。"""
    def f(y, I):
        V, m, h, n = y
        a = hh.rates(float(V))
        return np.array([I - (120 * m**3 * h * (V - 50) + 36 * n**4 * (V + 77) + 0.3 * (V + 54.387)),
                         a["a_m"] * (1 - m) - a["b_m"] * m, a["a_h"] * (1 - h) - a["b_h"] * h, a["a_n"] * (1 - n) - a["b_n"] * n])

    def rest(I):
        def g(V):
            s = hh.steady(float(V))
            return f([V, s["m"][0], s["h"][0], s["n"][0]], I)[0]
        V = brentq(g, -80, 0)
        s = hh.steady(V)
        return np.array([V, s["m"][0], s["h"][0], s["n"][0]])

    def max_re(I):
        y = rest(I)
        J = np.zeros((4, 4))
        for j in range(4):
            d = np.zeros(4)
            d[j] = 1e-7
            J[:, j] = (f(y + d, I) - f(y - d, I)) / 2e-7
        return max(np.linalg.eigvals(J).real)
    IH = brentq(max_re, 5, 15)
    assert abs(IH - 9.78) < 0.01 and abs(rest(IH)[0] - (-59.65)) < 0.05
    y0 = rest(8.0)
    quiet = solve_ivp(lambda t, y: f(y, 8.0), [0, 300], y0 + np.array([0.1, 0, 0, 0]), max_step=0.05, rtol=1e-8)
    kicked = solve_ivp(lambda t, y: f(y, 8.0), [0, 300], y0 + np.array([30, 0, 0, 0]), max_step=0.05, rtol=1e-8)
    assert quiet.y[0][quiet.t > 150].max() < -59 and kicked.y[0][kicked.t > 150].max() > 25


def test_ml_snic_onset_zero_frequency():
    """SNIC の組：I ≈ 39.96 μA/cm² で安定な固定点が鞍点とぶつかって消え、頻度は 0 から √(I − I_SN) に比例して始まる。"""
    _, _, _, fps = ml(ML_SNIC)
    lo, hi = 39.0, 41.0
    while hi - lo > 1e-5:
        m = (lo + hi) / 2
        if len(fps(m)) >= 3:
            lo = m
        else:
            hi = m
    assert abs(hi - 39.963) < 0.002
    rates = {d: _ml_rate(ML_SNIC, hi + d) for d in (0.1, 0.4)}
    assert rates[0.1] < 2.0  # 0 Hz の近くから
    assert 1.8 < rates[0.4] / rates[0.1] < 2.1  # 電流の差 4 倍で頻度 約 2 倍（平方根の法則）


def test_hh_reduction_h_plus_n():
    """HH の反復発火中、h + n は 0.78〜0.91（平均 約 0.85）で、一定ではないが変動は小さい。
    m = m∞(V)、h = 0.8 − n とした 2 変数のモデルも反復発火するが、発火間隔（約 12 ms と 約 14.7 ms）や頂点（約 47 と 40 mV）は違う。"""
    s = hh.steady(-65.0)
    y0 = [-65.0, s["m"][0], s["h"][0], s["n"][0]]
    stim = lambda t: 10.0 if t >= 10 else 0.0
    full = solve_ivp(hh.rhs, [0, 60], y0, args=(stim,), max_step=0.01, rtol=1e-8, atol=1e-10)
    hn = full.y[2] + full.y[3]
    assert 0.77 < hn.min() < 0.79 and 0.90 < hn.max() < 0.92 and abs(hn.mean() - 0.85) < 0.01

    def red(t, y):
        V, n = y
        a = hh.rates(float(V))
        m = a["a_m"] / (a["a_m"] + a["b_m"])
        h = 0.8 - n
        i_ion = 120 * m**3 * h * (V - 50) + 36 * n**4 * (V + 77) + 0.3 * (V + 54.387)
        return [stim(t) - i_ion, a["a_n"] * (1 - n) - a["b_n"] * n]
    r = solve_ivp(red, [0, 60], [-65.0, s["n"][0]], max_step=0.01, rtol=1e-8, atol=1e-10)
    sp_full = full.t[1:][(full.y[0][:-1] < 0) & (full.y[0][1:] >= 0)]
    sp_red = r.t[1:][(r.y[0][:-1] < 0) & (r.y[0][1:] >= 0)]
    assert abs(np.diff(sp_full).mean() - 14.7) < 0.2 and abs(np.diff(sp_red).mean() - 11.9) < 0.3
    assert abs(full.y[0].max() - 40.3) < 0.2 and abs(r.y[0].max() - 47.4) < 0.3
