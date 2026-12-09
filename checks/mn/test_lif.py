"""数理神経科学 6 章「LIF と発火率モデル」の講義の主張の検算。

LIF の既定パラメータはシミュレーション sim.lif と同じ
（τ_m = 10 ms、R_in = 10 MΩ、E_L = V_reset = −65 mV、V_th = −50 mV、t_ref = 2 ms）。
適応つき LIF と発火率モデルも、ここで計算し直した値だけを本文に書く。
"""
import math

import numpy as np
import sympy as sp
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

TAU, R, EL, VTH, VR, TREF = 10.0, 10.0, -65.0, -50.0, -65.0, 2.0
DV = VTH - EL  # 15 mV


def isi(I, tref=TREF, vr=VR):
    """一定電流 I [nA] のときの発火間隔 [ms]。発火しなければ inf。"""
    vinf = EL + R * I
    if vinf <= VTH:
        return math.inf
    return tref + TAU * math.log((vinf - vr) / (vinf - VTH))


def rate(I, **kw):
    """発火頻度 [Hz]。"""
    return 1000.0 / isi(I, **kw)


# ---------------- 1 項：LIF の f-I 曲線 ----------------

def test_rheobase_and_reference_rates():
    """レオベース I_rh = (V_th − E_L)/R_in = 1.5 nA。1.6 nA で 33.6 Hz、2 nA で 63.0 Hz、3 nA で 112.0 Hz。"""
    assert DV / R == 1.5
    assert rate(1.5) == 0 or math.isinf(isi(1.5))
    assert round(rate(1.6), 1) == 33.6
    assert round(rate(2.0), 1) == 63.0
    assert round(rate(3.0), 1) == 112.0
    assert round(rate(5.0), 1) == 179.6


def test_isi_formula_symbolic():
    """V(t) = V∞ + (V_reset − V∞) e^{−t/τ} が V_th に届く時刻は τ ln((V∞ − V_reset)/(V∞ − V_th))。"""
    t, tau, vinf, vr, vth = sp.symbols('t tau V_inf V_r V_th', positive=True)
    T = tau * sp.log((vinf - vr) / (vinf - vth))
    V = vinf + (vr - vinf) * sp.exp(-t / tau)
    assert sp.simplify(V.subs(t, T) - vth) == 0


def test_logarithmic_onset_near_rheobase():
    """t_ref = 0、V_reset = E_L のとき I = I_rh(1 + e) で f = 1/(τ ln((1+e)/e)) ≈ 1/(τ ln(1/e))。
    e = 10⁻² で約 21.7 Hz、10⁻⁴ でも約 10.9 Hz。f は 0 に対数的にしか近づかず、傾き df/dI は I_rh で無限大。"""
    for e, expect in [(1e-2, 21.7), (1e-4, 10.9)]:
        f = rate(1.5 * (1 + e), tref=0.0)
        assert round(f, 1) == expect
        assert abs(f - 1000 / (TAU * math.log(1 / e))) / f < 3e-3
    e = sp.symbols('e', positive=True)
    f = 1 / sp.log((1 + e) / e)
    assert sp.limit(sp.diff(f, e), e, 0, '+') == sp.oo


def test_high_current_asymptotes():
    """t_ref = 0 では f ≈ R I/(τ ΔV) − 1/(2τ)（直線に近づく）。t_ref > 0 では f → 1/t_ref = 500 Hz。"""
    for I in [10.0, 20.0, 50.0]:
        f0 = rate(I, tref=0.0)
        lin = 1000 * (R * I / (TAU * DV) - 1 / (2 * TAU))
        assert abs(f0 - lin) < 2.0
    assert round(rate(20.0), 0) == 360
    assert round(rate(100.0), 0) == 465
    assert rate(1e6) < 500 and rate(1e6) > 499
    # 記号計算でも漸近形を確かめる
    x, tau, r, dv = sp.symbols('x tau R DeltaV', positive=True)
    f = 1 / (tau * sp.log(r / (r - dv * x)))  # x = 1/I
    ser = sp.series(f, x, 0, 1).removeO()
    assert sp.simplify(ser - (r / (dv * tau * x) - 1 / (2 * tau))) == 0


