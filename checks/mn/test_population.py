"""数理神経科学 10 章「集団ダイナミクス」の講義の主張の検算。

1 項：Wilson–Cowan 型の 2 集団モデル（不応期の項を省いた形）。
2・3 項：Brunel（2000）型の LIF ネットワークの平均場（Siegert の式）と、規模を縮めたスパイクのシミュレーション。
"""
import math

import numpy as np
from scipy import integrate, sparse, special
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

# ---------------- 1 項：Wilson–Cowan ----------------

WEE, WEI, WIE, WII = 16.0, 12.0, 15.0, 3.0
AE, THE, AI, THI = 1.3, 4.0, 2.0, 3.7


def S(x, a, th):
    return 1 / (1 + np.exp(-a * (x - th)))


def wc_rhs(t, y, P):
    E, I = y
    return [-E + S(WEE * E - WEI * I + P, AE, THE), -I + S(WIE * E - WII * I, AI, THI)]


def wc_fixed_points(P):
    def i_null(E):
        return brentq(lambda I: I - S(WIE * E - WII * I, AI, THI), 0, 1)

    g = lambda E: -E + S(WEE * E - WEI * i_null(E) + P, AE, THE)  # noqa: E731
    Es = np.linspace(1e-6, 1 - 1e-6, 4001)
    gs = np.array([g(e) for e in Es])
    return [brentq(g, Es[k], Es[k + 1]) for k in np.nonzero(gs[:-1] * gs[1:] < 0)[0]]


def wc_osc(P, T=1500.0):
    s = solve_ivp(wc_rhs, [0, T], [0.3, 0.1], args=(P,), rtol=1e-9, atol=1e-11, max_step=0.05)
    m = s.t > 0.6 * T
    E, t = s.y[0][m], s.t[m]
    amp = E.max() - E.min()
    thr = (E.max() + E.min()) / 2
    up = t[1:][(E[:-1] < thr) & (E[1:] >= thr)]
    return amp, (np.mean(np.diff(up)) if len(up) > 2 else math.nan)


def _bisect_count(lo, hi, more_on_low):
    while hi - lo > 1e-6:
        m = (lo + hi) / 2
        if (len(wc_fixed_points(m)) >= 3) == more_on_low:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def test_wc_saddle_nodes_bound_oscillation():
    """固定点が 1 つから 3 つになるのは P ≈ 0.7531、3 つから 1 つになるのは P ≈ 0.9698（低い活動の状態が消える）、1 つから 3 つになるのは P ≈ 3.0649
    （高い活動の状態が現れる）。その間では固定点は不安定な渦状点 1 つだけで、振動が続く。"""
    assert round(_bisect_count(0.5, 0.9, False), 4) == 0.7531
    assert round(_bisect_count(0.9, 1.0, True), 4) == 0.9698
    assert round(_bisect_count(3.0, 3.2, False), 4) == 3.0649
    assert len(wc_fixed_points(0.5)) == 1 and len(wc_fixed_points(2.0)) == 1 and len(wc_fixed_points(3.2)) == 3


def test_wc_period_diverges_at_both_ends():
    """周期（時定数 τ を単位）：P = 0.98 で 36.8、0.99 で 25.3、1.0 で 20.3（距離が約 2 倍で周期は 1/√2 倍：SNIC）。
    P = 2 で 4.48（振幅 0.459）、3.05 で 17.6。P = 0.9 と 3.2 では振動しない。"""
    per = {P: wc_osc(P)[1] for P in (0.98, 0.99, 1.0)}
    assert [round(per[P], 1) for P in (0.98, 0.99, 1.0)] == [36.8, 25.3, 20.3]
    ratio = per[0.98] / per[0.99]
    assert abs(ratio - math.sqrt((0.99 - 0.96981) / (0.98 - 0.96981))) < 0.05
    amp, p2 = wc_osc(2.0)
    assert round(p2, 2) == 4.48 and round(amp, 3) == 0.459
    assert round(wc_osc(3.05, 3000.0)[1], 1) == 17.6
    assert wc_osc(0.9)[0] < 1e-6 and wc_osc(3.2)[0] < 1e-6


# ---------------- 2・3 項：LIF ネットワークの平均場 ----------------

TAU, THETA, VR, TRP = 20.0, 20.0, 10.0, 2.0
GAMMA = 0.25


