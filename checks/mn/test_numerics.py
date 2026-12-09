"""数理神経科学 4 章「数値解法」の講義の主張の検算。

数値はすべてこのファイルで計算し直す。HH モデルは講義 3 章の式（checks/hh_reference.py）を使い、
公開中のシミュレーション（JS）の刻み幅の上限の式は src/lib/sim/hh.mjs と同じ式を書き写して確かめる。
"""
import math
import sys
from pathlib import Path

import numpy as np
import sympy as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hh_reference as hh  # noqa: E402

TAU = 20.0


def euler_passive(dt, T=20.0, tau=TAU):
    """w' = −w/τ、w(0) = 1 を Euler 法で解いた t = T の値（正規化した受動膜）。"""
    return (1 - dt / tau) ** round(T / dt)


def rk4_factor(z):
    return 1 + z + z**2 / 2 + z**3 / 6 + z**4 / 24


def rk4_passive(dt, T=20.0, tau=TAU):
    return rk4_factor(-dt / tau) ** round(T / dt)


# ---------------- 1 項：誤差と次数 ----------------

def test_euler_local_error_is_second_order():
    """1 ステップの誤差（局所打ち切り誤差）は Δt²/2·y'' + O(Δt³)。"""
    t, dt, tau = sp.symbols("t Delta_t tau", positive=True)
    y = sp.exp(-t / tau)
    exact = y.subs(t, t + dt)
    euler = y + dt * sp.diff(y, t)
    local = sp.series(exact - euler, dt, 0, 3).removeO()
    assert sp.simplify(local - dt**2 / 2 * sp.diff(y, t, 2)) == 0


def test_euler_global_error_first_order_example():
    """講義の例：τ = 20 ms、t = 20 ms で Euler 法の誤差は Δt = 1 で 9.39e-3、0.5 で 4.65e-3（比 ≈ 2）。"""
    ex = math.exp(-1)
    e1, e2, e4 = (abs(euler_passive(d) - ex) for d in (1.0, 0.5, 0.25))
    assert abs(e1 - 9.39e-3) < 1e-5 and abs(e2 - 4.65e-3) < 1e-5
    assert abs(euler_passive(1.0) - 0.3585) < 1e-4
    assert 1.9 < e1 / e2 < 2.1 and 1.9 < e2 / e4 < 2.1


def test_rk4_factor_matches_taylor_to_fourth_order():
    """線形の試験方程式で RK4 の 1 ステップの倍率は e^z の 4 次までのテイラー展開。"""
    z, lam, h = sp.symbols("z lambda h")
    y0 = 1
    f = lambda y: lam * y
    k1 = f(y0)
    k2 = f(y0 + h / 2 * k1)
    k3 = f(y0 + h / 2 * k2)
    k4 = f(y0 + h * k3)
    y1 = sp.expand(y0 + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4))
    assert sp.simplify(y1.subs(lam * h, z) - rk4_factor(z)) == 0 or sp.simplify(y1 - rk4_factor(lam * h)) == 0
    assert sp.simplify(sp.series(sp.exp(z), z, 0, 5).removeO() - rk4_factor(z)) == 0


def test_rk4_global_error_fourth_order_example():
    """講義の例：RK4 の誤差は Δt = 1 で 2.00e-8、0.5 で 1.22e-9（比 ≈ 16）。"""
    ex = math.exp(-1)
    e1, e2, e4 = (abs(rk4_passive(d) - ex) for d in (1.0, 0.5, 0.25))
    assert abs(e1 - 2.00e-8) < 5e-10 and abs(e2 - 1.22e-9) < 5e-11
    assert 15 < e1 / e2 < 17 and 15 < e2 / e4 < 17
    # 同じ Δt = 1 で Euler 法より 5 桁以上小さい
    assert abs(euler_passive(1.0) - ex) / e1 > 1e5


def test_observed_order_from_halving():
    """p ≈ log₂(E(Δt)/E(Δt/2))。正解がなくても 3 つの刻み幅の差の比から求められる。"""
    ys = [euler_passive(d) for d in (1.0, 0.5, 0.25)]
    p_euler = math.log2(abs(ys[0] - ys[1]) / abs(ys[1] - ys[2]))
    ys = [rk4_passive(d) for d in (2.0, 1.0, 0.5)]
    p_rk4 = math.log2(abs(ys[0] - ys[1]) / abs(ys[1] - ys[2]))
    assert abs(p_euler - 1) < 0.05 and abs(p_rk4 - 4) < 0.1


