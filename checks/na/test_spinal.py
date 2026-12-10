"""神経解剖・生理 5 章「脊髄と末梢神経」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp


# ---------------- 1 項：脊髄の構造 ----------------


def test_spinal_segments():
    """脊髄神経は頸 8・胸 12・腰 5・仙 5・尾 1 の計 31 対。"""
    assert 8 + 12 + 5 + 5 + 1 == 31


# ---------------- 2 項：反射弓 ----------------


def test_stretch_reflex_latency():
    """膝蓋腱反射の潜時の見積もり：感覚線維 0.5 m を 70 m/s、運動線維 0.5 m を 60 m/s、脊髄のシナプス 1 ms、神経筋接合部 1 ms で 17.5 ms。"""
    assert round((0.5 / 70 + 0.5 / 60 + 2e-3) * 1e3, 1) == 17.5


def test_delayed_feedback_oscillation():
    """遅れ τ のある負帰還 x′(t) = −K x(t − τ) は、Kτ = π/2 で振動が持続し（周期 4τ）、それより大きいと発散する（記号計算で s = jω、ωτ = π/2、ω = K を確認）。
    τ = 25 ms なら K = 62.8 s⁻¹、周期 100 ms（10 Hz）。数値計算でも K = 50 は減衰、K = 75 は増大。"""
    w, tau, K = sp.symbols('omega tau K', positive=True)
    s = sp.I * w
    expr = (s + K * sp.exp(-s * tau)).subs({w: K, tau: sp.pi / (2 * K)})
    assert sp.simplify(sp.expand_complex(expr)) == 0
    assert round(math.pi / 2 / 0.025, 1) == 62.8 and math.isclose(4 * 0.025, 0.1)

    def run(Kv, tau_=0.025, dt=1e-4, T=2.0):
        d = int(tau_ / dt)
        x = np.zeros(int(T / dt) + d)
        x[:d + 1] = 1.0
        for i in range(d, len(x) - 1):
            x[i + 1] = x[i] - Kv * x[i - d] * dt
        return np.abs(x[-2000:]).max()

    assert run(50) < 0.05 and run(75) > 1.0


# ---------------- 3 項：末梢神経 ----------------


def test_temporal_dispersion():
    """30 cm 先で、速さ 70 m/s と 40 m/s の線維の活動電位の到着は 4.3 ms と 7.5 ms で、3.2 ms ずれる（時間的分散）。"""
    a, b = 0.3 / 70 * 1e3, 0.3 / 40 * 1e3
    assert (round(a, 1), round(b, 1), round(b - a, 1)) == (4.3, 7.5, 3.2)


def test_nerve_conduction_velocity():
    """神経伝導検査：肘と手首で刺激し、2 点間 25 cm、潜時の差 4.2 ms なら伝導速度 59.5 m/s（神経筋接合部の遅れは差で消える）。"""
    assert round(0.25 / 4.2e-3, 1) == 59.5
