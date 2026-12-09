"""数理神経科学 7 章「スパイク統計」の講義の主張の検算。

ポアソン過程・更新過程（ガンマ過程、不応期つきポアソン過程）・雑音のある LIF。
本文の数値はすべてここで計算し直す。
"""
import math

import numpy as np
from scipy import integrate, special, stats

# ---------------- 1 項：ポアソン過程 ----------------


def test_poisson_counts_and_isi():
    """20 Hz、100 ms の窓：平均 2 本、0 本の確率 13.5 %、5 本以上 5.3 %。
    ISI が 10 ms 未満の確率 18.1 %、ISI の中央値 34.7 ms（平均 50 ms）。"""
    r, T = 20.0, 0.1
    assert r * T == 2.0
    assert round(stats.poisson.pmf(0, 2), 3) == 0.135
    assert round(stats.poisson.sf(4, 2), 3) == 0.053
    assert round(1 - math.exp(-r * 0.01), 3) == 0.181
    assert round(1000 * math.log(2) / r, 1) == 34.7


def test_bernoulli_bin_approximation():
    """1 ms の区間ごとに確率 r Δt で発火させる方法では、本来 2 本以上出るはずの確率が 1 本あたり約 1 % 失われる（20 Hz）。"""
    lam = 20 * 0.001
    multi = 1 - math.exp(-lam) * (1 + lam)
    assert round(multi / lam, 3) == 0.010


def test_exponential_isi_cv_is_one():
    """指数分布の ISI は平均 = 標準偏差 = 1/r なので CV = 1。"""
    d = stats.expon(scale=1 / 20)
    assert math.isclose(d.std() / d.mean(), 1.0)


def test_inhomogeneous_thinning():
    """r(t) = 20 + 15 sin(4πt) Hz を 1 s：平均の本数 20、間引きで残す割合 20/35 = 0.571。
    乱数で 4000 試行を作り、本数の平均と分散（どちらも 20）を確かめる。"""
    mean = integrate.quad(lambda t: 20 + 15 * math.sin(4 * math.pi * t), 0, 1)[0]
    assert round(mean, 6) == 20.0
    assert round(20 / 35, 3) == 0.571
    rng = np.random.default_rng(7)
    counts = []
    for _ in range(4000):
        n = rng.poisson(35.0)
        t = rng.uniform(0, 1, n)
        keep = rng.uniform(0, 35.0, n) < 20 + 15 * np.sin(4 * np.pi * t)
        counts.append(keep.sum())
    counts = np.array(counts)
    assert abs(counts.mean() - 20) < 0.3
    assert abs(counts.var() / counts.mean() - 1) < 0.08


# ---------------- 2 項：ISI 分布と CV ----------------


def test_dead_time_cv():
    """平均 20 Hz のまま不応期 d を入れたポアソン過程：CV = 1 − d r。d = 2 ms で 0.96、5 ms で 0.90。"""
    for d, cv in [(0.002, 0.96), (0.005, 0.90)]:
        m = 0.05
        assert round((m - d) / m, 2) == cv
        assert round(1 - d * 20, 2) == cv


def test_gamma_cv():
    """ガンマ分布（形 k）の ISI：CV = 1/√k。k = 4 で 0.5。"""
    for k in [1, 2, 4, 16]:
        d = stats.gamma(a=k, scale=1 / (k * 20))
        assert math.isclose(d.std() / d.mean(), 1 / math.sqrt(k))
        assert math.isclose(d.mean(), 0.05)


TAU, R, EL, VTH, VR, TREF = 10.0, 10.0, -65.0, -50.0, -65.0, 2.0


def noisy_lif_rate_cv(I, s):
    """雑音のある LIF（自由な膜電位の標準偏差が s mV）の発火頻度 [Hz] と CV。
    平均初通過時間（Siegert の式）と、その分散の積分表示を数値積分する。"""
    mu = EL + R * I
    sb = s * math.sqrt(2)
    a, b = (VR - mu) / sb, (VTH - mu) / sb
    m = TAU * math.sqrt(math.pi) * integrate.quad(lambda u: special.erfcx(-u), a, b, limit=200)[0]

    def inner(x):
        return integrate.quad(lambda y: special.erfcx(-y) * special.erfc(-y), -np.inf, x, limit=200)[0]

    v = 2 * math.pi * TAU**2 * integrate.quad(lambda x: math.exp(x * x) * inner(x), a, b, limit=200)[0]
    T = TREF + m
    return 1000 / T, math.sqrt(v) / T


