"""機械学習 10 章「強化学習」の講義の主張の検算。"""
import math
from fractions import Fraction

import numpy as np

S, GAMMA, SLIP = 5, 0.9, 0.1


def _corridor():
    """5 つの状態の廊下。行動は左・右、確率 0.1 で逆に滑る。右端（状態 4）に入ると報酬 1 で終了。"""
    P = np.zeros((2, S, S))
    Rw = np.zeros((2, S))
    for s in range(S - 1):
        for a in (0, 1):
            d = -1 if a == 0 else 1
            for dd, p in ((d, 1 - SLIP), (-d, SLIP)):
                s2 = min(max(s + dd, 0), S - 1)
                P[a, s, s2] += p
                if s2 == S - 1:
                    Rw[a, s] += p
    P[:, S - 1, S - 1] = 1
    return P, Rw


def _value_iteration(P, Rw, tol=1e-6):
    V, k = np.zeros(S), 0
    while True:
        Qv = Rw + GAMMA * P @ V
        Vn = Qv.max(0)
        k += 1
        if abs(Vn - V).max() < tol:
            return Vn, Rw + GAMMA * P @ Vn, k
        V = Vn


# ---------------- 1 項：マルコフ決定過程 ----------------


def test_policy_evaluation_linear_system():
    """でたらめな方策（左右を 1/2 ずつ）の価値は (I − γP_π)V = R_π を解いて、状態 0〜3 で 0.275・0.336・0.472・0.712。"""
    P, Rw = _corridor()
    V = np.linalg.solve(np.eye(S) - GAMMA * 0.5 * (P[0] + P[1]), 0.5 * (Rw[0] + Rw[1]))
    assert np.allclose(np.round(V, 3), [0.275, 0.336, 0.472, 0.712, 0])


def test_discounted_return():
    """報酬 1 を k ステップ後に受け取ると、割引した価値は γ^(k−1)。γ = 0.9 で 4 ステップ後なら 0.729。"""
    assert round(GAMMA**3, 3) == 0.729


# ---------------- 2 項：価値関数 ----------------


def test_value_iteration():
    """価値反復は 21 回で変化が 10⁻⁶ 未満になり、最適価値は 0.674・0.757・0.860・0.977。最適方策はどの状態でも右。
    縮小写像の一般的な上限からの見積もり log(10⁻⁶)/log 0.9 ≈ 131 回より速い。"""
    P, Rw = _corridor()
    V, Q, k = _value_iteration(P, Rw)
    assert k == 21
    assert np.allclose(np.round(V, 3), [0.674, 0.757, 0.860, 0.977, 0])
    assert list(Q.argmax(0)[:4]) == [1, 1, 1, 1]
    assert round(math.log(1e-6) / math.log(0.9)) == 131


def test_bellman_optimality_fixed_point():
    """最適価値はベルマン最適方程式 V = max_a (R_a + γ P_a V) を満たす（残差 10⁻⁵ 未満）。"""
    P, Rw = _corridor()
    V, _, _ = _value_iteration(P, Rw, tol=1e-10)
    assert abs((Rw + GAMMA * P @ V).max(0) - V).max() < 1e-5


def test_q_learning_converges():
    """Q 学習（学習率 0.1、ε = 0.2 の ε 貪欲）。最適な Q との差の最大は 10・100・500・2000 エピソード後に 0.794・0.327・0.026・0.021。
    2000 エピソード（計 11536 ステップ）後の貪欲方策は最適（どの状態でも右）。"""
    P, Rw = _corridor()
    _, Qs, _ = _value_iteration(P, Rw, tol=1e-12)
    rng = np.random.default_rng(0)
    Q = np.zeros((S, 2))
    errs, steps = {}, 0
    for ep in range(1, 2001):
        s = 0
        while s != S - 1:
            a = rng.integers(2) if rng.random() < 0.2 else int(np.argmax(Q[s] + 1e-9 * rng.random(2)))
            s2 = rng.choice(S, p=P[a, s])
            r = 1.0 if s2 == S - 1 else 0.0
            Q[s, a] += 0.1 * (r + (0 if s2 == S - 1 else GAMMA * Q[s2].max()) - Q[s, a])
            s, steps = s2, steps + 1
        if ep in (10, 100, 500, 2000):
            errs[ep] = round(float(np.abs(Q[:S - 1] - Qs[:, :S - 1].T).max()), 3)
    assert errs == {10: 0.794, 100: 0.327, 500: 0.026, 2000: 0.021}
    assert steps == 11536 and list(Q[:4].argmax(1)) == [1, 1, 1, 1]


# ---------------- 3 項：方策勾配 ----------------

P_ARM = np.array([0.2, 0.5, 0.8])


def _softmax(t):
    e = np.exp(t - t.max())
    return e / e.sum()


def test_policy_gradient_variance_with_baseline():
    """3 本腕のバンディット（当たり確率 0.2・0.5・0.8）、方策はソフトマックス、θ = 0（一様）。真の勾配は π_k(p_k − J) = (−0.1, 0, 0.1)。
    REINFORCE の推定量 (r − b)∇log π の分散（3 成分の和、厳密計算）は、b = 0 で 47/150 = 0.313、b = J = 0.5 で 22/150 = 0.147。"""
    pi = [Fraction(1, 3)] * 3
    p = [Fraction(1, 5), Fraction(1, 2), Fraction(4, 5)]
    J = sum(a * b for a, b in zip(pi, p))
    true = [pi[k] * (p[k] - J) for k in range(3)]
    assert true == [Fraction(-1, 10), 0, Fraction(1, 10)]
    out = []
    for b in (0, J):
        m2 = 0
        for a in range(3):
            G = [(1 if k == a else 0) - pi[k] for k in range(3)]
            GG = sum(x * x for x in G)
            for r, pr in ((1, p[a]), (0, 1 - p[a])):
                m2 += pi[a] * pr * (r - b) ** 2 * GG
        out.append(m2 - sum(x * x for x in true))
    assert out == [Fraction(47, 150), Fraction(22, 150)]


def test_reinforce_training():
    """学習率 0.1 で 500 回、200 回の試行で平均。最良の腕を選ぶ確率の平均は、基準なし 0.953、基準あり（報酬の移動平均）0.954。
    その確率が 0.9 を超えた試行の割合は 0.945 と 1.000。"""
    def run(base, seed):
        rng = np.random.default_rng(seed)
        th, avg = np.zeros(3), 0.0
        for _ in range(500):
            pi = _softmax(th)
            a = rng.choice(3, p=pi)
            r = float(rng.random() < P_ARM[a])
            th += 0.1 * (r - (avg if base else 0.0)) * (np.eye(3)[a] - pi)
            avg += 0.05 * (r - avg)
        return _softmax(th)[2]

    res = []
    for base in (False, True):
        v = np.array([run(base, s) for s in range(200)])
        res.append((round(float(v.mean()), 3), round(float(np.mean(v > 0.9)), 3)))
    assert res == [(0.953, 0.945), (0.954, 1.0)]
