"""電子工学・制御工学 8 章「制御理論とフィードバック制御」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp
from scipy import linalg, signal


# ---------------- 1 項：伝達関数と安定性 ----------------


def test_second_order_overshoot():
    """2 次系 ω_n²/(s² + 2ζω_n s + ω_n²) のステップ応答の行き過ぎ exp(−πζ/√(1 − ζ²))：ζ = 0.3・0.5・0.7 で 37.2・16.3・4.6 %（シミュレーションと一致）。"""
    for z, os in ((0.3, 37.2), (0.5, 16.3), (0.7, 4.6)):
        t = np.linspace(0, 30, 30001)
        _, y = signal.step(([1], [1, 2 * z, 1]), T=t)
        assert round(float((y.max() - 1) * 100), 1) == os
        assert round(100 * math.exp(-math.pi * z / math.sqrt(1 - z * z)), 1) == os


def test_routh_stability_limit():
    """開ループ K/(s(s + 1)(s + 2)) に単位帰還をかけた特性方程式 s³ + 3s² + 2s + K = 0。ラウスの判定で安定は 0 < K < 6（記号計算）。
    K = 5.9 で最大の実部 −0.0046、K = 6.1 で +0.0045。"""
    K = sp.symbols('K', positive=True)
    # ラウス表の 1 列目：1、3、(3·2 − K)/3、K
    assert sp.solve(sp.Eq((3 * 2 - K) / 3, 0), K) == [6]
    r = lambda k: max(np.roots([1, 3, 2, k]).real)
    assert (round(r(5.9), 4), round(r(6.1), 4)) == (-0.0046, 0.0045)


# ---------------- 2 項：PID 制御 ----------------


def _arm(Kp, Kd, Ki, T=6.0, dt=1e-4, dist=-0.05, td=3.0):
    """関節 J θ'' + b θ' = u + d（J = 0.01 kg·m²、b = 0.1 N·m·s）。目標 1 rad、3 s から外乱 −0.05 N·m。"""
    J, b = 0.01, 0.1
    th = om = I = 0.0
    n = int(T / dt)
    out = np.zeros(n)
    for i in range(n):
        e = 1.0 - th
        I += e * dt
        u = Kp * e - Kd * om + Ki * I
        d = dist if i * dt >= td else 0.0
        om += (u + d - b * om) / J * dt
        th += om * dt
        out[i] = th
    return out


def test_pid_comparison():
    """P（K_p = 2）：行き過ぎ 30.5 %、±2 % に収まるまで 0.77 s、外乱の後の誤差 0.025 rad（= 0.05/K_p）。
    PD（K_d = 0.2）：行き過ぎ 0、0.46 s、外乱の後 0.025 rad。PID（K_i = 2）：行き過ぎ 11.1 %、2.13 s、外乱の 3 s 後の誤差 0.0008 rad。"""
    dt = 1e-4
    res = []
    for g in ((2, 0, 0), (2, 0.2, 0), (2, 0.2, 2)):
        y = _arm(*g)
        pre = y[:int(3 / dt)]
        band = np.nonzero(abs(pre - 1) > 0.02)[0]
        res.append((round(float(max(pre.max() - 1, 0) * 100), 1), round((band[-1] + 1) * dt, 2), round(float(1 - y[-1]), 4)))
    assert res == [(30.5, 0.77, 0.025), (0.0, 0.46, 0.025), (11.1, 2.13, 0.0008)]
    assert 0.05 / 2 == 0.025


# ---------------- 3 項：状態空間法 ----------------


def test_controllability():
    """2 重積分器 A = [[0, 1], [0, 0]]、B = [0, 1]ᵀ の可制御性行列 [B, AB] は階数 2。"""
    A = np.array([[0, 1], [0, 0.0]])
    B = np.array([[0], [1.0]])
    assert np.linalg.matrix_rank(np.hstack([B, A @ B])) == 2


def test_pole_placement():
    """2 重積分器に u = −Kx。K = [k₁, k₂] で閉ループの特性多項式は s² + k₂s + k₁（記号計算）。極を −2 ± 2j に置くには K = [8, 4]。"""
    s, k1, k2 = sp.symbols('s k1 k2')
    A = sp.Matrix([[0, 1], [0, 0]])
    B = sp.Matrix([0, 1])
    cp = (s * sp.eye(2) - (A - B * sp.Matrix([[k1, k2]]))).det()
    assert sp.expand(cp - (s**2 + k2 * s + k1)) == 0
    target = sp.expand((s + 2 - 2 * sp.I) * (s + 2 + 2 * sp.I))
    assert sp.solve([sp.Eq(k2, target.coeff(s, 1)), sp.Eq(k1, target.coeff(s, 0))], [k1, k2]) == {k1: 8, k2: 4}


def test_lqr_double_integrator():
    """2 重積分器、Q = I、R = 1 の LQR：リカッチ方程式の解から K = [1, √3]、閉ループの極 −0.866 ± 0.5j。"""
    A = np.array([[0, 1], [0, 0.0]])
    B = np.array([[0], [1.0]])
    P = linalg.solve_continuous_are(A, B, np.eye(2), np.eye(1))
    K = (B.T @ P)[0]
    assert np.allclose(K, [1, math.sqrt(3)])
    ev = np.sort_complex(np.linalg.eigvals(A - B @ K[None, :]))
    assert np.allclose(ev, [-math.sqrt(3) / 2 - 0.5j, -math.sqrt(3) / 2 + 0.5j])