def test_noisy_lif_regimes():
    """σ = 3 mV。閾値より上（2 nA）：68.1 Hz、CV 0.30。σ = 1 mV なら 63.8 Hz、CV 0.12。
    閾値の近く（1.5 nA）：40.6 Hz、CV 0.44。閾値より下（1.2 nA）：23.0 Hz、CV 0.61。
    さらに下（0.8 nA）：4.7 Hz、CV 0.90。（0.5 nA）：0.45 Hz、CV 0.99。"""
    table = [((2.0, 3.0), 68.1, 0.30), ((2.0, 1.0), 63.8, 0.12), ((1.5, 3.0), 40.6, 0.44),
             ((1.2, 3.0), 23.0, 0.61), ((0.8, 3.0), 4.7, 0.90), ((0.5, 3.0), 0.45, 0.99)]
    for (I, s), f, cv in table:
        rf, rcv = noisy_lif_rate_cv(I, s)
        assert round(rf, 2 if f < 1 else 1) == f
        assert round(rcv, 2) == cv


def test_noisy_lif_simulation_crosscheck():
    """Euler–Maruyama 法（Δt = 0.01 ms、200 個 × 2 s）で、1.2 nA・σ = 3 mV の発火頻度と CV を確かめる。
    離散時間では刻みの間の閾値越えを見落とすので、頻度は数 % 低く出うる。"""
    rng = np.random.default_rng(11)
    n, T, dt, I, s = 200, 2000.0, 0.01, 1.2, 3.0
    V = np.full(n, EL)
    ref = np.zeros(n)
    last = np.full(n, np.nan)
    isis = []
    k = math.sqrt(2 * dt / TAU) * s
    for i in range(int(T / dt)):
        t = i * dt
        act = ref <= 0
        V = np.where(act, V + dt * (-(V - EL) + R * I) / TAU + k * rng.standard_normal(n), VR)
        ref -= dt
        sp = V >= VTH
        if sp.any():
            idx = np.where(sp)[0]
            prev = last[idx]
            ok = ~np.isnan(prev)
            isis.extend((t - prev[ok]).tolist())
            last[idx] = t
            V[sp] = VR
            ref[sp] = TREF
    isis = np.array(isis)
    f_exact, cv_exact = noisy_lif_rate_cv(I, s)
    assert abs(1000 / isis.mean() - f_exact) / f_exact < 0.04
    assert abs(isis.std() / isis.mean() - cv_exact) < 0.03


# ---------------- 3 項：Fano 因子 ----------------


def gamma_fano(W, k=4, r=20.0):
    """定常なガンマ更新過程の窓 W [s] での Fano 因子。
    Var N = rW + 2r ∫₀^W (W − u)(h(u) − r) du（h は更新密度）を数値積分する。"""
    lam = k * r

    def h(u):
        return sum(stats.gamma.pdf(u, a=n * k, scale=1 / lam) for n in range(1, 200))

    val = integrate.quad(lambda u: (W - u) * (h(u) - r), 0, W, limit=400)[0]
    return (r * W + 2 * r * val) / (r * W)


def test_gamma_fano_window_dependence():
    """k = 4（CV = 0.5）、20 Hz：窓 10 ms で 0.80、50 ms で 0.41、100 ms で 0.33、500 ms で 0.27、1 s で 0.26。
    窓が長いと CV² = 0.25 に近づく。"""
    for W, F in [(0.01, 0.80), (0.05, 0.41), (0.1, 0.33), (0.5, 0.27), (1.0, 0.26)]:
        assert round(gamma_fano(W), 2) == F


def test_gamma_fano_simulation_crosscheck():
    """同じ値を乱数のシミュレーション（4000 本、2 s 以降の窓）でも確かめる。"""
    rng = np.random.default_rng(1)
    k, r, n = 4, 20.0, 4000
    t = np.cumsum(rng.gamma(k, 1 / (k * r), size=(n, 200)), axis=1)
    for W in [0.1, 1.0]:
        c = ((t >= 2.0) & (t < 2.0 + W)).sum(axis=1)
        assert abs(c.var() / c.mean() - gamma_fano(W)) < 0.04


def test_poisson_fano_is_one_any_window():
    """ポアソン過程の本数はポアソン分布なので、窓の長さによらず Fano 因子 = 1。"""
    for mu in [0.2, 2.0, 20.0]:
        d = stats.poisson(mu)
        assert math.isclose(d.var() / d.mean(), 1.0)


def test_rate_modulation_inflates_fano():
    """試行ごとに発火頻度が変わる（平均 20 Hz、標準偏差 5 Hz）ポアソン過程：窓 1 s で
    Fano = 1 + Var(r)T/E(r) = 1 + 25/20 = 2.25。"""
    assert 1 + 25 * 1.0 / 20 == 2.25
    rng = np.random.default_rng(3)
    rates = rng.normal(20, 5, 200000).clip(0)
    c = rng.poisson(rates)
    assert abs(c.var() / c.mean() - 2.25) < 0.05
