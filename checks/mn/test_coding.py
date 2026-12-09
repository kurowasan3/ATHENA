"""数理神経科学 11 章「神経符号化と情報」の講義の主張の検算。

ガウス型のチューニング曲線（最大 50 Hz、基線 2 Hz、幅 σ = 20°、円周上の距離）をもつポアソン細胞の集団。
"""
import math

import numpy as np
import sympy as sp
from scipy import stats

RMAX, R0, W = 50.0, 2.0, 20.0


def _d(th, pref):
    return (np.asarray(th) - pref + 180) % 360 - 180


def tuning(th, pref):
    return R0 + (RMAX - R0) * np.exp(-_d(th, pref) ** 2 / (2 * W**2))


def dtuning(th, pref):
    d = _d(th, pref)
    return -(RMAX - R0) * np.exp(-d**2 / (2 * W**2)) * d / W**2


def pop_fisher(th, prefs, T):
    return T * np.sum(dtuning(th, prefs) ** 2 / tuning(th, prefs))


# ---------------- 1 項：チューニング曲線 ----------------


def test_tuning_values():
    """好みの向きで 50 Hz、20° ずれで 31.1 Hz、40° で 8.5 Hz、90° で 2.0 Hz。100 ms の窓の平均スパイク数は 5.0 本（好みの向き）。"""
    assert [round(float(tuning(x, 0)), 1) for x in (0, 20, 40, 90)] == [50.0, 31.1, 8.5, 2.0]
    assert round(float(tuning(0, 0)) * 0.1, 1) == 5.0


def test_cosine_tuning_population_vector_unbiased():
    """余弦型 f = r0 + a cos(θ − θ_i) で好みの向きが一様なら、Σ f_i(θ) e_i ∝ e(θ)（集団ベクトルは偏らない）。"""
    th, th_i = sp.symbols('theta theta_i', real=True)
    N = 8
    prefs = [2 * sp.pi * k / N for k in range(N)]
    f = lambda p: 3 + 2 * sp.cos(th - p)  # noqa: E731
    x = sum(f(p) * sp.cos(p) for p in prefs)
    y = sum(f(p) * sp.sin(p) for p in prefs)
    assert sp.simplify(sp.expand_trig(x - N * sp.cos(th))) == 0
    assert sp.simplify(sp.expand_trig(y - N * sp.sin(th))) == 0


# ---------------- 2 項：Fisher 情報 ----------------


def test_poisson_fisher_formula():
    """ポアソン分布 P(n | λ = f(θ)T) の Fisher 情報は T f'(θ)²/f(θ)。"""
    n, lam, th, T = sp.symbols('n lambda theta T', positive=True)
    f = sp.Function('f')(th)
    logp = n * sp.log(f * T) - f * T - sp.log(sp.factorial(n))
    d2 = sp.diff(logp, th, 2)
    expected = -d2.subs(n, f * T)  # E[n] = fT、d2 は n について線形
    assert sp.simplify(expected - T * sp.diff(f, th) ** 2 / f) == 0


def test_single_neuron_fisher_peaks_on_flank():
    """1 個の細胞（100 ms）の Fisher 情報は好みの向きで 0、最大は ±27° 付近で約 0.0080 /deg²。"""
    ths = np.linspace(-60, 60, 1201)
    FI = 0.1 * dtuning(ths, 0) ** 2 / tuning(ths, 0)
    assert FI[600] == 0
    k = int(np.argmax(FI))
    assert round(abs(ths[k])) == 27 and round(FI[k], 4) == 0.0080


def test_population_fisher_and_cramer_rao():
    """18 個（20° おき）、100 ms：Fisher 情報は向きによらずほぼ一定（変動 0.3 % 未満）の 0.0240 /deg²、Cramér–Rao の下限の標準偏差 6.45°。
    36 個では 0.0481、4.56°（細胞数に比例して情報が増え、誤差は 1/√N）。1 s なら 18 個で 2.04°。"""
    for N, FI_exp, sd_exp in [(18, 0.0240, 6.45), (36, 0.0481, 4.56)]:
        prefs = np.arange(N) * 360 / N
        vals = [pop_fisher(t, prefs, 0.1) for t in np.linspace(0, 360 / N, 50)]
        assert max(vals) - min(vals) < 3e-3 * max(vals)
        assert round(np.mean(vals), 4) == FI_exp
        assert round(1 / math.sqrt(np.mean(vals)), 2) == sd_exp
    prefs = np.arange(18) * 20.0
    assert round(1 / math.sqrt(pop_fisher(0.0, prefs, 1.0)), 2) == 2.04


