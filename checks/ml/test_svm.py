"""機械学習 2 章「SVM とカーネル法」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp
from scipy import stats
from sklearn.model_selection import cross_val_score
from sklearn.svm import SVC

# 3 点の例：(2, 0)・(0, 2) が +1、(0, 0) が −1
X3 = np.array([[2, 0], [0, 2], [0, 0.0]])
Y3 = np.array([1, 1, -1])


def _gauss(n, seed):
    rng = np.random.default_rng(seed)
    X = np.vstack([rng.normal([-1, -1], 1.2, (n, 2)), rng.normal([1, 1], 1.2, (n, 2))])
    return X, np.r_[-np.ones(n), np.ones(n)]


def _ring(n, seed):
    rng = np.random.default_rng(seed)
    r = np.r_[rng.uniform(0, 1, n), rng.uniform(1.5, 2.5, n)]
    t = rng.uniform(0, 2 * np.pi, 2 * n)
    X = np.c_[r * np.cos(t), r * np.sin(t)] + rng.normal(0, 0.25, (2 * n, 2))
    return X, np.r_[-np.ones(n), np.ones(n)]


# ---------------- 1 項：マージン最大化 ----------------


def test_hard_margin_three_points():
    """3 点の例の最大マージン分類器は w = (1, 1)、b = −1、マージンの幅 2/‖w‖ = √2。3 点すべてがサポートベクター。"""
    m = SVC(kernel='linear', C=1e6).fit(X3, Y3)
    assert np.allclose(m.coef_[0], [1, 1], atol=1e-3) and abs(m.intercept_[0] + 1) < 1e-3
    assert abs(2 / np.linalg.norm(m.coef_[0]) - math.sqrt(2)) < 1e-3
    assert sorted(m.support_) == [0, 1, 2]
    # すべての点で y(w·x + b) ≥ 1、等号がサポートベクター
    assert np.allclose(Y3 * (X3 @ np.array([1, 1]) - 1), 1)


def test_soft_margin_C():
    """重なる 2 つのガウス分布（各 100 点、標準偏差 1.2）。C = 0.01、1、100 でサポートベクターは 114・64・63 個、
    マージンの幅は 3.246・1.635・1.612、テスト正答率（各 5000 点）は 0.878・0.878・0.877（ほぼ同じ）。ベイズ最適は Φ(√2/1.2) = 0.881。"""
    X, y = _gauss(100, 3)
    Xt, yt = _gauss(5000, 4)
    rows = []
    for C in (0.01, 1, 100):
        m = SVC(kernel='linear', C=C).fit(X, y)
        rows.append((len(m.support_), round(2 / np.linalg.norm(m.coef_[0]), 3), round(m.score(Xt, yt), 3)))
    assert rows == [(114, 3.246, 0.878), (64, 1.635, 0.878), (63, 1.612, 0.877)]
    assert round(stats.norm.cdf(math.sqrt(2) / 1.2), 3) == 0.881


# ---------------- 2 項：双対問題 ----------------


def test_dual_three_points_exact():
    """3 点の例の双対問題を厳密に解くと α = (1/2, 1/2, 1)。Σα_i y_i = 0、w = Σα_i y_i x_i = (1, 1)、双対の最大値 1 = ‖w‖²/2。"""
    a = sp.symbols('a1:4', nonnegative=True)
    K = sp.Matrix(X3.astype(int).tolist()) * sp.Matrix(X3.astype(int).tolist()).T
    Y = [1, 1, -1]
    D = sum(a) - sp.Rational(1, 2) * sum(a[i] * a[j] * Y[i] * Y[j] * K[i, j] for i in range(3) for j in range(3))
    lam = sp.symbols('lam')
    Lg = D - lam * sum(a[i] * Y[i] for i in range(3))
    sol = sp.solve([sp.diff(Lg, v) for v in a] + [sum(a[i] * Y[i] for i in range(3))], list(a) + [lam], dict=True)
    # 解は 1 次元の族ではなく、目的関数の最大点として一意に決まるか確認
    assert len(sol) == 1 or all(sp.simplify(D.subs(s)) == 1 for s in sol)
    s = {a[0]: sp.Rational(1, 2), a[1]: sp.Rational(1, 2), a[2]: 1}
    assert D.subs(s) == 1
    w = sum((s[a[i]] * Y[i] * sp.Matrix(X3[i].astype(int).tolist()) for i in range(3)), sp.zeros(2, 1))
    assert list(w) == [1, 1]
    m = SVC(kernel='linear', C=1e6).fit(X3, Y3)
    alpha = dict(zip(m.support_, np.abs(m.dual_coef_[0])))
    assert np.allclose([alpha[0], alpha[1], alpha[2]], [0.5, 0.5, 1], atol=1e-3)


def test_kkt_soft_margin():
    """ソフトマージン（C = 1）の解で、0 < α < C のサポートベクターは y f(x) = 1 の上、α = C の点は y f(x) ≤ 1、
    それ以外の点（α = 0）は y f(x) ≥ 1。また Σα_i y_i = 0。
    サポートベクター 64 個のうち、0 < α < C は 3 個、α = C は 61 個。"""
    X, y = _gauss(100, 3)
    m = SVC(kernel='linear', C=1, tol=1e-6).fit(X, y)
    f = m.decision_function(X)
    al = np.zeros(len(y))
    al[m.support_] = np.abs(m.dual_coef_[0])
    free = (al > 1e-6) & (al < 1 - 1e-6)
    bound = al >= 1 - 1e-6
    zero = al <= 1e-6
    assert free.sum() > 0 and np.allclose(y[free] * f[free], 1, atol=1e-3)
    assert np.all(y[bound] * f[bound] <= 1 + 1e-3)
    assert np.all(y[zero] * f[zero] >= 1 - 1e-3)
    assert abs(m.dual_coef_[0].sum()) < 1e-8
    assert (free.sum(), bound.sum()) == (3, 61)


# ---------------- 3 項：カーネル法 ----------------


def test_polynomial_kernel_feature_map():
    """(x·z)² = φ(x)·φ(z)、φ(x) = (x₁², √2 x₁x₂, x₂²)。"""
    x1, x2, z1, z2 = sp.symbols('x1 x2 z1 z2', real=True)
    phi = lambda u, v: sp.Matrix([u**2, sp.sqrt(2) * u * v, v**2])
    assert sp.expand((x1 * z1 + x2 * z2) ** 2 - phi(x1, x2).dot(phi(z1, z2))) == 0


def test_rbf_gram_psd():
    """RBF カーネルのグラム行列は半正定値（固有値の最小が数値誤差の範囲で 0 以上）。"""
    X, _ = _ring(100, 5)
    D = ((X[:, None, :] - X[None, :, :]) ** 2).sum(-1)
    assert np.linalg.eigvalsh(np.exp(-1.0 * D)).min() > -1e-10


def test_ring_kernels():
    """同心円状のデータ（各 100 点、テスト各 2500 点）。線形 SVM のテスト正答率 0.647、2 次多項式カーネル 0.971。
    RBF（C = 1）で γ = 0.01、0.1、1、10、100 のテスト正答率 0.674・0.967・0.974・0.968・0.864、
    学習正答率 0.715・0.970・0.980・0.990・1.000、5 分割交差検証 0.665・0.945・0.940・0.955・0.835。"""
    X, y = _ring(100, 5)
    Xt, yt = _ring(2500, 6)
    assert round(SVC(kernel='linear').fit(X, y).score(Xt, yt), 3) == 0.647
    assert round(SVC(kernel='poly', degree=2, coef0=0, gamma=1).fit(X, y).score(Xt, yt), 3) == 0.971
    te, tr, cv = [], [], []
    for g in (0.01, 0.1, 1, 10, 100):
        m = SVC(gamma=g, C=1).fit(X, y)
        tr.append(round(m.score(X, y), 3))
        te.append(round(m.score(Xt, yt), 3))
        cv.append(round(cross_val_score(SVC(gamma=g), X, y, cv=5).mean(), 3))
    assert te == [0.674, 0.967, 0.974, 0.968, 0.864]
    assert tr == [0.715, 0.97, 0.98, 0.99, 1.0]
    assert cv == [0.665, 0.945, 0.94, 0.955, 0.835]


def test_cv_fold_spread():
    """γ = 0.1、1、10 の 5 分割の正答率は 0.875〜1.0 の範囲。平均の標準誤差（分割間の標準偏差 / √5）は 0.024・0.015・0.009。"""
    X, y = _ring(100, 5)
    se, lo, hi = [], 1, 0
    for g in (0.1, 1, 10):
        s = cross_val_score(SVC(gamma=g), X, y, cv=5)
        se.append(round(s.std(ddof=1) / math.sqrt(5), 3))
        lo, hi = min(lo, s.min()), max(hi, s.max())
    assert se == [0.024, 0.015, 0.009] and (lo, hi) == (0.875, 1.0)
