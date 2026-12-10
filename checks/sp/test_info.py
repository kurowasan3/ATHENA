"""信号処理 7 章「情報理論」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp
from scipy.optimize import minimize_scalar


def Hb(p):
    return 0.0 if p in (0, 1) else -p * math.log2(p) - (1 - p) * math.log2(1 - p)


def H(q):
    q = np.asarray(q, float)
    q = q[q > 0]
    return float(-np.sum(q * np.log2(q)))


# ---------------- 1 項：エントロピー ----------------


def test_binary_entropy_values():
    """H(0.5) = 1 bit（最大）、H(0.1) = 0.469 bit、H(0.04) = 0.242 bit。"""
    assert Hb(0.5) == 1.0
    assert round(Hb(0.1), 3) == 0.469 and round(Hb(0.04), 3) == 0.242


def test_uniform_maximizes_entropy():
    """N 個の値をとる分布のエントロピーは一様分布で最大の log₂ N（8 個なら 3 bit）。ランダムな分布はそれを超えない。"""
    rng = np.random.default_rng(0)
    assert H(np.full(8, 1 / 8)) == 3.0
    for _ in range(200):
        q = rng.dirichlet(np.ones(8))
        assert H(q) <= 3.0 + 1e-12


def test_spike_train_entropy_rate():
    """1 ms の区間ごとに確率 p で発火するとみなす。40 Hz（p = 0.04）なら 0.242 bit/区間 → 242 bit/s、スパイク 1 本あたり 6.06 bit。
    1 Hz（p = 0.001）なら 11.4 bit/s。"""
    assert round(Hb(0.04) * 1000) == 242
    assert round(Hb(0.04) / 0.04, 2) == 6.06
    assert round(Hb(0.001) * 1000, 1) == 11.4


def test_gaussian_differential_entropy():
    """ガウス分布 N(0, σ²) の微分エントロピーは ½ log₂(2πeσ²)。σ = 1 で 2.047 bit。σ を 2 倍にすると 1 bit 増える。"""
    s = sp.symbols('sigma', positive=True)
    x = sp.symbols('x', real=True)
    p = sp.exp(-x**2 / (2 * s**2)) / sp.sqrt(2 * sp.pi * s**2)
    h = sp.integrate(-p * sp.log(p, 2), (x, -sp.oo, sp.oo))
    assert sp.simplify(h - sp.log(2 * sp.pi * sp.E * s**2, 2) / 2) == 0
    assert round(0.5 * math.log2(2 * math.pi * math.e), 3) == 2.047
    assert math.isclose(0.5 * math.log2(2 * math.pi * math.e * 4) - 0.5 * math.log2(2 * math.pi * math.e), 1.0)


# ---------------- 2 項：相互情報量 ----------------


def mi_joint(P):
    P = np.asarray(P, float)
    return H(P.sum(1)) + H(P.sum(0)) - H(P.ravel())


def test_mi_equals_kl_and_is_nonnegative():
    """I(X;Y) = H(X) + H(Y) − H(X,Y) = D_KL(p(x,y) ‖ p(x)p(y)) ≥ 0。独立なら 0。"""
    rng = np.random.default_rng(1)
    for _ in range(100):
        P = rng.dirichlet(np.ones(12)).reshape(3, 4)
        px, py = P.sum(1), P.sum(0)
        kl = float(np.sum(P * np.log2(P / np.outer(px, py))))
        assert math.isclose(mi_joint(P), kl, abs_tol=1e-12) and kl >= -1e-12
    assert abs(mi_joint(np.outer([0.3, 0.7], [0.2, 0.5, 0.3]))) < 1e-12


def bsc_joint(px1, eps):
    px = np.array([1 - px1, px1])
    return px[:, None] * np.array([[1 - eps, eps], [eps, 1 - eps]])


def test_bsc_mutual_information():
    """2 値対称通信路（誤り確率 ε）に等確率の入力：I = 1 − H(ε)。ε = 0.1 で 0.531 bit、0.01 で 0.919 bit、0.25 で 0.189 bit。"""
    for eps, v in [(0.1, 0.531), (0.01, 0.919), (0.25, 0.189)]:
        assert round(mi_joint(bsc_joint(0.5, eps)), 3) == v
        assert math.isclose(mi_joint(bsc_joint(0.5, eps)), 1 - Hb(eps))


def test_data_processing_inequality():
    """S → R → Z（ε = 0.1 の通信路を 2 段）：I(S;R) = 0.531、I(S;Z) は実効的な誤り 0.18 の通信路と同じで 0.320。処理で情報は増えない。"""
    e2 = 2 * 0.1 * 0.9
    assert round(e2, 2) == 0.18
    assert round(1 - Hb(e2), 3) == 0.320
    rng = np.random.default_rng(2)
    for _ in range(50):
        A = rng.dirichlet(np.ones(3), size=2)  # S（2 値）→ R（3 値）
        B = rng.dirichlet(np.ones(4), size=3)  # R → Z（4 値）
        ps = np.array([0.4, 0.6])
        assert mi_joint(ps[:, None] * (A @ B)) <= mi_joint(ps[:, None] * A) + 1e-12


# ---------------- 3 項：通信路容量 ----------------


def test_bsc_capacity_at_uniform_input():
    """ε = 0.1 の 2 値対称通信路で、入力の確率 p を動かして相互情報量を最大にすると p = 0.5、容量 0.531 bit/回。"""
    res = minimize_scalar(lambda p: -mi_joint(bsc_joint(p, 0.1)), bounds=(0.01, 0.99), method='bounded')
    assert abs(res.x - 0.5) < 1e-4 and round(-res.fun, 3) == 0.531


def test_shannon_hartley():
    """帯域 B、SNR の通信路の容量 C = B log₂(1 + SNR)：100 Hz・SNR 15 で 400 bit/s、100 Hz・SNR 1 で 100 bit/s、30 Hz・SNR 3 で 60 bit/s。"""
    assert [B * math.log2(1 + S) for B, S in [(100, 15), (100, 1), (30, 3)]] == [400.0, 100.0, 60.0]


def wolpaw_itr(N, P):
    return math.log2(N) + (P * math.log2(P) if P > 0 else 0) + ((1 - P) * math.log2((1 - P) / (N - 1)) if P < 1 else 0)


def test_wolpaw_itr():
    """Wolpaw の情報伝達率（N 択、正答率 P、誤りは他の N − 1 択に一様）：2 択 90 % で 0.531 bit/試行（2 値対称通信路と同じ）、
    4 択 90 % で 1.373、4 択 70 % で 0.643、36 択 90 % で 4.188、2 択 50 % で 0。4 択 90 %・1 試行 4 s なら 20.6 bit/分。"""
    vals = [round(wolpaw_itr(N, P), 3) for N, P in [(2, 0.9), (4, 0.9), (4, 0.7), (36, 0.9), (2, 0.5)]]
    assert vals == [0.531, 1.373, 0.643, 4.188, 0.0]
    assert round(wolpaw_itr(4, 0.9) * 15, 1) == 20.6
    # 一様な誤りの N 択通信路の相互情報量に一致する
    N, P = 4, 0.9
    W = np.full((N, N), (1 - P) / (N - 1))
    np.fill_diagonal(W, P)
    assert math.isclose(mi_joint(np.full(N, 1 / N)[:, None] * W), wolpaw_itr(N, P))
