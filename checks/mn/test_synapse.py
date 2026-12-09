"""数理神経科学 8 章「シナプスと小回路」の講義の主張の検算。

受動膜は 6 章の LIF と同じ（τ_m = 10 ms、R_in = 10 MΩ → C = 1 nF、g_L = 100 nS、E_L = −65 mV）。
コンダクタンスは μS、電流は nA、電位は mV、時間は ms。
"""
import math

import numpy as np
import sympy as sp
from scipy.integrate import solve_ivp

C, GL, EL = 1.0, 0.1, -65.0
TR, TD = 0.5, 5.0


def _peak_time(tr, td):
    return tr * td / (td - tr) * math.log(td / tr)


PK = math.exp(-_peak_time(TR, TD) / TD) - math.exp(-_peak_time(TR, TD) / TR)


def g_syn(t, gmax):
    """立ち上がり 0.5 ms・減衰 5 ms の差の指数関数。最大値が gmax になるよう規格化。"""
    return gmax / PK * (math.exp(-t / TD) - math.exp(-t / TR))


def psp(gmax, esyn, g_tonic=0.0, current_based=False):
    """シナプス後電位の極値（静止膜電位からの差 [mV]）とその時刻 [ms]。"""
    if current_based:
        rhs = lambda t, V: [(-(GL + g_tonic) * (V[0] - EL) - g_syn(t, gmax) * (EL - esyn)) / C]  # noqa: E731
    else:
        rhs = lambda t, V: [(-(GL + g_tonic) * (V[0] - EL) - g_syn(t, gmax) * (V[0] - esyn)) / C]  # noqa: E731
    s = solve_ivp(rhs, [0, 80], [EL], max_step=0.005, rtol=1e-10, atol=1e-12)
    dv = s.y[0] - EL
    i = int(np.argmax(np.abs(dv)))
    return dv[i], s.t[i]


# ---------------- 1 項：シナプス電流のモデル ----------------


def test_difference_of_exponentials_peak():
    """t_peak = τ_r τ_d/(τ_d − τ_r) ln(τ_d/τ_r)。0.5 ms・5 ms では 1.28 ms、規格化の係数は 1.435。"""
    t, tr, td = sp.symbols('t tau_r tau_d', positive=True)
    f = sp.exp(-t / td) - sp.exp(-t / tr)
    tp = sp.solve(sp.diff(f, t), t)[0]
    assert sp.simplify(tp - tr * td / (td - tr) * sp.log(td / tr)) == 0
    assert round(_peak_time(TR, TD), 2) == 1.28
    assert round(1 / PK, 3) == 1.435


def test_alpha_function_peak():
    """α 関数 (t/τ) e^{1 − t/τ} は t = τ で最大値 1。"""
    t, tau = sp.symbols('t tau', positive=True)
    a = t / tau * sp.exp(1 - t / tau)
    assert sp.solve(sp.diff(a, t), t) == [tau]
    assert sp.simplify(a.subs(t, tau)) == 1


def test_nmda_magnesium_block():
    """Jahr–Stevens の式 B(V) = 1/(1 + [Mg]/3.57 · e^{−0.062 V})、[Mg] = 1 mM：
    −80 mV で 0.024、−65 mV で 0.060、−40 mV で 0.23、−20 mV で 0.51、0 mV で 0.78。"""
    B = lambda V: 1 / (1 + 1 / 3.57 * math.exp(-0.062 * V))  # noqa: E731
    assert [round(B(V), 3) for V in (-80, -65)] == [0.024, 0.060]
    assert [round(B(V), 2) for V in (-40, -20, 0)] == [0.23, 0.51, 0.78]


def test_epsp_sizes_conductance_vs_current():
    """AMPA 型（E = 0 mV）：1 nS で 0.21 mV、10 nS で 2.05 mV（電流で近似すると 2.09 mV）、
    50 nS で 9.43 mV（電流近似 10.46 mV）。頂点は約 7.4 ms。駆動力が減るぶんコンダクタンス型は小さい。"""
    assert round(psp(0.001, 0.0)[0], 2) == 0.21
    v10, t10 = psp(0.01, 0.0)
    assert round(v10, 2) == 2.05 and round(t10, 1) == 7.4
    assert round(psp(0.01, 0.0, current_based=True)[0], 2) == 2.09
    assert round(psp(0.05, 0.0)[0], 2) == 9.43
    assert round(psp(0.05, 0.0, current_based=True)[0], 2) == 10.46


def test_inhibition_hyperpolarizing_and_shunting():
    """GABA_A（10 nS）：E = −80 mV なら −0.47 mV の IPSP、E = −65 mV（静止膜電位と同じ）なら電位は動かない。
    一定の抑制性コンダクタンスを 100 nS・300 nS 加えると、10 nS の EPSP は 2.05 → 1.51 → 1.02 mV、
    頂点も 7.4 → 5.5 → 4.0 ms と早まる。"""
    assert round(psp(0.01, -80.0)[0], 2) == -0.47
    assert abs(psp(0.01, -65.0)[0]) < 1e-9
    vals = [psp(0.01, 0.0, g_tonic=g) for g in (0.0, 0.1, 0.3)]
    assert [round(v, 2) for v, _ in vals] == [2.05, 1.51, 1.02]
    assert [round(t, 1) for _, t in vals] == [7.4, 5.5, 4.0]


# ---------------- 2 項：短期可塑性 ----------------


