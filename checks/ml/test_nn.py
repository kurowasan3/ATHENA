"""機械学習 4 章「ニューラルネットワークと誤差逆伝播」の講義の主張の検算（numpy で実装）。"""
import math

import numpy as np
import sympy as sp
from sklearn.datasets import make_moons
from sklearn.linear_model import LogisticRegression


def _moons():
    X, y = make_moons(200, noise=0.2, random_state=0)
    Xt, yt = make_moons(5000, noise=0.2, random_state=1)
    return X, y, Xt, yt


def _init(sizes, seed=0):
    rng = np.random.default_rng(seed)
    return [[rng.normal(0, math.sqrt(1 / a), (a, b)), np.zeros(b)] for a, b in zip(sizes[:-1], sizes[1:])]


def _forward(P, X):
    hs = [X]
    h = X
    for i, (W, b) in enumerate(P):
        z = h @ W + b
        h = np.tanh(z) if i < len(P) - 1 else z
        hs.append(h)
    return hs


def _loss_grad(P, X, y):
    """出力 1 個（ロジット）、交差エントロピー損失。誤差逆伝播で勾配を求める。"""
    hs = _forward(P, X)
    z = hs[-1][:, 0]
    L = float(np.mean(np.logaddexp(0, z) - y * z))
    d = ((1 / (1 + np.exp(-z)) - y) / len(y))[:, None]
    G = []
    for i in range(len(P) - 1, -1, -1):
        W, _ = P[i]
        G.append([hs[i].T @ d, d.sum(0)])
        if i > 0:
            d = (d @ W.T) * (1 - hs[i] ** 2)
    return L, G[::-1]


def _train(opt, lr, epochs=200, bs=20):
    X, y, Xt, yt = _moons()
    rng = np.random.default_rng(1)
    P = _init([2, 16, 16, 1])
    st, t, hist = {}, 0, {}
    for ep in range(1, epochs + 1):
        perm = rng.permutation(len(y))
        for s in range(0, len(y), bs):
            i = perm[s:s + bs]
            _, G = _loss_grad(P, X[i], y[i])
            t += 1
            for li in range(len(P)):
                for j in range(2):
                    g, key = G[li][j], (li, j)
                    if opt == 'sgd':
                        P[li][j] -= lr * g
                    elif opt == 'momentum':
                        st[key] = 0.9 * st.get(key, 0) + g
                        P[li][j] -= lr * st[key]
                    else:
                        m, v = st.get(key, (0, 0))
                        m, v = 0.9 * m + 0.1 * g, 0.999 * v + 0.001 * g * g
                        st[key] = (m, v)
                        P[li][j] -= lr * (m / (1 - 0.9**t)) / (np.sqrt(v / (1 - 0.999**t)) + 1e-8)
        if ep in (10, 50, 200):
            hist[ep] = round(_loss_grad(P, X, y)[0], 3)
    return hist, float(np.mean((_forward(P, Xt)[-1][:, 0] > 0) == yt))


# ---------------- 1 項：多層パーセプトロン ----------------


def test_xor_needs_hidden_layer():
    """XOR は線形分離できない（4 つの不等式が矛盾）。ReLU の隠れ層 2 個、h₁ = relu(x₁ + x₂)、h₂ = relu(x₁ + x₂ − 1)、
    出力 h₁ − 2h₂ で XOR を正確に表せる。"""
    w1, w2, b = sp.symbols('w1 w2 b', real=True)
    # (0,0)→0 なら b < 0、(1,1)→0 なら w1 + w2 + b < 0、(0,1),(1,0)→1 なら w2 + b > 0、w1 + b > 0
    # 後ろ 2 つを足すと w1 + w2 + 2b > 0、前 2 つを足すと w1 + w2 + 2b < 0 で矛盾
    assert sp.simplify((w2 + b) + (w1 + b) - ((w1 + w2 + b) + b)) == 0
    X = np.array([[0, 0], [0, 1], [1, 0], [1, 1.0]])
    h1 = np.maximum(0, X @ [1, 1])
    h2 = np.maximum(0, X @ [1, 1] - 1)
    assert list(h1 - 2 * h2) == [0, 1, 1, 0]


def test_mlp_beats_linear_on_moons():
    """moons（雑音 0.2、学習 200 点、テスト 5000 点）：ロジスティック回帰 0.870、隠れ層 16・16 の MLP（tanh、Adam 200 エポック）0.958。"""
    X, y, Xt, yt = _moons()
    assert round(LogisticRegression().fit(X, y).score(Xt, yt), 3) == 0.870
    _, acc = _train('adam', 0.01)
    assert round(acc, 3) == 0.958


# ---------------- 2 項：誤差逆伝播 ----------------


def test_backprop_matches_numerical_gradient():
    """誤差逆伝播の勾配と中心差分（刻み 10⁻⁵）の相対誤差は、調べた重みすべてで 10⁻⁹ 未満。"""
    X, y, _, _ = _moons()
    P = _init([2, 16, 16, 1])
    _, G = _loss_grad(P, X, y)
    errs = []
    for li, (W, _) in enumerate(P):
        for idx in [(0, 0), (1, W.shape[1] - 1)]:
            old = W[idx]
            W[idx] = old + 1e-5
            Lp, _ = _loss_grad(P, X, y)
            W[idx] = old - 1e-5
            Lm, _ = _loss_grad(P, X, y)
            W[idx] = old
            num = (Lp - Lm) / 2e-5
            errs.append(abs(num - G[li][0][idx]) / max(abs(num), abs(G[li][0][idx])))
    assert max(errs) < 1e-9