def _rk4_step_input(dt, ton, T=2.0, hold=False):
    """τ w' = −w + u(t)（τ = 1、u は t ≥ t_on で 1）を RK4 で解く。hold=True なら入力をステップの間一定に保つ。"""
    w = 0.0
    for k in range(int(round(T / dt))):
        t = k * dt
        if hold:
            u0 = 1.0 if t >= ton - 1e-12 else 0.0
            g = lambda tt, ww: -ww + u0
        else:
            g = lambda tt, ww: -ww + (1.0 if tt >= ton else 0.0)
        k1 = g(t, w)
        k2 = g(t + dt / 2, w + dt / 2 * k1)
        k3 = g(t + dt / 2, w + dt / 2 * k2)
        k4 = g(t + dt, w + dt * k3)
        w += dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return w


def test_discontinuous_input_lowers_observed_order():
    """入力の切り替え時刻が格子点に乗らないと、RK4 でも誤差は Δt の 1 乗程度でしか減らない
    （切り替えが格子のどこに入るかで誤差は上下する）。入力をステップの間一定に保ち、切り替えを格子点に乗せれば 4 次。"""
    ex = 1 - math.exp(-(2.0 - 0.55))
    dts = [0.15 / 2**k for k in range(4)]  # 0.55/Δt = 3.67, 7.33, 14.67, 29.33：どの格子点にも乗らない
    errs = [abs(_rk4_step_input(d, 0.55) - ex) for d in dts]
    orders = [math.log2(a / b) for a, b in zip(errs, errs[1:])]
    assert all(0.8 < p < 1.3 for p in orders), orders
    assert errs[-1] > 1e-3  # Δt ≈ 0.019 でも 1e-3 を超える（4 次なら 1e-8 程度のはず）
    ex2 = 1 - math.exp(-1.5)
    errs2 = [abs(_rk4_step_input(d, 0.5, hold=True) - ex2) for d in (0.1, 0.05, 0.025)]
    orders2 = [math.log2(a / b) for a, b in zip(errs2, errs2[1:])]
    assert all(3.9 < p < 4.2 for p in orders2), orders2


# ---------------- 2 項：安定性と硬さ ----------------

def test_euler_stability_condition():
    """w' = λw（λ = −1/τ）で Euler 法の倍率 1 + λΔt。|1 + λΔt| < 1 ⇔ 0 < Δt < 2τ。τ < Δt < 2τ では符号が交互に変わりながら減衰。"""
    tau = 10.0
    g = lambda dt: 1 - dt / tau
    assert abs(g(19.9)) < 1 and abs(g(20.1)) > 1 and g(20.0) == -1
    assert g(15) == -0.5 and 0 < g(5) < 1
    # 発散は「符号が毎ステップ変わりながら大きくなる」形で現れる
    w = [1.0]
    for _ in range(6):
        w.append(w[-1] * g(25.0))
    assert all(a * b < 0 for a, b in zip(w, w[1:])) and abs(w[-1]) > 2


def test_rk4_real_stability_limit():
    """RK4 の実軸上の安定限界は z ≈ −2.785。"""
    from scipy.optimize import brentq
    zc = brentq(lambda z: abs(rk4_factor(z)) - 1, -3.0, -2.5)
    assert abs(zc - (-2.7853)) < 1e-3
    assert all(abs(rk4_factor(z)) < 1 for z in np.linspace(-2.78, -1e-6, 200))


def test_backward_euler_unconditionally_stable():
    """後退 Euler 法の倍率 1/(1 − z) は z < 0 で常に 0 と 1 の間（符号も変わらない）。1 次の精度。"""
    for z in (-1e-3, -0.5, -2, -10, -1e3, -1e6):
        g = 1 / (1 - z)
        assert 0 < g < 1
    z = sp.symbols("z")
    err = sp.series(1 / (1 - z) - sp.exp(z), z, 0, 3).removeO()
    assert sp.simplify(err - z**2 / 2) == 0  # 局所誤差は z² の次数 → 大域 1 次


def _jacobian(y, I):
    def f(y):
        V, m, h, n = y
        a = hh.rates(float(V))
        i_ion = 120 * m**3 * h * (V - 50) + 36 * n**4 * (V + 77) + 0.3 * (V + 54.387)
        return np.array([I - i_ion, a["a_m"] * (1 - m) - a["b_m"] * m,
                         a["a_h"] * (1 - h) - a["b_h"] * h, a["a_n"] * (1 - n) - a["b_n"] * n])
    J = np.zeros((4, 4))
    for j in range(4):
        d = np.zeros(4)
        d[j] = 1e-6 * max(1.0, abs(y[j]))
        J[:, j] = (f(y + d) - f(y - d)) / (2 * d[j])
    return J, f