def depression_steady(U, tau_rec, r):
    """規則的な頻度 r [Hz] での定常の x（スパイク直前の利用可能な資源）。"""
    e = math.exp(-1000 / r / tau_rec)
    return (1 - e) / (1 - (1 - U) * e)


def train(U, tau_f, tau_rec, r, n=40):
    """スパイク列に対する相対的な応答 u x。放出には増加前の u を使い、放出後に u ← u + U(1 − u)。"""
    D = 1000 / r
    u, x, out = U, 1.0, []
    for _ in range(n):
        out.append(u * x)
        x -= u * x
        x = 1 - (1 - x) * math.exp(-D / tau_rec)
        u_after = u + U * (1 - u)
        u = U + (u_after - U) * math.exp(-D / tau_f) if tau_f > 0 else U
    return np.array(out)


def test_depression_steady_state_formula():
    """x_ss = (1 − e^{−Δ/τ})/(1 − (1 − U)e^{−Δ/τ})。U = 0.5、τ_rec = 800 ms：
    最初の応答に対する定常の比は 1 Hz で 0.83、10 Hz で 0.21、20 Hz で 0.11、40 Hz で 0.060。"""
    for r, ratio in [(1, 0.83), (10, 0.21), (20, 0.11), (40, 0.060)]:
        assert round(depression_steady(0.5, 800, r), 2 if r < 40 else 3) == ratio
    seq = train(0.5, 0, 800, 20)
    assert abs(seq[-1] / seq[0] - depression_steady(0.5, 800, 20)) < 1e-6
    assert round(seq[1] / seq[0], 2) == 0.53


def test_depression_transmitted_rate_saturates():
    """1 秒あたりに伝わる量 r U x_ss は 10 Hz で 1.05、20 Hz で 1.14、100 Hz で 1.23 と、
    上限 1/τ_rec = 1.25 /s に近づく（頻度をそれ以上上げても伝わる量はほぼ増えない）。"""
    got = [round(r * 0.5 * depression_steady(0.5, 800, r), 2) for r in (10, 20, 100)]
    assert got == [1.05, 1.14, 1.23]
    r = sp.symbols('r', positive=True)
    U, tau = sp.Rational(1, 2), sp.Rational(4, 5)  # τ_rec = 0.8 s
    e = sp.exp(-1 / (r * tau))
    expr = r * U * (1 - e) / (1 - (1 - U) * e)
    assert sp.limit(expr, r, sp.oo) == 1 / tau


def test_facilitation_train():
    """U = 0.1、τ_f = 500 ms、τ_rec = 100 ms、20 Hz：2 発目は 1 発目の 1.70 倍、5 発目で 2.51 倍、定常で 2.94 倍。"""
    seq = train(0.1, 500, 100, 20, n=200)
    rel = seq / seq[0]
    assert round(rel[1], 2) == 1.70
    assert round(rel[4], 2) == 2.51
    assert round(rel[-1], 2) == 2.94
    assert abs(rel[-1] - rel[-2]) < 1e-9


# ---------------- 3 項：興奮・抑制回路 ----------------

WEE, WEI, WIE, WII, TE, TI = 2.0, 2.5, 3.0, 1.0, 10.0, 5.0


def jac(wee=WEE):
    return np.array([[(wee - 1) / TE, -WEI / TE], [WIE / TI, -(1 + WII) / TI]])


def test_ei_linear_stability_and_oscillation():
    """w_EE = 2、w_EI = 2.5、w_IE = 3、w_II = 1、τ_E = 10 ms、τ_I = 5 ms：
    固有値 −0.15 ± 0.296i /ms。減衰の時定数 6.7 ms、減衰振動の周波数 約 47 Hz。"""
    ev = np.linalg.eigvals(jac())
    assert np.allclose(sorted(ev.real), [-0.15, -0.15])
    assert round(abs(ev[0].imag), 3) == 0.296
    assert round(-1 / ev[0].real, 1) == 6.7
    assert round(abs(ev[0].imag) / (2 * math.pi) * 1000) == 47


def test_inhibition_stabilized_paradox():
    """E だけでは不安定（(w_EE − 1)/τ_E > 0）だが、全体は安定（ISN）。I への入力を増やすと、
    定常状態で I は 0.18 下がり（逆説的効果）、E は 0.45 下がる。w_EE = 0.5（ISN でない）では I は 0.059 上がる。"""
    assert (WEE - 1) / TE > 0
    D = (1 - WEE) * (1 + WII) + WEI * WIE
    assert D == 5.5
    assert round((1 - WEE) / D, 2) == -0.18
    assert round(-WEI / D, 2) == -0.45
    D2 = (1 - 0.5) * (1 + WII) + WEI * WIE
    assert round((1 - 0.5) / D2, 3) == 0.059
    # 定常状態を直接解いても同じ
    A = np.array([[1 - WEE, WEI], [-WIE, 1 + WII]])
    base = np.linalg.solve(A, [1.0, 0.0])
    bumped = np.linalg.solve(A, [1.0, 0.1])
    assert round((bumped[1] - base[1]) / 0.1, 3) == round((1 - WEE) / D, 3)


def test_ei_instability_boundaries():
    """w_EE を増やすと、w_EE = 4.75 で行列式が 0（暴走）、5 で跡が 0。先に行列式の条件が破れる。"""
    assert 1 + WEI * WIE / (1 + WII) == 4.75
    assert 1 + TE * (1 + WII) / TI == 5.0
    assert np.linalg.det(jac(4.7)) > 0 and np.linalg.det(jac(4.8)) < 0
