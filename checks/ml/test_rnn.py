"""機械学習 6 章「RNN・LSTM・GRU」の講義の主張の検算（numpy で実装）。"""
import math

import numpy as np
import sympy as sp

N = 64


def _sig(z):
    return 1 / (1 + np.exp(-z))


# ---------------- 1 項：再帰型ネットワーク ----------------


def test_linear_rnn_is_iir_filter():
    """1 次元の線形 RNN h_t = a h_{t−1} + x_t は 1 次の IIR フィルタで、インパルス応答は a^t。a = 0.8 で 10 ステップ後 0.107。"""
    a = 0.8
    h, out = 0.0, []
    for t in range(11):
        h = a * h + (1.0 if t == 0 else 0.0)
        out.append(h)
    assert np.allclose(out, a ** np.arange(11))
    assert round(out[10], 3) == 0.107


def test_parameter_counts():
    """入力 64、隠れ 128 のとき、単純な RNN 24704、GRU 74112、LSTM 98816 個（バイアスを含む、出力層を除く）。"""
    m, n = 64, 128
    one = n * (m + n) + n
    assert (one, 3 * one, 4 * one) == (24704, 74112, 98816)


def test_reservoir_memory_fades():
    """隠れ 100 の tanh RNN（重みは固定、スペクトル半径 0.9）に ±1 の乱数列を入れ、隠れ状態から d ステップ前の入力を線形に読み出す。
    テストの正答率は d = 1・5・10・20・40 で 1.000・1.000・0.991・0.503・0.472。"""
    n = 100
    rng = np.random.default_rng(0)
    W = rng.normal(0, 1 / math.sqrt(n), (n, n))
    W *= 0.9 / max(abs(np.linalg.eigvals(W)))
    U = rng.normal(0, 1, n)
    x = rng.choice([-1.0, 1.0], 6000)
    H = np.zeros((6000, n))
    h = np.zeros(n)
    for t in range(6000):
        h = np.tanh(W @ h + 0.5 * U * x[t])
        H[t] = h
    acc = []
    for d in (1, 5, 10, 20, 40):
        Htr, ytr = H[500:4000], x[500 - d:4000 - d]
        w = np.linalg.solve(Htr.T @ Htr + 1e-2 * np.eye(n), Htr.T @ ytr)
        acc.append(round(float(np.mean(np.sign(H[4000:] @ w) == x[4000 - d:6000 - d])), 3))
    assert acc == [1.0, 1.0, 0.991, 0.503, 0.472]


# ---------------- 2 項：勾配消失 ----------------


def _jac_norms(g, seed, T=100):
    rng = np.random.default_rng(seed)
    W = rng.normal(0, g / math.sqrt(N), (N, N))
    U = rng.normal(0, 1, N)
    x = rng.normal(0, 1, T)
    h, J, out = np.zeros(N), np.eye(N), {}
    for t in range(1, T + 1):
        h = np.tanh(W @ h + U * x[t - 1])
        J = (1 - h**2)[:, None] * W @ J
        if t in (1, 10, 50, 100):
            out[t] = np.linalg.norm(J, 2)
    return out


def test_bptt_jacobian_product():
    """∂h_T/∂h_0 = Π diag(1 − h_t²) W。隠れ 64 の tanh RNN（重みの標準偏差 g/√n、5 回の幾何平均）で、ヤコビ行列のノルムは
    g = 0.5：1・10・50・100 ステップで 0.84・2.1×10⁻⁴・3×10⁻²¹・2.1×10⁻⁴²、g = 1：1.7・0.14・3.9×10⁻⁸・9.6×10⁻¹⁷、
    g = 1.5：2.5・3.7・0.055・1.7×10⁻⁴、g = 3：5.1・250・7×10⁶・1.1×10¹²。"""
    exp = {0.5: [0.84, 0.00021, 3e-21, 2.1e-42], 1.0: [1.7, 0.14, 3.9e-08, 9.6e-17],
           1.5: [2.5, 3.7, 0.055, 0.00017], 3.0: [5.1, 250.0, 7e6, 1.1e12]}
    for g, e in exp.items():
        r = [_jac_norms(g, s) for s in range(5)]
        got = [float('%.2g' % math.exp(np.mean([math.log(x[t]) for x in r]))) for t in (1, 10, 50, 100)]
        assert got == e


def test_linear_rnn_spectral_radius():
    """線形 RNN では ∂h_T/∂h_0 = W^T。スペクトル半径 0.9 の W で ‖W^t‖ は t = 10・50・100 で 0.91・0.014・6.9×10⁻⁵、
    1.1 で 6.8・310・3.6×10⁴。"""
    res = {}
    for r in (0.9, 1.1):
        rng = np.random.default_rng(0)
        W = rng.normal(0, 1 / math.sqrt(N), (N, N))
        W *= r / max(abs(np.linalg.eigvals(W)))
        res[r] = [float('%.2g' % np.linalg.norm(np.linalg.matrix_power(W, t), 2)) for t in (10, 50, 100)]
    assert res == {0.9: [0.91, 0.014, 6.9e-05], 1.1: [6.8, 310.0, 36000.0]}


def test_gradient_clipping_preserves_direction():
    """ノルムが上限 c を超えた勾配を c/‖g‖ 倍する。方向は変わらず、ノルムは c になる。"""
    g = np.array([300.0, -400.0])
    c = 5.0
    gc = g * min(1, c / np.linalg.norm(g))
    assert np.allclose(gc, [3, -4]) and math.isclose(np.linalg.norm(gc), c)


# ---------------- 3 項：LSTM と GRU ----------------


def test_lstm_cell_path_derivative():
    """LSTM の c_t = f_t c_{t−1} + i_t g_t で、∂c_t/∂c_{t−1} = f_t（記号計算、ゲートを固定したとき）。
    f = σ(5) = 0.9933 なら 100 ステップで 0.51 が残る。f = σ(1) = 0.731 なら 2.5×10⁻¹⁴。"""
    f, c, i, g = sp.symbols('f c i g')
    assert sp.diff(f * c + i * g, c) == f
    assert round(float(_sig(5)), 4) == 0.9933 and round(float(_sig(5) ** 100), 2) == 0.51
    assert float('%.2g' % (_sig(1) ** 100)) == 2.5e-14


def test_hand_built_gru_holds_value():
    """更新ゲートを手で設定した 1 ユニットの GRU：h_t = z_t h_{t−1} + (1 − z_t) tanh(3x_t)、z_t = σ(10 − 20 m_t)。
    合図 m = 1 の時刻（t = 0）の入力を書き込み、その後 199 ステップの ±1 の乱数入力の間、0.992 倍を保つ（σ(10)¹⁹⁹ = 0.991 に、乱数入力のわずかな混入が加わる）。"""
    rng = np.random.default_rng(0)
    xs = rng.choice([-1.0, 1.0], 200)
    marks = np.zeros(200)
    marks[0] = 1
    h = 0.0
    for x, m in zip(xs, marks):
        z = _sig(10 - 20 * m)
        h = z * h + (1 - z) * np.tanh(3 * x)
    assert np.sign(h) == xs[0]
    assert round(float(_sig(10) ** 199), 3) == 0.991
    assert round(abs(h) / math.tanh(3), 3) == 0.992