def _ml_sd(T, n_trials=4000, seed=0):
    rng = np.random.default_rng(seed)
    prefs = np.arange(18) * 20.0
    grid = np.linspace(-30, 30, 6001)
    F = np.array([tuning(grid, p) for p in prefs]) * T
    lF = np.log(F)
    lam = tuning(0.0, prefs) * T
    est = np.empty(n_trials)
    for k in range(n_trials):
        n = rng.poisson(lam)
        est[k] = grid[np.argmax(n @ lF - F.sum(0))]
    return est.mean(), est.std()


def test_ml_decoder_approaches_bound():
    """最尤推定（真の向き 0°、4000 試行）：100 ms で標準偏差 6.88°（下限 6.45° より約 7 % 大きい）、
    1 s で 2.04°（下限 2.04° とほぼ一致。4000 試行の標準偏差の推定には ±1 % 程度の誤差がある）。100 ms の総スパイク数の期待値は約 15.6 本。"""
    m, s = _ml_sd(0.1)
    assert round(s, 2) == 6.88 and abs(m) < 0.5
    _, s1 = _ml_sd(1.0)
    assert abs(s1 - 2.04) < 0.03
    assert round(float(np.sum(tuning(0.0, np.arange(18) * 20.0)) * 0.1), 1) == 15.6


# ---------------- 3 項：相互情報量 ----------------


def H(q):
    q = q[q > 0]
    return -np.sum(q * np.log2(q))


def mi_two_rates(r1, r2, T):
    ns = np.arange(0, 300)
    P1, P2 = stats.poisson.pmf(ns, r1 * T), stats.poisson.pmf(ns, r2 * T)
    return H(0.5 * (P1 + P2)) - 0.5 * (H(P1) + H(P2))


def test_mi_binary_stimulus():
    """等確率の 2 つの刺激で 5 Hz と 20 Hz：窓 50 ms で 0.158 bit、100 ms で 0.288、200 ms で 0.485、500 ms で 0.794、1 s で 0.951。
    上限は 1 bit（刺激のエントロピー）。"""
    got = [round(mi_two_rates(5, 20, T), 3) for T in (0.05, 0.1, 0.2, 0.5, 1.0)]
    assert got == [0.158, 0.288, 0.485, 0.794, 0.951]
    assert mi_two_rates(5, 20, 10.0) < 1.0


def test_gaussian_channel():
    """ガウス通信路の相互情報量 ½ log₂(1 + SNR)：SNR = 1、3、15 で 0.5、1、2 bit。"""
    assert [0.5 * math.log2(1 + s) for s in (1, 3, 15)] == [0.5, 1.0, 2.0]


def _plugin(lam_a, lam_b, nsamp, seed):
    r = np.random.default_rng(seed)
    a, b = r.poisson(lam_a, nsamp), r.poisson(lam_b, nsamp)
    c = np.concatenate([a, b])
    m = c.max() + 1
    pa, pb = np.bincount(a, minlength=m) / nsamp, np.bincount(b, minlength=m) / nsamp
    pn = np.bincount(c, minlength=m) / (2 * nsamp)
    return H(pn) - 0.5 * (H(pa) + H(pb))


def test_plugin_estimator_bias():
    """100 ms の例（真の値 0.288 bit）を、刺激ごとの試行数 n から度数で推定すると（2000 回の平均）、
    n = 10 で 0.418、20 で 0.357、50 で 0.317、200 で 0.296、1000 で 0.290 と過大になる。
    刺激で応答が変わらない場合（真の値 0）でも、n = 10 で 0.162、50 で 0.039、200 で 0.011。"""
    for n, exp in [(10, 0.418), (20, 0.357), (50, 0.317), (200, 0.296), (1000, 0.290)]:
        assert round(np.mean([_plugin(0.5, 2.0, n, s) for s in range(2000)]), 3) == exp
    for n, exp in [(10, 0.162), (50, 0.039), (200, 0.011)]:
        assert round(np.mean([_plugin(1.25, 1.25, n, s) for s in range(2000)]), 3) == exp