def test_hh_eigenvalues_at_rest():
    """静止状態の固有値は約 −4.68、−0.20 ± 0.38i、−0.12 /ms。最も速いものと遅いものの比は約 39。"""
    s = hh.steady(-65.0)
    y = np.array([-65.0, s["m"][0], s["h"][0], s["n"][0]])
    lam = np.linalg.eigvals(_jacobian(y, 0.0)[0])
    re = sorted(lam.real)
    assert abs(re[0] - (-4.68)) < 0.02 and abs(re[-1] - (-0.12)) < 0.01
    assert any(abs(l.imag - 0.383) < 0.005 for l in lam)
    assert abs(max(abs(lam)) / min(abs(lam)) - 39) < 1


def _rk4_hh(dt, amp=10.0, T=100.0, track=False):
    s = hh.steady(-65.0)
    y = np.array([-65.0, s["m"][0], s["h"][0], s["n"][0]])
    traj = []
    for k in range(int(round(T / dt))):
        I = amp if k * dt >= 10 else 0.0
        f = _jacobian(y, I)[1]
        if track:
            traj.append((k * dt, y.copy(), I))
        k1 = f(y)
        k2 = f(y + dt / 2 * k1)
        k3 = f(y + dt / 2 * k2)
        k4 = f(y + dt * k3)
        y = y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        if not np.all(np.isfinite(y)) or abs(y[0]) > 500 or np.any(y[1:] < -0.01) or np.any(y[1:] > 1.01):
            return False, traj
    return True, traj


def test_hh_stiffness_during_upstroke_and_actual_limit():
    """立ち上がりで最大の固有値は約 −36 /ms（静止時の最遅の約 300 倍）。RK4 の予測限界 2.785/36 ≈ 0.077 ms、
    実際に 10 μA/cm² の計算が発散し始めるのは約 0.09 ms。"""
    ok, traj = _rk4_hh(0.01, T=40.0, track=True)
    assert ok
    worst = max((max(abs(np.linalg.eigvals(_jacobian(y, I)[0]))), t, y[0]) for t, y, I in traj)
    assert abs(worst[0] - 36.4) < 0.5 and 12.0 < worst[1] < 12.6 and worst[2] > 20
    assert abs(2.785 / worst[0] - 0.077) < 0.002
    assert abs(worst[0] / 0.1207 - 300) < 10
    assert _rk4_hh(0.085)[0] and not _rk4_hh(0.095)[0]


def test_simulation_step_limit_formula():
    """シミュレーションの上限 2/((ḡ_Na + ḡ_K + g_L)/C_m + 40)。標準値で 0.0102 ms、ḡ_Na = 300 で 0.00531 ms。
    ゲートの α + β は −100〜+50 mV で最大約 28 /ms（m、−100 mV）なので 40 は余裕を見た値。"""
    limit = lambda gna, gk=36.0, gl=0.3, c=1.0: 2.0 / ((gna + gk + gl) / c + 40)
    assert abs(limit(120) - 0.0102) < 1e-4 and abs(limit(300) - 0.005315) < 1e-5
    worst = max(hh.rates(float(v))["a_m"] + hh.rates(float(v))["b_m"] for v in np.arange(-100, 50.001, 0.1))
    assert abs(worst - 28.0) < 0.1
    # 実際の限界（約 0.09 ms）より 8〜9 倍小さい安全側の値
    assert 8 < 0.09 / limit(120) < 9.5
    # 同じ式が実装にあることを確かめる
    src = (Path(__file__).resolve().parents[2] / "src/lib/sim/hh.mjs").read_text(encoding="utf-8")
    assert "(p.g_Na + p.g_K + p.g_L) / p.C_m + 40" in src and "return 2.0 / lambda" in src


# ---------------- 3 項：刻み幅の選び方と検証 ----------------

