"""数理神経科学 12 章「デコーディング」の講義の主張の検算。

11 章と同じガウス型チューニングのポアソン細胞 18 個（20° おき）。乱数は種を固定する。
"""
import math
import sys
from pathlib import Path

import numpy as np
import sympy as sp

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_coding import tuning  # noqa: E402

PREFS = np.arange(18) * 20.0
FI_100MS = 0.0240  # 11 章の集団の Fisher 情報（/deg²、100 ms）


def _rmse(e):
    return math.sqrt(np.mean(np.square(e)))


def bayes_vs_ml(prior_sd, T=0.1, n_trials=4000, seed=0):
    grid = np.linspace(-90, 90, 3601)
    F = np.array([tuning(grid, p) for p in PREFS]) * T
    lF = np.log(F)
    lp = -grid**2 / (2 * prior_sd**2)
    rng = np.random.default_rng(seed)
    e_ml, e_pm = [], []
    for _ in range(n_trials):
        th = rng.normal(0, prior_sd)
        n = rng.poisson(tuning(th, PREFS) * T)
        ll = n @ lF - F.sum(0)
        e_ml.append(grid[np.argmax(ll)] - th)
        post = np.exp(ll + lp - (ll + lp).max())
        post /= post.sum()
        e_pm.append(np.sum(grid * post) - th)
    return _rmse(e_ml), _rmse(e_pm)


# ---------------- 1 項：ベイズ推定 ----------------


def test_gaussian_posterior_combination():
    """ガウスの事前分布（分散 σp²）とガウスの尤度（分散 σl²）：事後分布の精度（分散の逆数）は和になり、平均は精度で重みづけた平均。"""
    x, m0, s0, m1, s1 = sp.symbols('x m0 s0 m1 s1', positive=True)
    logpost = -(x - m0) ** 2 / (2 * s0**2) - (x - m1) ** 2 / (2 * s1**2)
    xs = sp.solve(sp.diff(logpost, x), x)[0]
    assert sp.simplify(xs - (m0 / s0**2 + m1 / s1**2) / (1 / s0**2 + 1 / s1**2)) == 0
    assert sp.simplify(-sp.diff(logpost, x, 2) - (1 / s0**2 + 1 / s1**2)) == 0


def test_prior_helps_when_narrow():
    """刺激が事前分布 N(0, σp²) から選ばれるとき（100 ms、4000 試行）：
    σp = 10° で最尤 6.97°、事後平均 5.52°（ベイズの下限 1/√(I_F + 1/σp²) = 5.42°）。
    σp = 20° で最尤 6.82°、事後平均 6.44°（下限 6.14°）。σp = 10° では事後平均が Cramér–Rao の 6.45° を下回る。
    （4000 試行の乱数による値で、±2 % 程度の誤差がある。）"""
    for sp_, ml, pm, bound in [(10.0, 6.97, 5.52, 5.42), (20.0, 6.82, 6.44, 6.14)]:
        e_ml, e_pm = bayes_vs_ml(sp_)
        assert round(e_ml, 2) == ml and round(e_pm, 2) == pm
        assert round(1 / math.sqrt(FI_100MS + 1 / sp_**2), 2) == bound
        assert e_pm >= bound * 0.98
    assert round(1 / math.sqrt(FI_100MS), 2) == 6.45


# ---------------- 2 項：集団ベクトルとの比較 ----------------


def pv(n, prefs):
    a = np.deg2rad(prefs)
    return np.rad2deg(np.arctan2(np.sum(n * np.sin(a)), np.sum(n * np.cos(a))))


def test_population_vector_less_accurate():
    """真の向き 0°、4000 試行：集団ベクトルの標準偏差は 100 ms で 10.3°（最尤 6.88°、下限 6.45°）、1 s で 2.86°（最尤・下限 約 2.04°）。"""
    for T, exp in [(0.1, 10.3), (1.0, 2.86)]:
        rng = np.random.default_rng(1)
        e = [pv(rng.poisson(tuning(0.0, PREFS) * T), PREFS) for _ in range(4000)]
        assert abs(np.mean(e)) < 0.5
        assert round(np.std(e), 2 if T == 1.0 else 1) == exp


def test_population_vector_bias_with_gap():
    """好みの向きが 20〜80° の 4 個を除くと、平均の発火頻度から作った集団ベクトルは 0° の刺激で −15.0°、30° の刺激で −26.3° を指す。
    最尤推定（1 s、2000 試行）は 30° の刺激で平均 30.3°、標準偏差 3.4° と偏らない。"""
    pr2 = np.array([p for p in PREFS if not (20 <= p <= 80)])
    assert len(pr2) == 14
    assert round(pv(tuning(0.0, pr2), pr2), 1) == -15.0
    assert round(pv(tuning(30.0, pr2), pr2), 1) == -26.3
    rng = np.random.default_rng(2)
    g2 = np.linspace(-60, 120, 3601)
    F2 = np.array([tuning(g2, p) for p in pr2])
    est = [g2[np.argmax(rng.poisson(tuning(30.0, pr2)) @ np.log(F2) - F2.sum(0))] for _ in range(2000)]
    assert round(np.mean(est), 1) == 30.3 and round(np.std(est), 1) == 3.4


# ---------------- 3 項：Kalman フィルタ ----------------

A, Q, INFO = 0.95, 1.0, 1.0  # x_t = A x_{t−1} + w（分散 Q）、観測の情報 Σ H_i²/R_i = 1


def test_kalman_steady_state_closed_form():
    """定常の予測分散 P は P² − (A² + Q − 1)P − Q = 0（INFO = 1）の正の解 1.548、事後分散 P/(1 + P) = 0.608。
    1 ステップの観測だけを使う推定（最小二乗）の分散は 1/INFO = 1。状態の定常分散は Q/(1 − A²) = 10.26。"""
    P = sp.symbols('P', positive=True)
    sol = [s for s in sp.solve(sp.Eq(P, A**2 / (1 / P + INFO) + Q), P) if s > 0][0]
    assert round(float(sol), 3) == 1.548
    assert round(float(sol / (1 + sol)), 3) == 0.608
    assert round(Q / (1 - A**2), 2) == 10.26


def test_kalman_simulation_matches_riccati():
    """20 個の細胞（H_i = ±√0.2、R_i = 4、合計の情報 1）で 20000 ステップをシミュレーション：
    Kalman フィルタの平均二乗誤差は約 0.60（理論値 0.608）、各ステップの最小二乗推定は約 1.00（理論値 1）。"""
    rng = np.random.default_rng(0)
    N = 20
    H = np.sqrt(0.2) * np.where(np.arange(N) % 2 == 0, 1.0, -1.0)
    R = np.full(N, 4.0)
    assert math.isclose(np.sum(H**2 / R), INFO)
    T = 20000
    x, m, Pk = 0.0, 0.0, Q / (1 - A**2)
    Rinv_H = H / R
    e_kf, e_ls = [], []
    for t in range(T):
        x = A * x + rng.normal(0, math.sqrt(Q))
        y = H * x + rng.normal(0, np.sqrt(R))
        mp, Pp = A * m, A * A * Pk + Q
        # 情報形式の更新（観測が独立なのでスカラーで済む）
        Pk = 1 / (1 / Pp + INFO)
        m = Pk * (mp / Pp + Rinv_H @ y)
        if t > 100:
            e_kf.append(m - x)
            e_ls.append(Rinv_H @ y / INFO - x)
    assert abs(np.mean(np.square(e_kf)) - 0.608) < 0.02
    assert abs(np.mean(np.square(e_ls)) - 1.0) < 0.03
