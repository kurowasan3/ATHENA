"""2 章「受動膜とケーブル理論」の検算。"""

import math

import sympy as sp


def test_rc_step_response():
    t, tau, R, I, EL = sp.symbols("t tau_m R_in I E_L", positive=True)
    V = sp.Function("V")
    sol = sp.dsolve(sp.Eq(tau * V(t).diff(t), -(V(t) - EL) + R * I), V(t), ics={V(0): EL}).rhs
    assert sp.simplify(sol - (EL + R * I * (1 - sp.exp(-t / tau)))) == 0
    # t = tau で 1 - 1/e ≈ 63 %
    assert round(1 - math.exp(-1), 2) == 0.63


def test_rc_example_numbers():
    tau = 2e4 * 1e-6  # s
    assert abs(tau - 0.020) < 1e-12
    area = 4 * math.pi * (1e-3) ** 2
    r_in = 2e4 / area
    assert abs(r_in - 1.6e9) < 0.05e9
    assert round(r_in * 10e-12 * 1000) == 16  # mV


def test_cable_equation_from_conservation():
    a, Ri, Rm, Cm = sp.symbols("a R_i R_m C_m", positive=True)
    x, t = sp.symbols("x t", real=True)
    v = sp.Function("v")(x, t)
    # (π a^2 / R_i) v_xx = 2π a (C_m v_t + v / R_m) に R_m / (2π a) をかけた形
    lhs = (sp.pi * a**2 / Ri) * v.diff(x, 2) * Rm / (2 * sp.pi * a)
    rhs = 2 * sp.pi * a * (Cm * v.diff(t) + v / Rm) * Rm / (2 * sp.pi * a)
    lam2 = a * Rm / (2 * Ri)
    tau = Rm * Cm
    assert sp.simplify(lhs - lam2 * v.diff(x, 2)) == 0
    assert sp.simplify(rhs - (tau * v.diff(t) + v)) == 0


def test_cable_steady_state_solution():
    x = sp.symbols("x", real=True)
    lam, v0 = sp.symbols("lambda v_0", positive=True)
    v = v0 * sp.exp(-x / lam)
    assert sp.simplify(lam**2 * v.diff(x, 2) - v) == 0
    assert v.subs(x, 0) == v0
    assert sp.limit(v, x, sp.oo) == 0


def test_length_constant_example():
    lam = math.sqrt(2e-4 * 2e4 / (2 * 100))
    assert abs(lam - math.sqrt(0.02)) < 1e-12
    assert round(lam * 10, 1) == 1.4  # mm
    lam4 = math.sqrt(4 * 2e-4 * 2e4 / (2 * 100))
    assert abs(lam4 / lam - 2) < 1e-12


# ---- 第 2 章の監査（2026-12-08）で追加した検算 ----

def test_cable_equation_from_ohm_and_conservation():
    """オームの法則と区間の電荷保存から出発し、Δx → 0 の極限でケーブル方程式になる（具体的な試験関数で確かめる）。"""
    x, t, h = sp.symbols("x t h", real=True)
    a, Ri, Rm, Cm, A, B, k, w = sp.symbols("a R_i R_m C_m A B k w", positive=True)
    EL = sp.symbols("E_L", real=True)
    lam2, tau = a * Rm / (2 * Ri), Rm * Cm
    for V in (EL + A * sp.exp(k * x - w * t), EL + B * x**3 * t + A * sp.sin(k * x) * sp.exp(-w * t)):
        Ia = lambda xx: -(sp.pi * a**2 / Ri) * sp.diff(V, x).subs(x, xx)  # +x 向きが正
        lhs = sp.limit((Ia(x) - Ia(x + h)) / h, h, 0)  # 入る電流 − 出る電流（単位長さあたり）
        rhs = 2 * sp.pi * a * (Cm * sp.diff(V, t) + (V - EL) / Rm)  # 膜を通って出る電流
        v = V - EL
        cable = lam2 * sp.diff(v, x, 2) - tau * sp.diff(v, t) - v
        assert sp.simplify((lhs - rhs) * Rm / (2 * sp.pi * a) - cable) == 0


def test_compartment_chain_decays_with_length_constant():
    """独立な検算：突起を短い区画（軸方向の抵抗と膜の抵抗の鎖）に分けた回路の定常解が e^{−x/λ} で減衰する。"""
    import numpy as np
    a, Rm, Ri = 2e-4, 2e4, 100.0  # cm, Ω cm², Ω cm
    lam = math.sqrt(a * Rm / (2 * Ri))
    dx = lam / 100
    n = int(12 * lam / dx)
    r_axial = Ri * dx / (math.pi * a**2)  # 区画間の抵抗 [Ω]
    r_memb = Rm / (2 * math.pi * a * dx)  # 区画の膜の抵抗 [Ω]
    G = np.zeros((n, n))
    for i in range(n):
        G[i, i] += 1 / r_memb
        if i > 0:
            G[i, i] += 1 / r_axial
            G[i, i - 1] -= 1 / r_axial
        if i < n - 1:
            G[i, i] += 1 / r_axial
            G[i, i + 1] -= 1 / r_axial
    I = np.zeros(n)
    I[0] = 1e-9  # 端に 1 nA を注入
    v = np.linalg.solve(G, I)
    for m in (1, 2, 3):
        assert abs(v[100 * m] / v[0] - math.exp(-m)) < 5e-3
    assert abs(lam * 10 - 1.414) < 1e-3  # mm


def test_euler_is_first_order():
    """講義の主張：刻み幅を 1/10 にすると誤差もおよそ 1/10（1 次の方法）。"""
    import numpy as np
    tau, EL, drive = 20.0, -65.0, 16.0
    errs = []
    for dt in (1.0, 0.1, 0.01):
        n = int(round(100 / dt))
        v, worst = EL, 0.0
        for kk in range(n):
            v = v + dt / tau * (-(v - EL) + drive)
            worst = max(worst, abs(v - (EL + drive * (1 - math.exp(-(kk + 1) * dt / tau)))))
        errs.append(worst)
    for e1, e2 in zip(errs, errs[1:]):
        assert 9 < e1 / e2 < 11


def test_time_constant_does_not_depend_on_size():
    """R_in × (細胞全体の容量) = R_m C_m：面積 A が打ち消し合う。"""
    Rm, Cm, A = sp.symbols("R_m C_m A", positive=True)
    assert sp.simplify((Rm / A) * (Cm * A) - Rm * Cm) == 0


def test_finite_difference_implementation_value():
    """講義の実装例（有限差分）で x = λ の値が e^{−1} にほぼ一致する。"""
    import numpy as np
    a, Rm, Ri = 2e-4, 2e4, 100.0
    lam = np.sqrt(a * Rm / (2 * Ri))
    L, n = 10 * lam, 500
    x = np.linspace(0, L, n + 1)
    hh = x[1] - x[0]
    A = np.zeros((n + 1, n + 1))
    b = np.zeros(n + 1)
    A[0, 0] = 1.0
    b[0] = 1.0
    A[n, n] = 1.0
    for kk in range(1, n):
        A[kk, kk - 1] = A[kk, kk + 1] = lam**2 / hh**2
        A[kk, kk] = -2 * lam**2 / hh**2 - 1
    v = np.linalg.solve(A, b)
    assert abs(np.interp(lam, x, v) - math.exp(-1)) < 1e-3
