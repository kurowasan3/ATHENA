"""機械学習 1 章「線形回帰とロジスティック回帰」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp
from scipy import stats
from sklearn.linear_model import Lasso

# ---------------- 1 項：最小二乗法 ----------------


def _line_data():
    rng = np.random.default_rng(0)
    n = 50
    x = rng.uniform(0, 1, n)
    y = 2 + 3 * x + rng.normal(0, 0.5, n)
    return rng, x, y


def test_normal_equation_derivation():
    """‖y − Xw‖² を w で微分して 0 とおくと XᵀXw = Xᵀy（正規方程式）。"""
    w = sp.Matrix(sp.symbols('w0 w1'))
    X = sp.Matrix([[1, 1], [1, 2], [1, 4]])
    y = sp.Matrix([1, 3, 2])
    L = ((y - X * w).T * (y - X * w))[0]
    grad = sp.Matrix([sp.diff(L, v) for v in w])
    sol = sp.solve(list(grad), list(w))
    w_ne = (X.T * X).inv() * X.T * y
    assert [sp.simplify(sol[v] - w_ne[i]) for i, v in enumerate(w)] == [0, 0]


def test_line_fit_and_standard_errors():
    """y = 2 + 3x + 雑音（σ = 0.5、50 点）：推定 (1.879, 3.262)、標準誤差 (0.149, 0.247)、R² = 0.784。残差は X の列と直交する。"""
    _, x, y = _line_data()
    X = np.column_stack([np.ones(len(x)), x])
    w = np.linalg.solve(X.T @ X, X.T @ y)
    r = y - X @ w
    assert np.allclose(np.round(w, 3), [1.879, 3.262])
    assert np.allclose(X.T @ r, 0, atol=1e-10)
    se = np.sqrt(np.diag(r @ r / (len(x) - 2) * np.linalg.inv(X.T @ X)))
    assert np.allclose(np.round(se, 3), [0.149, 0.247])
    assert round(1 - r @ r / np.sum((y - y.mean()) ** 2), 3) == 0.784


def test_collinearity_inflates_coefficients():
    """x とほぼ同じ列（x + 標準偏差 0.01 の雑音）を加えると、条件数は 4.5 → 190、係数は (−4.20, 7.48) と大きく暴れる（和は約 3.28）。"""
    rng, x, y = _line_data()
    x2 = x + rng.normal(0, 0.01, len(x))
    X3 = np.column_stack([np.ones(len(x)), x, x2])
    assert round(np.linalg.cond(np.column_stack([np.ones(len(x)), x])), 1) == 4.5
    assert round(np.linalg.cond(X3)) == 190
    w3 = np.linalg.lstsq(X3, y, rcond=None)[0]
    assert np.allclose(np.round(w3[1:], 2), [-4.20, 7.48])
    assert round(w3[1] + w3[2], 2) == 3.28


# ---------------- 2 項：正則化 ----------------


def _poly_data():
    rng, x, y = _line_data()
    xs = np.sort(rng.uniform(0, 1, 15))
    ys = np.sin(2 * np.pi * xs) + rng.normal(0, 0.2, 15)
    return xs, ys


def _features(x, deg=9, ref=None):
    V = np.vander(x, deg + 1)[:, :-1]
    mu, sd = (V.mean(0), V.std(0)) if ref is None else ref
    return (V - mu) / sd, (mu, sd)


def _ridge(Z, y, lam):
    w = np.linalg.solve(Z.T @ Z + lam * np.eye(Z.shape[1]), Z.T @ (y - y.mean()))
    return w, y.mean()


def test_ridge_path():
    """sin(2πx)＋雑音（15 点）に 9 次多項式（標準化）。λ = 10⁻⁴、10⁻²、1、100 で
    学習誤差 0.105・0.140・0.337・0.604、テスト誤差 0.172・0.200・0.325・0.644、係数の大きさ 8.1・4.2・0.8・0.1。"""
    xs, ys = _poly_data()
    Z, ref = _features(xs)
    xt = np.linspace(0, 1, 500)
    Zt, _ = _features(xt, ref=ref)
    yt = np.sin(2 * np.pi * xt)
    rows = []
    for lam in (1e-4, 1e-2, 1, 100):
        w, b = _ridge(Z, ys, lam)
        rows.append((round(np.sqrt(np.mean((Z @ w + b - ys) ** 2)), 3),
                     round(np.sqrt(np.mean((Zt @ w + b - yt) ** 2)), 3), round(np.linalg.norm(w), 1)))
    assert rows == [(0.105, 0.172, 8.1), (0.14, 0.2, 4.2), (0.337, 0.325, 0.8), (0.604, 0.644, 0.1)]


def test_ridge_loocv_picks_lambda():
    """1 点抜き交差検証の誤差は λ = 10⁻³ で最小（0.187）。10⁻⁶ で 0.243、100 で 0.667。"""
    xs, ys = _poly_data()
    Z, _ = _features(xs)
    res = {}
    for e in range(-6, 3):
        lam = 10.0**e
        err = []
        for i in range(15):
            m = np.arange(15) != i
            w, b = _ridge(Z[m], ys[m], lam)
            err.append((Z[i] @ w + b - ys[i]) ** 2)
        res[e] = math.sqrt(np.mean(err))
    assert min(res, key=res.get) == -3 and round(res[-3], 3) == 0.187
    assert round(res[-6], 3) == 0.243 and round(res[2], 3) == 0.667


def test_lasso_sparsity():
    """20 個の説明変数のうち 3 個だけが効く（係数 2、−1.5、1、100 点）。最小二乗では 20 個すべて 0 でなく、無関係な係数の最大 0.17、真の 3 個は (2.09, −1.59, 0.72)。
    Lasso（α = 0.01、0.1、0.3）で 0 でない係数は 19・8・3 個。α = 0.3 では真の 3 個だけが残るが、値は (1.88, −1.30, 0.47) と 0 側に縮む。"""
    rng = np.random.default_rng(1)
    X = rng.normal(size=(100, 20))
    beta = np.zeros(20)
    beta[[0, 3, 7]] = [2, -1.5, 1]
    y = X @ beta + rng.normal(0, 1, 100)
    ols = np.linalg.lstsq(X, y, rcond=None)[0]
    assert round(np.max(np.abs(np.delete(ols, [0, 3, 7]))), 2) == 0.17
    assert np.allclose(np.round(ols[[0, 3, 7]], 2), [2.09, -1.59, 0.72])
    counts = [int(np.sum(np.abs(Lasso(alpha=a).fit(X, y).coef_) > 1e-8)) for a in (0.01, 0.1, 0.3)]
    assert counts == [19, 8, 3]
    c = Lasso(alpha=0.3).fit(X, y).coef_
    assert set(np.nonzero(np.abs(c) > 1e-8)[0]) == {0, 3, 7}
    assert np.allclose(np.round(c[[0, 3, 7]], 2), [1.88, -1.30, 0.47])


# ---------------- 3 項：ロジスティック回帰 ----------------


def _logit_data():
    rng = np.random.default_rng(2)
    X = np.vstack([rng.normal([-1, 0], 1, (100, 2)), rng.normal([1, 0.5], 1, (100, 2))])
    y = np.r_[np.zeros(100), np.ones(100)]
    return np.column_stack([np.ones(200), X]), y


def _nll(A, y, w):
    z = A @ w
    return float(np.sum(np.logaddexp(0, z) - y * z))


def test_logistic_gradient_formula():
    """負の対数尤度 Σ[log(1 + e^z) − y z] の勾配は Σ(σ(z) − y)x、ヘッセ行列は Σσ(1 − σ)xxᵀ（1 次元で記号計算）。"""
    w, x, y = sp.symbols('w x y', real=True)
    z = w * x
    L = sp.log(1 + sp.exp(z)) - y * z
    sig = 1 / (1 + sp.exp(-z))
    assert sp.simplify(sp.diff(L, w) - (sig - y) * x) == 0
    assert sp.simplify(sp.diff(L, w, 2) - sig * (1 - sig) * x**2) == 0


def test_newton_converges_fast():
    """2 クラスのガウス分布（平均 (−1, 0) と (1, 0.5)、各 100 点）。Newton 法は 5 回で収束：負の対数尤度 68.393、
    w = (−0.048, 2.117, 0.332)、正答率 85.5 %。学習率 0.01 の勾配降下法は同じ値に 10⁻⁶ まで近づくのに 64 回。
    ベイズ最適の正答率は Φ(√4.25/2) = 0.849。"""
    A, y = _logit_data()
    w = np.zeros(3)
    for it in range(5):
        p = 1 / (1 + np.exp(-A @ w))
        w -= np.linalg.solve(A.T @ (A * (p * (1 - p))[:, None]), A.T @ (p - y))
    assert round(_nll(A, y, w), 3) == 68.393
    assert np.allclose(np.round(w, 3), [-0.048, 2.117, 0.332])
    assert np.mean(((1 / (1 + np.exp(-A @ w))) > 0.5) == y) == 0.855
    w2 = np.zeros(3)
    for k in range(1, 10000):
        w2 -= 0.01 * A.T @ (1 / (1 + np.exp(-A @ w2)) - y)
        if abs(_nll(A, y, w2) - _nll(A, y, w)) < 1e-6:
            break
    assert k == 64
    assert round(stats.norm.cdf(math.sqrt(4.25) / 2), 3) == 0.849


def test_separable_data_diverges():
    """完全に分離できるデータ（x = −2, −1 が 0、1, 2 が 1）では最尤推定が存在しない。勾配降下（学習率 0.5）の重みは
    10・100・1000・10000 回で 2.73・4.69・6.92・9.21 と際限なく増え、負の対数尤度は 0 に近づき続ける。"""
    As = np.column_stack([np.ones(4), [-2.0, -1, 1, 2]])
    ys = np.array([0, 0, 1, 1.0])
    ws = np.zeros(2)
    got = {}
    for k in range(1, 10001):
        ws -= 0.5 * As.T @ (1 / (1 + np.exp(-As @ ws)) - ys)
        if k in (10, 100, 1000, 10000):
            got[k] = (round(ws[1], 2), _nll(As, ys, ws))
    assert [got[k][0] for k in (10, 100, 1000, 10000)] == [2.73, 4.69, 6.92, 9.21]
    assert got[10000][1] < got[1000][1] < got[100][1]


def test_polynomial_degree_overfitting():
    """sin(2πx)＋雑音（15 点）に次数 d の多項式を最小二乗で当てはめる。学習誤差・テスト誤差は
    d = 1：0.502・0.499、3：0.115・0.228、5：0.107・0.214、9：0.080・0.752。次数を上げると学習誤差は下がり続けるが、テスト誤差は 9 次で悪化する。"""
    xs, ys = _poly_data()
    xt = np.linspace(0, 1, 500)
    yt = np.sin(2 * np.pi * xt)
    got = []
    for d in (1, 3, 5, 9):
        Z, ref = _features(xs, d)
        Zt, _ = _features(xt, d, ref)
        A = np.column_stack([np.ones(15), Z])
        c = np.linalg.lstsq(A, ys, rcond=None)[0]
        got.append((round(np.sqrt(np.mean((A @ c - ys) ** 2)), 3),
                    round(np.sqrt(np.mean((np.column_stack([np.ones(500), Zt]) @ c - yt) ** 2)), 3)))
    assert got == [(0.502, 0.499), (0.115, 0.228), (0.107, 0.214), (0.08, 0.752)]
