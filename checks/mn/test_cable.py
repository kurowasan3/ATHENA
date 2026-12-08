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