def test_chain_rule_tanh_derivative():
    """tanh′(z) = 1 − tanh²(z)、σ′(z) = σ(z)(1 − σ(z))。"""
    z = sp.symbols('z', real=True)
    assert sp.simplify(sp.diff(sp.tanh(z), z) - (1 - sp.tanh(z) ** 2)) == 0
    s = 1 / (1 + sp.exp(-z))
    assert sp.simplify(sp.diff(s, z) - s * (1 - s)) == 0


def test_initialization_scale_through_depth():
    """幅 256 の ReLU 層を 20 段重ねたときの出力の二乗平均平方根。重みの標準偏差 0.01 では 1・5・10・20 層で 0.114・1.9×10⁻⁵・3.7×10⁻¹⁰・1.2×10⁻¹⁹、
    √(1/n) では 0.707・0.214・0.0373・0.00105（1 層ごとに約 1/√2 倍）、He 初期化 √(2/n) では 1.00・1.03・1.09・0.83。"""
    rng = np.random.default_rng(0)
    x0 = rng.normal(size=(1000, 256))
    res = {}
    for name, sd in (('small', 0.01), ('xavier', math.sqrt(1 / 256)), ('he', math.sqrt(2 / 256))):
        h, out = x0, []
        for l in range(1, 21):
            h = np.maximum(0, h @ rng.normal(0, sd, (256, 256)))
            if l in (1, 5, 10, 20):
                out.append(float(np.sqrt(np.mean(h**2))))
        res[name] = ['%.2g' % v for v in out]
    assert res['small'] == ['0.11', '1.9e-05', '3.7e-10', '1.2e-19']
    assert res['xavier'] == ['0.71', '0.21', '0.037', '0.001']
    assert res['he'] == ['1', '1', '1.1', '0.83']
    assert round(2**-10, 5) == 0.00098


# ---------------- 3 項：最適化手法 ----------------


def _quad_iters(step, tol=1e-6, n=5000):
    A = np.diag([1, 100.0])
    x, st = np.array([1.0, 1.0]), {}
    for k in range(1, n + 1):
        x = step(x, A @ x, st, k)
        if not np.all(np.isfinite(x)) or abs(x).max() > 1e6:
            return None
        if 0.5 * x @ A @ x < tol:
            return k
    return None


def test_optimizers_on_ill_conditioned_quadratic():
    """f = (x² + 100y²)/2（条件数 100）を (1, 1) から f < 10⁻⁶ まで。勾配降下は学習率 0.021 で発散（安定の上限は 2/100）、
    最適な一定の学習率 2/101 で 444 回。重球法（最適なパラメータ：学習率 4/121、モーメント (9/11)²）で 69 回。Adam（学習率 0.1）で 82 回。"""
    gd = lambda lr: (lambda x, g, st, k: x - lr * g)

    def hb(lr, b):
        def f(x, g, st, k):
            st['v'] = b * st.get('v', 0) - lr * g
            return x + st['v']
        return f

    def adam(lr):
        def f(x, g, st, k):
            st['m'] = 0.9 * st.get('m', 0) + 0.1 * g
            st['s'] = 0.999 * st.get('s', 0) + 0.001 * g * g
            return x - lr * (st['m'] / (1 - 0.9**k)) / (np.sqrt(st['s'] / (1 - 0.999**k)) + 1e-8)
        return f

    assert _quad_iters(gd(0.021)) is None
    assert _quad_iters(gd(2 / 101)) == 444
    assert _quad_iters(hb(4 / 121, (9 / 11) ** 2)) == 69
    assert _quad_iters(adam(0.1)) == 82
    # 収束率：勾配降下 (κ−1)/(κ+1) = 99/101、重球法 (√κ−1)/(√κ+1) = 9/11
    assert round(99 / 101, 4) == 0.9802 and round(9 / 11, 4) == 0.8182


def test_optimizers_on_mlp():
    """moons の MLP（ミニバッチ 20、200 エポック）。学習データの損失は 10・50・200 エポックで、
    SGD（学習率 0.1）0.320・0.238・0.078、モーメンタム（0.9）0.204・0.078・0.034、Adam（0.01）0.299・0.090・0.040。
    テスト正答率は 0.962・0.961・0.958。"""
    res = {opt: _train(opt, lr) for opt, lr in (('sgd', 0.1), ('momentum', 0.1), ('adam', 0.01))}
    assert res['sgd'][0] == {10: 0.32, 50: 0.238, 200: 0.078}
    assert res['momentum'][0] == {10: 0.204, 50: 0.078, 200: 0.034}
    assert res['adam'][0] == {10: 0.299, 50: 0.09, 200: 0.04}
    assert [round(res[o][1], 3) for o in ('sgd', 'momentum', 'adam')] == [0.962, 0.961, 0.958]