def siegert(mu, sig):
    """τ dV = (−V + μ) dt + σ√τ dW（Brunel の表記）の LIF の発火頻度 [1/ms]。"""
    a, b = (VR - mu) / sig, (THETA - mu) / sig
    v = integrate.quad(lambda u: special.erfcx(-u), a, b, limit=400)[0]
    return 1 / (TRP + TAU * math.sqrt(math.pi) * v)


def mean_field(CE, J, g, nu_ext):
    """自己無撞着な発火頻度 [Hz]、平均入力 μ、ゆらぎ σ、外部入力だけの平均 μ_ext を返す（nu_ext は 1/ms）。"""
    def stats(nu):
        mu = CE * J * TAU * (nu_ext + nu * (1 - g * GAMMA))
        s = math.sqrt(CE * J * J * TAU * (nu_ext + nu * (1 + g * g * GAMMA)))
        return mu, s

    F = lambda nu: siegert(*stats(nu)) - nu  # noqa: E731
    nus = np.linspace(1e-7, 0.45, 9001)
    Fs = np.array([F(x) for x in nus])
    roots = [brentq(F, nus[i], nus[i + 1]) for i in np.nonzero(Fs[:-1] * Fs[1:] < 0)[0]]
    assert len(roots) == 1
    nu = roots[0]
    mu, s = stats(nu)
    return nu * 1000, mu, s, CE * J * TAU * nu_ext


def brunel_sim(g, CE, J, nu_ext, NE=4000, NI=1000, T=1000.0, dt=0.05, D=1.5, seed=0):
    """規模を縮めた Brunel 型ネットワーク（デルタ型シナプス、固定の入次数、遅延 D）。
    漏れは刻みごとに厳密に減衰させ、外部入力は各細胞への独立なポアソン入力とする。"""
    rng = np.random.default_rng(seed)
    N, CI = NE + NI, CE // 4
    rows = np.repeat(np.arange(N), CE + CI)
    cols = np.empty(N * (CE + CI), dtype=np.int64)
    vals = np.empty(N * (CE + CI))
    for i in range(N):
        s = i * (CE + CI)
        cols[s:s + CE] = rng.choice(NE, CE, replace=False)
        cols[s + CE:s + CE + CI] = NE + rng.choice(NI, CI, replace=False)
        vals[s:s + CE], vals[s + CE:s + CE + CI] = J, -g * J
    W = sparse.csc_matrix((vals, (rows, cols)), shape=(N, N))
    lam = CE * nu_ext * dt
    nd = int(round(D / dt))
    buf = np.zeros((nd + 1, N))
    V = rng.uniform(0, THETA, N)
    ref = np.zeros(N)
    decay = math.exp(-dt / TAU)
    st, si = [], []
    for k in range(int(T / dt)):
        slot = k % (nd + 1)
        inp = buf[slot].copy()
        buf[slot] = 0
        inp += J * rng.poisson(lam, N)
        V = np.where(ref <= 0, V * decay + inp, V)
        ref -= dt
        f = np.nonzero(V >= THETA)[0]
        if f.size:
            V[f], ref[f] = VR, TRP
            st.append(np.full(f.size, k * dt))
            si.append(f)
            buf[(slot + nd) % (nd + 1)] += np.asarray(W[:, f].sum(axis=1)).ravel()
    t, i = np.concatenate(st), np.concatenate(si)
    m = t > 200.0
    rate = m.sum() / N / ((T - 200.0) / 1000)
    order = np.lexsort((t, i))
    ts, is_ = t[order], i[order]
    cvs = []
    for n in range(0, N, 5):
        sp_ = ts[(is_ == n) & (ts > 200.0)]
        if len(sp_) > 5:
            d = np.diff(sp_)
            cvs.append(d.std() / d.mean())
    return rate, float(np.mean(cvs))


NU_THR = THETA / (400 * 0.2 * TAU)  # C_E = 400、J = 0.2 mV での閾値の頻度（1/ms）= 12.5 Hz