def test_richardson_extrapolation_example():
    """2 章の Euler 法の例：Δt = 1 で −63.4400、0.5 で −63.4590、外挿 2y(Δt/2) − y(Δt) = −63.4780（正解 −63.4774）。"""
    def eul(dt):
        v = -65.0
        for _ in range(int(round(2.0 / dt))):
            v = v + dt / 20 * (-(v + 65) + 16)
        return v
    y1, y2 = eul(1.0), eul(0.5)
    ex = -65 + 16 * (1 - math.exp(-0.1))
    rich = 2 * y2 - y1
    assert abs(y1 - (-63.44)) < 1e-9 and abs(y2 - (-63.4590)) < 1e-4 and abs(rich - (-63.4780)) < 1e-4
    assert abs(ex - (-63.4774)) < 1e-4
    assert abs(y2 - ex) > 0.018 and abs(rich - ex) < 0.0007
    # 誤差の見積もり (y2 − y1)/(2^p − 1) は実際の誤差と符号・大きさがほぼ合う
    assert abs((y2 - y1) - (ex - y2)) < 0.001


def test_peak_sampling_error():
    """格子点の上で最大値を拾うと、積分の誤差とは別に頂点を取りこぼす。Δt = 0.08 ms では約 2 mV 低く出る。"""
    peaks = {}
    for dt in (0.01, 0.08):
        s = hh.steady(-65.0)
        y = np.array([-65.0, s["m"][0], s["h"][0], s["n"][0]])
        vmax = -1e9
        for k in range(int(round(20 / dt))):
            I = 10.0 if k * dt >= 10 else 0.0
            f = _jacobian(y, I)[1]
            k1 = f(y); k2 = f(y + dt / 2 * k1); k3 = f(y + dt / 2 * k2); k4 = f(y + dt * k3)
            y = y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            vmax = max(vmax, y[0])
        peaks[dt] = vmax
    assert abs(peaks[0.01] - 40.26) < 0.01 and 1.5 < peaks[0.01] - peaks[0.08] < 2.5


def test_linear_interpolation_crossing():
    """閾値交差時刻の線形補間：(12.30, −50.8) と (12.31, −49.6) から −50 mV の交差は 12.3067 ms。
    滑らかな解なら補間の誤差は Δt² の程度。"""
    t0, t1, v0, v1 = 12.30, 12.31, -50.8, -49.6
    tc = t0 + (t1 - t0) * (-50 - v0) / (v1 - v0)
    assert abs(tc - 12.306667) < 1e-6
    # 誤差の上界は Δt² に比例：|誤差| ≤ max|v''|/(8 min|v'|) · Δt²（交差が区間のどこにあるかで実際の誤差は上下する）
    def cross(dt):
        ts = np.arange(0, 1.5, dt)
        vs = np.sin(ts)
        k = np.nonzero((vs[:-1] < 0.5) & (vs[1:] >= 0.5))[0][0]
        return ts[k] + dt * (0.5 - vs[k]) / (vs[k + 1] - vs[k]), ts[k]
    for d in (0.07, 0.035, 0.0175, 0.01, 0.003):
        tc, t0 = cross(d)
        vpp = max(abs(math.sin(t)) for t in np.linspace(t0, t0 + d, 50))
        vp = min(abs(math.cos(t)) for t in np.linspace(t0, t0 + d, 50))
        assert abs(tc - math.asin(0.5)) <= 1.05 * vpp / (8 * vp) * d**2


def test_gate_bounds_are_invariant():
    """正確な解では 0 ≤ m, h, n ≤ 1 が保たれる（境界で右辺が内向き）。外に出たら数値誤差のしるし。"""
    for v in np.linspace(-100, 50, 31):
        a = hh.rates(float(v))
        for g in "mhn":
            assert a["a_" + g] * (1 - 0) - a["b_" + g] * 0 >= 0  # x = 0 で dx/dt ≥ 0
            assert a["a_" + g] * (1 - 1) - a["b_" + g] * 1 <= 0  # x = 1 で dx/dt ≤ 0


def test_rk4_stage_formulas():
    """講義 1 項の導出：線形の方程式で k2・k3・k4 の式。"""
    z, lam, y, h = sp.symbols("z lambda y h")
    k1 = lam * y
    k2 = lam * (y + h / 2 * k1)
    k3 = lam * (y + h / 2 * k2)
    k4 = lam * (y + h * k3)
    for k, expect in ((k2, lam * y * (1 + z / 2)), (k3, lam * y * (1 + z / 2 + z**2 / 4)),
                      (k4, lam * y * (1 + z + z**2 / 2 + z**3 / 4))):
        assert sp.simplify(sp.expand(k).subs(h, z / lam) - expect) == 0
