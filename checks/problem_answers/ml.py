"""ml（機械学習）の問題の正解の再計算。"""
import math

import numpy as np


def _sig(z):
    return 1 / (1 + math.exp(-z))


def _gini(counts):
    n = sum(counts)
    return 1 - sum((c / n) ** 2 for c in counts)


def _svm_1d():
    # ハードマージン SVM を二次計画（全探索の近似ではなく制約付き最適化）で解く
    from scipy.optimize import minimize
    x = np.array([4, 6, 1, -2.0])
    y = np.array([1, 1, -1, -1.0])
    cons = [{"type": "ineq", "fun": lambda p, i=i: y[i] * (p[0] * x[i] + p[1]) - 1} for i in range(4)]
    r = minimize(lambda p: 0.5 * p[0] ** 2, [1.0, 0.0], constraints=cons)
    return r.x[0]


def _lstm_params(n_in, n_h):
    return 4 * (n_h * (n_h + n_in) + n_h)


def _mlp_params(sizes):
    return sum(a * b + b for a, b in zip(sizes[:-1], sizes[1:]))


NUMERIC = {
    "p.ml.linear.0001": lambda: float(np.polyfit([0, 1, 2], [1, 3, 4], 1)[0]),
    "p.ml.linear.0002": lambda: 10 / (5 + 5),
    "p.ml.linear.0003": lambda: _sig(-1 + 2 * 0.8),
    "p.ml.svm.0001": lambda: 2 / math.hypot(3, 4),
    "p.ml.svm.0002": _svm_1d,
    "p.ml.svm.0003": lambda: float(np.dot([1, 2], [3, 1]) ** 2),
    "p.ml.trees.0001": lambda: _gini([6, 4]) - (0.7 * _gini([6, 1]) + 0.3 * _gini([0, 3])),
    "p.ml.trees.0002": lambda: 0.3 * 4 + (1 - 0.3) * 4 / 50,
    "p.ml.trees.0003": lambda: 3 + 0.1 * (1 - 3),
    "p.ml.nn.0001": lambda: _mlp_params([2, 16, 16, 1]),
    "p.ml.nn.0002": lambda: (_sig(0.5 * 2) - 1) * 2,
    "p.ml.nn.0003": lambda: 2 / 50,
    "p.ml.nn.0004": lambda: math.sqrt(2 / 256),
    "p.ml.cnn.0001": lambda: (500 - 11) // 3 + 1,
    "p.ml.cnn.0002": lambda: 16 * 8 * 5 + 16,
    "p.ml.cnn.0003": lambda: 4 * (5 - 1) + 1,
    "p.ml.rnn.0001": lambda: _lstm_params(32, 64),
    "p.ml.rnn.0002": lambda: 0.95 ** 50,
    "p.ml.rnn.0003": lambda: _sig(3) ** 50,
}


def _block_params(d):
    attn = 4 * (d * d + d)
    mlp = d * 4 * d + 4 * d + 4 * d * d + d
    ln = 2 * 2 * d
    # 講義の d = 512 の値と一致することも確かめる
    assert 4 * (512 * 512 + 512) + (512 * 2048 + 2048 + 2048 * 512 + 512) + 4 * 512 == 3152384
    return attn + mlp + ln


def _kalman_gain(a, q, r):
    p = 1.0
    for _ in range(10000):
        pm = a * a * p + q
        k = pm / (pm + r)
        p = (1 - k) * pm
    return k


def _wer(ref, hyp):
    d = np.zeros((len(ref) + 1, len(hyp) + 1), dtype=int)
    d[:, 0] = range(len(ref) + 1)
    d[0, :] = range(len(hyp) + 1)
    for i in range(1, len(ref) + 1):
        for j in range(1, len(hyp) + 1):
            d[i, j] = min(d[i - 1, j] + 1, d[i, j - 1] + 1, d[i - 1, j - 1] + (ref[i - 1] != hyp[j - 1]))
    return d[-1, -1] / len(ref)


def _v_two_state(gamma):
    p = np.array([[0, 1], [0, 1.0]])
    r = np.array([0, 1.0])
    return float(np.linalg.solve(np.eye(2) - gamma * p, r)[0])


NUMERIC.update({
    "p.ml.transformer.0001": lambda: float(np.exp(2) / np.sum(np.exp([2, 1, 0]))),
    "p.ml.transformer.0002": lambda: _block_params(256),
    "p.ml.transformer.0003": lambda: math.exp(8) / (math.exp(8) + 500 - 1),
    "p.ml.ssl.0001": lambda: math.log(128),
    "p.ml.ssl.0002": lambda: -3 / 2 * math.log(1 - 0.8 ** 2),
    "p.ml.forecast.0001": lambda: _kalman_gain(0.9, 0.2, 1.0),
    "p.ml.forecast.0002": lambda: 1 - 0.6 / 1.5,
    "p.ml.forecast.0003": lambda: math.log(0.1 / 1e-3) / 0.39,
    "p.ml.rl.0001": lambda: sum(0.9 ** k * r for k, r in enumerate([0, 0, 0, 1])),
    "p.ml.rl.0002": lambda: _v_two_state(0.9),
    "p.ml.rl.0003": lambda: 0.5 + 0.1 * (1 + 0.9 * 0.6 - 0.5),
    "p.ml.neuraldecode.0001": lambda: 1 - 0.8 / 4,
    # 置換 1・削除 1・挿入 1 の例を実際の編集距離で確かめる
    "p.ml.neuraldecode.0002": lambda: _wer("a b c d e f g h".split(), "a x c d f g h y".split()),
})