def test_mean_field_rates_vs_g():
    """C_E = 400、J = 0.2 mV、ν_ext = 2ν_thr（ν_thr = 12.5 Hz）：g = 5 で 46.5 Hz、6 で 29.4 Hz、8 で 17.4 Hz。
    g = 6 の平均入力 μ = 16.5 mV は閾値 20 mV より下（ゆらぎが発火を起こす）、σ ≈ 10.1 mV。"""
    assert round(NU_THR * 1000, 1) == 12.5
    got = {g: mean_field(400, 0.2, g, 2 * NU_THR) for g in (5.0, 6.0, 8.0)}
    assert [round(got[g][0], 1) for g in (5.0, 6.0, 8.0)] == [46.5, 29.4, 17.4]
    assert round(got[6.0][1], 1) == 16.5 and round(got[6.0][2], 1) == 10.1
    assert got[6.0][1] < THETA


def test_network_simulation_matches_mean_field():
    """g = 6 のネットワーク（N_E = 4000、N_I = 1000）をシミュレーションすると約 28.2 Hz（平均場 29.4 Hz より約 4 % 低い）、
    各細胞の ISI の CV の平均は約 0.69。"""
    rate, cv = brunel_sim(6.0, 400, 0.2, 2 * NU_THR)
    mf = mean_field(400, 0.2, 6.0, 2 * NU_THR)[0]
    assert round(rate, 1) == 28.2
    assert 0.02 < (mf - rate) / mf < 0.06
    assert round(cv, 2) == 0.69


def test_balanced_scaling_rates_approach_balance_solution():
    """J = 4/√K mV、g = 6、ν_ext = 10 Hz：釣り合いの解は ν = ν_ext/(gγ − 1) = 20 Hz。
    平均場は K = 400 で 1.37 Hz、1600 で 11.15 Hz、6400 で 15.45 Hz、25600 で 17.68 Hz と 20 Hz に近づく。
    外部入力だけの平均は 16 → 32 → 64 → 128 mV と √K で増えるが、正味の平均 μ は 14.2〜14.9 mV にとどまる。"""
    assert 10.0 / (6 * GAMMA - 1) == 20.0
    table = {400: 1.37, 1600: 11.15, 6400: 15.45, 25600: 17.68}
    prev = 0
    for K, expect in table.items():
        rate, mu, _, mu_ext = mean_field(K, 4 / math.sqrt(K), 6.0, 0.010)
        assert round(rate, 2) == expect
        assert round(mu_ext) == round(16 * math.sqrt(K / 400))
        assert 14.1 < mu < 15.0
        assert rate > prev
        prev = rate


def test_balanced_network_simulation():
    """K = C_E = 1600、J = 0.1 mV、g = 6、ν_ext = 10 Hz のシミュレーション：約 10.4 Hz（平均場 11.15 Hz より約 7 % 低い）、CV 約 0.68。
    N_E = 4000 なので結合確率が 40 % と高く、細胞どうしが入力を共有することによる相関を平均場は無視している。"""
    rate, cv = brunel_sim(6.0, 1600, 0.1, 0.010)
    assert round(rate, 1) == 10.4
    assert round(cv, 2) == 0.68


def test_wc_linearization_underestimates_period():
    """P = 2 の固定点の固有値は 0.437 ± 3.18i。虚部からの周期 2π/3.18 ≈ 2.0 は、実際の周期 4.48 の半分以下。"""
    P = 2.0
    (E,) = wc_fixed_points(P)
    I = brentq(lambda x: x - S(WIE * E - WII * x, AI, THI), 0, 1)
    xE, xI = WEE * E - WEI * I + P, WIE * E - WII * I
    dSE = AE * S(xE, AE, THE) * (1 - S(xE, AE, THE))
    dSI = AI * S(xI, AI, THI) * (1 - S(xI, AI, THI))
    J = np.array([[-1 + WEE * dSE, -WEI * dSE], [WIE * dSI, -1 - WII * dSI]])
    ev = np.linalg.eigvals(J)
    assert round(ev.real.max(), 3) == 0.437 and round(abs(ev.imag).max(), 2) == 3.18
    assert round(2 * math.pi / abs(ev.imag).max(), 1) == 2.0
    assert 2 * math.pi / abs(ev.imag).max() < wc_osc(P)[1] / 2


def test_network_simulation_smaller_step():
    """時間刻みを 0.02 ms にすると約 28.6 Hz と、平均場（29.4 Hz）に少し近づく。"""
    rate, _ = brunel_sim(6.0, 400, 0.2, 2 * NU_THR, dt=0.02)
    assert round(rate, 1) == 28.6
