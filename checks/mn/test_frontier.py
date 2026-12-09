"""数理神経科学 13 章「研究の最前線」1 項（低次元ダイナミクス）の講義の主張の検算。

人工的な集団活動（乱数の種を固定）で、主成分分析と線形ダイナミクスの当てはめを確かめる。
"""
import math

import numpy as np


def rotating_population(N=60, T=2000, dt=0.01, f=2.0, noise=0.5, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(T) * dt
    Z = np.vstack([np.cos(2 * math.pi * f * t), np.sin(2 * math.pi * f * t)])
    C = rng.normal(0, 1, (N, 2))
    X = C @ Z + noise * rng.normal(0, 1, (N, T))
    return X - X.mean(1, keepdims=True), dt


def pca(X):
    U, S, _ = np.linalg.svd(X, full_matrices=False)
    return U, S**2 / np.sum(S**2), S**2


def fit_dynamics(X, U, dt, k=2):
    P = U[:, :k].T @ X
    dP = np.gradient(P, dt, axis=1)
    M = dP @ np.linalg.pinv(P)
    res = dP - M @ P
    r2 = 1 - np.sum(res**2) / np.sum((dP - dP.mean(1, keepdims=True)) ** 2)
    skew = np.linalg.norm((M - M.T) / 2) / np.linalg.norm(M)
    return M, r2, skew


def test_rotating_latent_is_two_dimensional():
    """60 個の細胞が 2 次元の回転（2 Hz）＋雑音（標準偏差 0.5）：上位 2 主成分で分散の 79 %（0.450 + 0.343）、3 番目以降は各 0.5 % 程度。
    参加率（PR = (Σλ)²/Σλ²）は約 3.1。"""
    X, _ = rotating_population()
    _, ve, lam = pca(X)
    assert [round(v, 3) for v in ve[:3]] == [0.450, 0.343, 0.005]
    assert round(ve[:2].sum(), 2) == 0.79
    assert round(lam.sum() ** 2 / np.sum(lam**2), 1) == 3.1


def test_rotation_frequency_recovered():
    """上位 2 主成分の空間で dP/dt = M P を最小二乗で当てはめると、固有値は約 0.008 ± 12.45i /s、回転の周波数 1.98 Hz（真の値 2 Hz）。
    M の反対称部分の大きさの割合は 0.99。"""
    X, dt = rotating_population()
    U, _, _ = pca(X)
    M, _, skew = fit_dynamics(X, U, dt)
    ev = np.linalg.eigvals(M)
    assert round(abs(ev[0].imag), 2) == 12.45
    assert round(abs(ev[0].imag) / (2 * math.pi), 2) == 1.98
    assert abs(ev[0].real) < 0.05
    assert round(skew, 2) == 0.99


def test_sequence_also_looks_rotational():
    """回転のダイナミクスをもたない「順番に山が来るだけ」の活動（60 個、山の時刻は 0.1〜0.9 s に一様、幅 0.1 s）でも、
    上位 2 主成分の空間では回転に見える：固有値の虚部 5.91 /s、反対称部分の割合 0.96、当てはまり R² = 0.79。"""
    rng = np.random.default_rng(0)
    rng.normal(0, 1, (60, 2))  # rotating_population と同じ乱数の消費（種の再現のため）
    rng.normal(0, 1, (60, 2000))
    t = np.linspace(0, 1, 200)
    ti = np.sort(rng.uniform(0.1, 0.9, 60))
    X = np.exp(-(t[None, :] - ti[:, None]) ** 2 / (2 * 0.1**2))
    X = X - X.mean(1, keepdims=True)
    U, ve, _ = pca(X)
    assert [round(v, 3) for v in ve[:2]] == [0.483, 0.265]
    M, r2, skew = fit_dynamics(X, U, t[1] - t[0])
    assert round(abs(np.linalg.eigvals(M)[0].imag), 2) == 5.91
    assert round(skew, 2) == 0.96 and round(r2, 2) == 0.79
