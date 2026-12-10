"""機械学習 5 章「CNN」の講義の主張の検算（numpy で実装）。"""
import math

import numpy as np
from sklearn.linear_model import LogisticRegression

T, W = 200, 25
BURST = np.hanning(W) * np.sin(2 * np.pi * np.arange(W) / 8)


def _data(n, seed, A=2.5):
    """長さ 200 の白色雑音。半分の試行に、ランダムな位置へ振幅 A の短い振動（ハニング窓 × 周期 8 サンプルの正弦波、25 サンプル）を加える。"""
    rng = np.random.default_rng(seed)
    X = rng.normal(0, 1, (n, T))
    y = rng.integers(0, 2, n)
    for i in np.nonzero(y)[0]:
        s = rng.integers(0, T - W + 1)
        X[i, s:s + W] += A * BURST
    return X, y.astype(float)


def _win(X):
    return np.lib.stride_tricks.sliding_window_view(X, W, axis=1)


def _fwd(p, X):
    Z = _win(X) @ p['K'] + p['c']
    H = np.maximum(0, Z)
    idx = H.argmax(1)
    m = np.take_along_axis(H, idx[:, None, :], 1)[:, 0, :]
    return Z, idx, m, m @ p['w'] + p['b']


def _grad(p, X, y):
    Z, idx, m, z = _fwd(p, X)
    dz = (1 / (1 + np.exp(-z)) - y) / len(y)
    g = {'w': m.T @ dz, 'b': dz.sum()}
    dZ = np.zeros_like(Z)
    np.put_along_axis(dZ, idx[:, None, :], (dz[:, None] * p['w'][None, :])[:, None, :], 1)
    dZ *= Z > 0
    g['K'] = np.einsum('nlw,nlf->wf', _win(X), dZ)
    g['c'] = dZ.sum((0, 1))
    return g


def _train_cnn(X, y, F=4, epochs=60, lr=0.01, seed=0):
    """畳み込み（フィルタ 4 個、幅 25）→ ReLU → 時間方向の最大値プーリング → ロジスティック出力。Adam、ミニバッチ 20。"""
    rng = np.random.default_rng(seed)
    p = {'K': rng.normal(0, math.sqrt(2 / W), (W, F)), 'c': np.zeros(F), 'w': rng.normal(0, 0.5, F), 'b': 0.0}
    st, t = {}, 0
    for _ in range(epochs):
        perm = rng.permutation(len(y))
        for s in range(0, len(y), 20):
            i = perm[s:s + 20]
            g = _grad(p, X[i], y[i])
            t += 1
            for k in p:
                m, v = st.get(k, (0, 0))
                m, v = 0.9 * m + 0.1 * g[k], 0.999 * v + 0.001 * g[k] ** 2
                st[k] = (m, v)
                p[k] = p[k] - lr * (m / (1 - 0.9**t)) / (np.sqrt(v / (1 - 0.999**t)) + 1e-8)
    return p


# ---------------- 1 項：畳み込み層 ----------------


def test_output_length_formula():
    """出力の長さ ⌊(T + 2P − K)/S⌋ + 1。T = 200、K = 25：P = 0・S = 1 で 176、P = 12・S = 1 で 200、P = 0・S = 2 で 88。"""
    f = lambda T, K, P, S: (T + 2 * P - K) // S + 1
    assert (f(200, 25, 0, 1), f(200, 25, 12, 1), f(200, 25, 0, 2)) == (176, 200, 88)
    x = np.random.default_rng(0).normal(size=200)
    assert len(np.correlate(x, BURST, 'valid')) == 176
    assert len(np.correlate(np.pad(x, 12), BURST, 'valid')) == 200
    assert len(np.correlate(x, BURST, 'valid')[::2]) == 88


def test_parameter_count():
    """長さ 200 の入力から 4 チャネル × 176 の出力をつくるとき、全結合なら重み 200 × 704 = 140800 個、畳み込み（幅 25）なら 25 × 4 + 4 = 104 個。"""
    assert 200 * 4 * 176 == 140800 and 25 * 4 + 4 == 104