def test_tref_matters_at_high_rates_only():
    """2 nA では t_ref の有無で 72.1 Hz → 63.0 Hz、20 nA では 1283 Hz → 360 Hz。"""
    assert round(rate(2.0, tref=0.0), 1) == 72.1
    assert round(rate(20.0, tref=0.0), 0) == 1283


def test_reset_above_rest_shortens_isi():
    """V_reset = −55 mV にすると、レオベースは 1.5 nA のまま、2 nA の発火頻度は 63.0 Hz から 112.0 Hz に上がる。"""
    assert round(rate(2.0, vr=-55.0), 1) == 112.0
    assert math.isinf(isi(1.5, vr=-55.0))


def test_fi_slope_at_2nA():
    """2 nA での f-I 曲線の傾きは約 59.6 Hz/nA。"""
    h = 1e-6
    s = (rate(2 + h) - rate(2 - h)) / (2 * h)
    assert round(s, 1) == 59.6


# ---------------- 2 項：不応期と適応 ----------------

B_ADAPT, TAU_W = 0.1, 100.0  # 発火ごとに適応電流が 0.1 nA 増え、100 ms で減衰


def _next_spike(I, w0):
    """直前のスパイク直後（w = w0）から次のスパイクまでの間隔と、その直後の w を厳密に求める。
    不応期のあいだ V = V_reset、w は減衰。その後は
    τ V' = −(V − E_L) + R(I − w1 e^{−t/τ_w}) の解析解 V = V∞ + A e^{−t/τ} + C e^{−t/τ_w}。"""
    w1 = w0 * math.exp(-TREF / TAU_W)
    C = -R * w1 / (1 - TAU / TAU_W)
    vinf = EL + R * I
    A = VR - vinf - C

    def V(t):
        return vinf + A * math.exp(-t / TAU) + C * math.exp(-t / TAU_W)

    ts = np.linspace(0, 500, 50001)
    vs = vinf + A * np.exp(-ts / TAU) + C * np.exp(-ts / TAU_W)
    idx = int(np.argmax(vs >= VTH))
    if vs[idx] < VTH:
        return None
    tc = brentq(lambda t: V(t) - VTH, ts[idx - 1], ts[idx], xtol=1e-12)
    return TREF + tc, w1 * math.exp(-tc / TAU_W) + B_ADAPT


def adaptive_isis(I, n=300):
    w = B_ADAPT  # 最初のスパイク直後
    out = []
    for _ in range(n):
        r = _next_spike(I, w)
        if r is None:
            break
        d, w = r
        out.append(d)
    return np.array(out)


def test_adaptation_first_and_steady_rates():
    """b = 0.1 nA、τ_w = 100 ms。最初の発火間隔の逆数と定常の発火頻度：
    2 nA で 57.6 → 37.8 Hz、3 nA で 108.0 → 76.8 Hz、5 nA で 177.0 → 137.0 Hz（適応なしは 63.0 / 112.0 / 179.6 Hz）。"""
    table = {2.0: (57.6, 37.8), 3.0: (108.0, 76.8), 5.0: (177.0, 137.0)}
    for I, (f1, fss) in table.items():
        d = adaptive_isis(I)
        assert round(1000 / d[0], 1) == f1
        assert round(1000 / d[-1], 1) == fss
        assert abs(d[-1] - d[-2]) < 1e-6  # 定常に達している
        assert np.all(np.diff(d) > -1e-9)  # 間隔は単調に延びる


def test_adaptation_mean_field_estimate():
    """平均場の近似 f = F(I − b τ_w f) は 2 nA で 36.8 Hz（厳密 37.8 Hz）、5 nA で 136.6 Hz（厳密 137.0 Hz）。
    w が 1 周期のあいだに揺れるぶん、少し低めに出る。"""
    for I, expect, exact in [(2.0, 36.8, 37.8), (5.0, 136.6, 137.0)]:
        fsc = brentq(lambda f: f - rate(I - B_ADAPT * TAU_W * f / 1000), 1e-6, 499)
        assert round(fsc, 1) == expect
        assert fsc < exact


