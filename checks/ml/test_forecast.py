"""機械学習 9 章「時系列予測」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold, TimeSeriesSplit, cross_val_score
from sklearn.neighbors import KNeighborsRegressor
from sklearn.neural_network import MLPRegressor

A, Q, R = 0.95, 0.1, 1.0


def _ssm(T=5000, seed=0):
    rng = np.random.default_rng(seed)
    x = np.zeros(T)
    for t in range(1, T):
        x[t] = A * x[t - 1] + math.sqrt(Q) * rng.normal()
    return x, x + math.sqrt(R) * rng.normal(size=T)


def _kalman(y):
    m, P = 0.0, Q / (1 - A * A)
    est, pred, K = [], [], None
    for t in range(len(y)):
        mp, Pp = (A * m, A * A * P + Q) if t > 0 else (0.0, P)
        pred.append(mp)
        K = Pp / (Pp + R)
        m, P = mp + K * (y[t] - mp), (1 - K) * Pp
        est.append(m)
    return np.array(est), np.array(pred), K, P


# ---------------- 1 項：状態空間モデル ----------------


def test_kalman_filter_estimates():
    """x_t = 0.95x_{t−1} + 雑音（分散 0.1）、y_t = x_t + 雑音（分散 1）、5000 時刻。状態の推定の 2 乗誤差は
    観測そのもの 1.002、移動平均（5・10・20 点）0.319・0.346・0.475、カルマンフィルタ 0.244。カルマンゲインは 0.241 に収束し、
    事後分散の理論値 0.241 と一致する。"""
    x, y = _ssm()
    est, _, K, P = _kalman(y)
    assert round(float(np.mean((y - x) ** 2)), 3) == 1.002
    assert round(float(np.mean((est - x) ** 2)), 3) == 0.244
    ma = [round(float(np.mean((np.convolve(y, np.ones(w) / w)[:5000][w:] - x[w:]) ** 2)), 3) for w in (5, 10, 20)]
    assert ma == [0.319, 0.346, 0.475]
    assert round(K, 3) == 0.241 and round(P, 3) == 0.241


def test_steady_state_riccati():
    """定常のリカッチ方程式 P⁻ = a²P⁻R/(P⁻ + R) + Q の正の解は P⁻ = 0.3175、ゲイン K = P⁻/(P⁻ + R) = 0.241、事後分散 KR = 0.241。"""
    Pp = sp.symbols('Pp', positive=True)
    sol = sp.solve(sp.Eq(Pp, sp.Rational(95, 100) ** 2 * Pp * 1 / (Pp + 1) + sp.Rational(1, 10)), Pp)
    assert len(sol) == 1
    Pp_v = float(sol[0])
    assert round(Pp_v, 4) == 0.3175 and round(Pp_v / (Pp_v + 1), 3) == 0.241


def test_one_step_forecast_and_skill():
    """観測の 1 時刻先予測の 2 乗誤差：カルマンフィルタ 1.318（理論値 P⁻ + R = 1.317）、直前の値（持続予測）2.115、平均 2.032。
    持続予測に対するスキルスコアは 1 − 1.318/2.115 = 0.377。"""
    _, y = _ssm()
    _, pred, _, _ = _kalman(y)
    kf = float(np.mean((y[1:] - pred[1:]) ** 2))
    per = float(np.mean((y[1:] - y[:-1]) ** 2))
    assert (round(kf, 3), round(per, 3), round(float(np.var(y)), 3)) == (1.318, 2.115, 2.032)
    assert round(1 - kf / per, 3) == 0.377


# ---------------- 2 項：深層時系列モデル ----------------


def _logistic_series(T=3000, seed=0):
    rng = np.random.default_rng(seed)
    x = np.zeros(T)
    x[0] = 0.3
    for t in range(1, T):
        x[t] = np.clip(3.8 * x[t - 1] * (1 - x[t - 1]) + 0.01 * rng.normal(), 0, 1)
    return x


def test_nonlinear_one_step_and_recursive():
    """ロジスティック写像 x_{t+1} = 3.8x_t(1 − x_t) ＋ 雑音（標準偏差 0.01）。過去 3 点から次を予測（学習 2000、テスト約 1000）。
    1 時刻先の 2 乗誤差：線形 AR 0.040、MLP（32・32）0.00025（雑音の分散 0.0001、系列の分散 0.067、持続予測 0.213）。
    MLP の予測を入力に戻して繰り返す多段予測では、1・2・5・10 時刻先で 0.00029・0.0010・0.020・0.13（10 時刻先は平均で答えるより悪い）。
    1 時刻あたりの誤差の拡大率（リャプノフ指数）は約 0.39。"""
    x = _logistic_series()
    p = 3
    X = np.array([x[t - p:t] for t in range(p, len(x))])
    y = x[p:]
    lin = Ridge(1e-6).fit(X[:2000], y[:2000])
    mlp = MLPRegressor(hidden_layer_sizes=(32, 32), max_iter=2000, random_state=0, tol=1e-7).fit(X[:2000], y[:2000])
    assert round(float(np.mean((lin.predict(X[2000:]) - y[2000:]) ** 2)), 3) == 0.040
    e1 = float(np.mean((mlp.predict(X[2000:]) - y[2000:]) ** 2))
    assert math.isclose(e1, 0.00025, rel_tol=0.1)
    assert round(float(y[2000:].var()), 3) == 0.067 and round(float(np.mean((X[2000:, -1] - y[2000:]) ** 2)), 3) == 0.213

    def rec(h):
        errs = []
        for s in range(2000, len(x) - h - 1, 10):
            w = list(x[s - p:s])
            for _ in range(h):
                w.append(float(mlp.predict(np.array(w[-p:])[None])[0]))
            errs.append((w[-1] - x[s + h - 1]) ** 2)
        return float(np.mean(errs))

    for h, v in ((1, 0.00029), (2, 0.0010), (5, 0.020), (10, 0.13)):
        assert math.isclose(rec(h), v, rel_tol=0.15)
    assert round(float(np.mean(np.log(abs(3.8 * (1 - 2 * x[100:]))))), 2) == 0.39


# ---------------- 3 項：評価方法 ----------------


def _ar(T, a, rng, d=1):
    x = np.zeros((T, d))
    for t in range(1, T):
        x[t] = a * x[t - 1] + rng.normal(size=d)
    return x


def test_shuffled_cv_leaks():
    """x（3 次元）と y は互いに無関係な、ゆっくり変わる AR(1) 過程（係数 0.99、2000 時刻）。5 近傍回帰の R² は
    シャッフルした 5 分割交差検証で 0.534、ブロックの 5 分割で −0.971、時系列分割で −2.046、前 1500 で学習し後 500 で評価すると −0.251。"""
    rng = np.random.default_rng(0)
    X = _ar(2000, 0.99, rng, d=3)
    y = _ar(2000, 0.99, rng)[:, 0]
    m = KNeighborsRegressor(5)
    got = [round(float(cross_val_score(m, X, y, cv=cv, scoring='r2').mean()), 3)
           for cv in (KFold(5, shuffle=True, random_state=0), KFold(5), TimeSeriesSplit(5))]
    assert got == [0.534, -0.971, -2.046]
    m.fit(X[:1500], y[:1500])
    r = y[1500:] - m.predict(X[1500:])
    assert round(float(1 - np.mean(r**2) / np.var(y[1500:])), 3) == -0.251


def test_error_growth_horizon():
    """0.01 のずれが e^{0.39h} 倍に広がって 0.3 に達するのは h ≈ 8.7。系列の標準偏差は √0.067 ≈ 0.26。"""
    assert round(math.log(0.3 / 0.01) / 0.39, 1) == 8.7
    assert round(math.sqrt(0.067), 2) == 0.26