def test_shift_equivariance_and_pooling_invariance():
    """入力をずらすと、畳み込みの出力も同じだけずれる（端を除く）。時間方向の最大値はずれによらない。"""
    rng = np.random.default_rng(1)
    x = np.zeros(200)
    x[50:75] = BURST
    x += 0.1 * rng.normal(size=200)
    xs = np.roll(x, 30)
    y0, y1 = np.correlate(x, BURST, 'valid'), np.correlate(xs, BURST, 'valid')
    assert np.allclose(y1[30:], y0[:-30])
    assert math.isclose(y0.max(), y1.max())


def test_receptive_field():
    """幅 K の畳み込みを L 層重ねると、受容野は L(K − 1) + 1。幅 3 を 4 層で 9、幅 25 を 2 層で 49。"""
    rf = lambda K, L: L * (K - 1) + 1
    assert (rf(3, 4), rf(25, 2)) == (9, 49)
    # 数値で確かめる：インパルスを幅 3 の畳み込みに 4 回通すと 9 サンプルに広がる
    x = np.zeros(41)
    x[20] = 1
    for _ in range(4):
        x = np.convolve(x, np.ones(3), 'same')
    assert np.count_nonzero(x) == 9


# ---------------- 2 項：1 次元 CNN ----------------


def test_burst_detection_comparison():
    """短い振動（振幅 2.5）がランダムな位置に現れるかの判定（学習 400、テスト 2000）。テスト正答率は
    生の信号のロジスティック回帰 0.508、パワースペクトルのロジスティック回帰（C = 0.01）0.828、
    1 次元 CNN（フィルタ 4 個）0.940、真の波形を知っている整合フィルタ 0.966。学習したフィルタの 1 つは真の波形と相関 0.84。"""
    X, y = _data(400, 0)
    Xt, yt = _data(2000, 1)
    assert round(LogisticRegression(max_iter=2000).fit(X, y).score(Xt, yt), 3) == 0.508
    P = lambda X: np.abs(np.fft.rfft(X)) ** 2
    assert round(LogisticRegression(max_iter=5000, C=0.01).fit(P(X), y).score(P(Xt), yt), 3) == 0.828
    p = _train_cnn(X, y)
    assert round(float(np.mean((_fwd(p, Xt)[3] > 0) == yt)), 3) == 0.940
    mf = lambda X: np.array([np.max(np.correlate(x, BURST, 'valid')) for x in X])[:, None]
    assert round(LogisticRegression().fit(mf(X), y).score(mf(Xt), yt), 3) == 0.966
    cors = sorted(abs(np.corrcoef(p['K'][:, f], BURST)[0, 1]) for f in range(4))
    assert round(cors[-1], 2) == 0.84


def test_cnn_gradient():
    """1 次元 CNN の逆伝播の勾配は、中心差分と相対誤差 10⁻⁶ 未満で一致する（最大値プーリングの選ぶ位置が変わらない範囲）。"""
    X, y = _data(40, 3)
    rng = np.random.default_rng(0)
    p = {'K': rng.normal(0, 0.3, (W, 4)), 'c': np.zeros(4), 'w': rng.normal(0, 0.5, 4), 'b': 0.0}

    def loss(p):
        z = _fwd(p, X)[3]
        return float(np.mean(np.logaddexp(0, z) - y * z))

    g = _grad(p, X, y)
    for (i, j) in [(0, 0), (12, 1), (24, 3)]:
        Kp, Km = p['K'].copy(), p['K'].copy()
        Kp[i, j] += 1e-6
        Km[i, j] -= 1e-6
        num = (loss({**p, 'K': Kp}) - loss({**p, 'K': Km})) / 2e-6
        assert abs(num - g['K'][i, j]) / abs(num) < 1e-6