def test_adaptation_euler_crosscheck():
    """厳密解の定常間隔を、細かい刻みの Euler 法（Δt = 0.002 ms）でも確かめる（2 nA）。"""
    dt, T = 0.002, 1200.0
    V, w, refend, spikes = EL, 0.0, -1.0, []
    for k in range(int(T / dt)):
        t = k * dt
        if t < refend:
            V = VR
        else:
            V += dt * (-(V - EL) + R * (2.0 - w)) / TAU
        w -= dt * w / TAU_W
        if V >= VTH:
            spikes.append(t)
            V, refend = VR, t + TREF
            w += B_ADAPT
    d = np.diff(spikes)
    assert abs(d[-1] - adaptive_isis(2.0)[-1]) < 0.05


# ---------------- 3 項：発火率モデル ----------------

W, TH, K, TAU_R = 8.0, 4.0, 1.0, 10.0


def phi(x):
    return 1 / (1 + np.exp(-(x - TH) / K))


def fixed_points(I):
    g = lambda r: phi(W * r + I) - r  # noqa: E731
    rs = np.linspace(1e-9, 1 - 1e-9, 200000)
    gs = g(rs)
    roots = [brentq(g, rs[i], rs[i + 1]) for i in np.where(np.sign(gs[:-1]) != np.sign(gs[1:]))[0]]
    return [(r, W * phi(W * r + I) * (1 - phi(W * r + I)) / K) for r in roots]


def test_rate_model_bistability():
    """w = 8、θ = 4、k = 1。I = 0 で r ≈ 0.021（安定）、0.5（不安定）、0.979（安定）。
    安定性は w φ'(x) < 1 で決まる（I = 0 の両端で 0.166、中央で 2）。"""
    fps = fixed_points(0.0)
    rs = [round(r, 3) for r, _ in fps]
    assert rs == [0.021, 0.5, 0.979]
    slopes = [round(s, 3) for _, s in fps]
    assert slopes == [0.166, 2.0, 0.166]
    assert len(fixed_points(1.0)) == 3 and len(fixed_points(-1.0)) == 3
    assert len(fixed_points(2.0)) == 1 and len(fixed_points(-2.0)) == 1


def test_rate_model_saddle_node_range():
    """鞍点–結節分岐は φ(1 − φ) = k/w となる点。φ = (1 ± 1/√2)/2 で I_SN = ±1.066。"""
    p = sp.symbols('p')
    sols = sp.solve(sp.Eq(p * (1 - p), sp.Rational(1, 8)), p)
    assert set(sp.nsimplify(s) for s in sols) == {sp.Rational(1, 2) - sp.sqrt(2) / 4, sp.Rational(1, 2) + sp.sqrt(2) / 4}
    for s in sols:
        pv = float(s)
        x = TH + K * math.log(pv / (1 - pv))
        I = x - W * pv
        assert round(abs(I), 3) == 1.066


def test_rate_model_pulse_switch():
    """I = 0 の低い状態から振幅 2 のパルスを入れて高い状態へ切り替えるには、約 22.4 ms 以上必要（τ_r = 10 ms）。
    振幅 3 なら約 11.2 ms、1.5 なら約 44.9 ms。境目はパルス終了時に r が不安定固定点 0.5 を越えるかどうか。"""
    r_lo = brentq(lambda r: phi(W * r) - r, 0, 0.3)

    def end_state(D, amp):
        s = solve_ivp(lambda t, r: (-r + phi(W * r + amp)) / TAU_R, [0, D], [r_lo], rtol=1e-10, atol=1e-12)
        return s.y[0, -1]

    for amp, expect in [(2.0, 22.4), (3.0, 11.2), (1.5, 44.9)]:
        Dc = brentq(lambda D: end_state(D, amp) - 0.5, 0.5, 200, xtol=1e-8)
        assert round(Dc, 1) == expect


def test_linear_rate_model_step_response():
    """線形の発火率モデル τ_r dr/dt = −r + r∞ では、ステップ入力後 τ_r で差の 63.2 %、3τ_r で 95.0 % に近づく。"""
    assert round(1 - math.exp(-1), 3) == 0.632
    assert round(1 - math.exp(-3), 3) == 0.950
