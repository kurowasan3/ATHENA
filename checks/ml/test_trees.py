"""機械学習 3 章「決定木とアンサンブル学習」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp
from sklearn.datasets import make_friedman1, make_moons
from sklearn.ensemble import BaggingRegressor, GradientBoostingRegressor, RandomForestRegressor
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor


def _friedman():
    X, y = make_friedman1(500, noise=1, random_state=0)
    Xt, yt = make_friedman1(5000, noise=0, random_state=1)
    return X, y, Xt, yt


def _mse(pred, yt):
    return float(np.mean((pred - yt) ** 2))


# ---------------- 1 項：決定木 ----------------


def test_split_impurity_example():
    """10 個（A 5、B 5）を (A5, B1) と (A0, B4) に分ける。ジニ不純度は 0.5 → 加重平均 1/6 = 0.167。
    エントロピーは 1 bit → 0.6 × H(1/6) = 0.390、情報利得 0.610。"""
    g = lambda ps: 1 - sum(p * p for p in ps)
    assert sp.nsimplify(g([sp.Rational(1, 2)] * 2)) == sp.Rational(1, 2)
    w = sp.Rational(6, 10) * g([sp.Rational(5, 6), sp.Rational(1, 6)]) + sp.Rational(4, 10) * g([0, 1])
    assert w == sp.Rational(1, 6)
    H = lambda p: -p * math.log2(p) - (1 - p) * math.log2(1 - p)
    assert round(0.6 * H(1 / 6), 3) == 0.390 and round(1 - 0.6 * H(1 / 6), 3) == 0.610


def test_tree_depth_overfitting():
    """moons（雑音 0.4、学習 300 点、テスト 5000 点）。深さ 1・2・4・8・制限なしで葉は 2・4・12・37・46 個、
    学習正答率 0.793・0.873・0.890・0.970・1.000、テスト正答率 0.775・0.855・0.846・0.797・0.788。"""
    X, y = make_moons(300, noise=0.4, random_state=0)
    Xt, yt = make_moons(5000, noise=0.4, random_state=1)
    rows = []
    for d in (1, 2, 4, 8, None):
        m = DecisionTreeClassifier(max_depth=d, random_state=0).fit(X, y)
        rows.append((m.get_n_leaves(), round(m.score(X, y), 3), round(m.score(Xt, yt), 3)))
    assert rows == [(2, 0.793, 0.775), (4, 0.873, 0.855), (12, 0.89, 0.846), (37, 0.97, 0.797), (46, 1.0, 0.788)]


def test_tree_instability():
    """同じ 300 点からのブートストラップ標本 2 つで深い木を学習すると、テスト点の 14.0 % で予測が食い違う。"""
    X, y = make_moons(300, noise=0.4, random_state=0)
    Xt, _ = make_moons(5000, noise=0.4, random_state=1)
    rng = np.random.default_rng(0)
    P = []
    for _ in range(2):
        i = rng.integers(0, 300, 300)
        P.append(DecisionTreeClassifier(random_state=0).fit(X[i], y[i]).predict(Xt))
    assert round(float(np.mean(P[0] != P[1])), 3) == 0.140


# ---------------- 2 項：ランダムフォレスト ----------------


def test_bagging_and_forest():
    """Friedman 1（10 変数のうち 5 個が効く、学習 500 点・雑音 1、テスト 5000 点）。テストの平均 2 乗誤差は
    1 本の木 9.938、バギング 100 本 3.717、ランダムフォレスト（全変数）3.683、（1/3 の変数）3.843。目的変数の分散は 23.3。"""
    X, y, Xt, yt = _friedman()
    assert round(float(yt.var()), 1) == 23.3
    assert round(_mse(DecisionTreeRegressor(random_state=0).fit(X, y).predict(Xt), yt), 3) == 9.938
    assert round(_mse(BaggingRegressor(DecisionTreeRegressor(), n_estimators=100, random_state=0).fit(X, y).predict(Xt), yt), 3) == 3.717
    got = [round(_mse(RandomForestRegressor(100, max_features=mf, random_state=0).fit(X, y).predict(Xt), yt), 3) for mf in (1.0, 0.33)]
    assert got == [3.683, 3.843]


def test_averaging_variance_formula():
    """木ごとの誤差の平均 2 乗 σ² と木どうしの誤差の相関 ρ は、全変数で 11.49・0.314、1/3 の変数で 16.26・0.231。
    ρσ² + (1 − ρ)σ²/B（B = 100）は 3.69・3.87 で、実際の森の誤差 3.683・3.843 とほぼ一致する。"""
    X, y, Xt, yt = _friedman()
    out = []
    for mf in (1.0, 0.33):
        m = RandomForestRegressor(100, max_features=mf, random_state=0).fit(X, y)
        E = np.array([t.predict(Xt) - yt for t in m.estimators_])
        s2 = float(np.mean(E**2))
        C = np.corrcoef(E)
        rho = float((C.sum() - 100) / (100 * 99))
        pred = rho * s2 + (1 - rho) * s2 / 100
        out.append((round(s2, 2), round(rho, 3), round(pred, 2), round(float(np.mean(E.mean(0) ** 2)), 3)))
    assert out == [(11.49, 0.314, 3.69, 3.683), (16.26, 0.231, 3.87, 3.843)]


def test_feature_importance():
    """ランダムフォレスト（300 本、1/3 の変数）の不純度にもとづく重要度：x4 0.300、x1 0.190、x2 0.181、x5 0.089、x3 0.084、
    無関係な 5 個は 0.029〜0.033。x4 とほぼ同じ列を加えると、x4 0.198 と複製 0.174 に分かれる。"""
    X, y, _, _ = _friedman()
    imp = RandomForestRegressor(300, max_features=0.33, random_state=0).fit(X, y).feature_importances_
    assert np.allclose(np.round(imp[:5], 3), [0.190, 0.181, 0.084, 0.300, 0.089])
    assert 0.029 <= imp[5:].min() and imp[5:].max() <= 0.033
    X2 = np.c_[X, X[:, 3] + np.random.default_rng(0).normal(0, 0.01, 500)]
    imp2 = RandomForestRegressor(300, max_features=0.33, random_state=0).fit(X2, y).feature_importances_
    assert np.allclose(np.round(imp2[[3, 10]], 3), [0.198, 0.174])


# ---------------- 3 項：勾配ブースティング ----------------


def test_squared_loss_gradient_is_residual():
    """2 乗損失 (y − F)²/2 の F についての負の勾配は残差 y − F。"""
    y, F = sp.symbols('y F')
    assert sp.simplify(-sp.diff((y - F) ** 2 / 2, F) - (y - F)) == 0


def test_boosting_learning_rate():
    """深さ 3 の木で勾配ブースティング。学習率 1 ではテスト誤差が 1・10・100・1000 本で 10.58・7.14・8.28・8.28、
    最小は 5 本の 6.23。学習率 0.1 では 20.65・9.46・1.85・1.74、最小は 322 本の 1.72。"""
    X, y, Xt, yt = _friedman()
    res = []
    for lr in (1.0, 0.1):
        m = GradientBoostingRegressor(n_estimators=1000, learning_rate=lr, max_depth=3, random_state=0).fit(X, y)
        e = [_mse(p, yt) for p in m.staged_predict(Xt)]
        res.append(([round(e[k - 1], 2) for k in (1, 10, 100, 1000)], int(np.argmin(e)) + 1, round(min(e), 2)))
    assert res == [([10.58, 7.14, 8.28, 8.28], 5, 6.23), ([20.65, 9.46, 1.85, 1.74], 322, 1.72)]


def test_early_stopping_validation():
    """学習 400 点・検証 100 点に分け、学習率 0.1 で 1000 本まで。検証誤差の最小は 197 本（2.45）、そのときのテスト誤差 1.90。
    テスト誤差そのものの最小は 410 本の 1.88、1000 本では 1.90。"""
    X, y, Xt, yt = _friedman()
    m = GradientBoostingRegressor(n_estimators=1000, learning_rate=0.1, max_depth=3, random_state=0).fit(X[:400], y[:400])
    ev = [_mse(p, y[400:]) for p in m.staged_predict(X[400:])]
    et = [_mse(p, yt) for p in m.staged_predict(Xt)]
    k = int(np.argmin(ev))
    assert (k + 1, round(ev[k], 2), round(et[k], 2)) == (197, 2.45, 1.9)
    assert (int(np.argmin(et)) + 1, round(min(et), 2), round(et[-1], 2)) == (410, 1.88, 1.9)


def test_friedman1_formula_and_oob_fraction():
    """Friedman 1 は y = 10 sin(πx₁x₂) + 20(x₃ − 0.5)² + 10x₄ + 5x₅ + ε。ブートストラップ標本に入らない点の割合は
    (1 − 1/n)ⁿ で、n = 500 で 0.368（→ e⁻¹）。"""
    X, y = make_friedman1(200, noise=0, random_state=3)
    f = 10 * np.sin(np.pi * X[:, 0] * X[:, 1]) + 20 * (X[:, 2] - 0.5) ** 2 + 10 * X[:, 3] + 5 * X[:, 4]
    assert np.allclose(f, y)
    assert round((1 - 1 / 500) ** 500, 3) == 0.368 and round(math.exp(-1), 3) == 0.368
