"""1 章「神経細胞と膜電位」の検算。"""

import math

import sympy as sp

R, F = 8.314462618, 96485.33212


def rt_f_mv(temp_c):
    return 1000 * R * (temp_c + 273.15) / F


# ---- mn.membrane.01 ネルンスト電位 ----

def test_nernst_from_boltzmann():
    z, Fs, Rs, T, c_in, c_out, V = sp.symbols("z F R T c_in c_out V", positive=True)
    # c_in / c_out = exp(-z F V / (R T)) を V について解く
    sol = sp.solve(sp.Eq(c_in / c_out, sp.exp(-z * Fs * V / (Rs * T))), V)
    assert len(sol) == 1
    assert sp.simplify(sol[0] - Rs * T / (z * Fs) * sp.log(c_out / c_in)) == 0


def test_nernst_from_zero_flux():
    x, k = sp.symbols("x k", real=True)  # k = zF/RT
    phi = sp.Function("phi")
    # J = 0 のとき c = A exp(-k phi(x)) がネルンスト・プランク式を満たす
    A = sp.symbols("A", positive=True)
    c = A * sp.exp(-k * phi(x))
    flux = sp.diff(c, x) + k * c * sp.diff(phi(x), x)
    assert sp.simplify(flux) == 0


def test_nernst_example_values():
    e = lambda z, o, i: rt_f_mv(37) / z * math.log(o / i)
    assert abs(rt_f_mv(37) - 26.7) < 0.05
    assert round(e(1, 5, 140)) == -89
    assert round(e(1, 145, 15)) == 61
    assert round(e(-1, 110, 10)) == -64
    assert round(e(2, 2, 1e-4)) == 132
    assert abs(rt_f_mv(37) * math.log(10) - 61.5) < 0.05
    assert abs(rt_f_mv(6.3) - 24.1) < 0.05


# ---- mn.membrane.02 GHK 式 ----

def test_ghk_current_from_constant_field():
    x, L, u, D, beta, J = sp.symbols("x L u D beta J", positive=True)
    c_in, c_out = sp.symbols("c_in c_out", positive=True)
    c = sp.Function("c")
    # dc/dx - (u/L) c = -J/D の一般解に境界条件を課す
    sol = sp.dsolve(sp.Eq(c(x).diff(x) - u / L * c(x), -J / D), c(x)).rhs
    C1 = [s for s in sol.free_symbols if s.name == "C1"][0]
    c1 = sp.solve(sp.Eq(sol.subs(x, 0), beta * c_in), C1)[0]
    J_sol = sp.solve(sp.Eq(sol.subs(C1, c1).subs(x, L), beta * c_out), J)[0]
    P = D * beta / L
    expected = P * u * (c_in - c_out * sp.exp(-u)) / (1 - sp.exp(-u))
    assert sp.simplify(J_sol - expected) == 0


def ghk_current(z, P, c_in, c_out, v):
    """無次元化した GHK 電流（F を 1 とした）。v = FV/RT。"""
    u = z * v
    return z * P * u * (c_in - c_out * math.exp(-u)) / (1 - math.exp(-u))


def ghk_voltage(p, ci, co, temp_c):
    num = p["K"] * co["K"] + p["Na"] * co["Na"] + p["Cl"] * ci["Cl"]
    den = p["K"] * ci["K"] + p["Na"] * ci["Na"] + p["Cl"] * co["Cl"]
    return rt_f_mv(temp_c) * math.log(num / den)


P = {"K": 1.0, "Na": 0.04, "Cl": 0.45}
CI = {"K": 400, "Na": 50, "Cl": 40}
CO = {"K": 20, "Na": 440, "Cl": 560}


def test_ghk_voltage_is_zero_current():
    v_mv = ghk_voltage(P, CI, CO, 6.3)
    v = v_mv / rt_f_mv(6.3)
    total = (
        ghk_current(1, P["K"], CI["K"], CO["K"], v)
        + ghk_current(1, P["Na"], CI["Na"], CO["Na"], v)
        + ghk_current(-1, P["Cl"], CI["Cl"], CO["Cl"], v)
    )
    assert abs(total) < 1e-9


def test_ghk_reduces_to_nernst():
    v = ghk_voltage({"K": 1.0, "Na": 0.0, "Cl": 0.0}, CI, CO, 6.3)
    assert abs(v - rt_f_mv(6.3) * math.log(20 / 400)) < 1e-9


def test_ghk_squid_example():
    assert round(ghk_voltage(P, CI, CO, 6.3)) == -59
    assert round(rt_f_mv(6.3) * math.log(20 / 400)) == -72


# ---- mn.membrane.03 等価回路 ----

def test_bilayer_capacitance_estimate():
    eps0 = 8.8541878128e-12
    c = 2 * eps0 / 2e-9  # F/m^2
    assert abs(c - 8.9e-3) < 0.05e-3
    assert abs(c * 100 - 0.89) < 0.01  # μF/cm^2


def test_charge_fraction_is_small():
    e, NA = 1.602176634e-19, 6.02214076e23
    q = 1e-6 * 0.1
    ions_per_cm2 = q / e
    assert abs(ions_per_cm2 - 6.2e11) < 0.05e11
    r = 1e-3  # cm
    area = 4 * math.pi * r**2
    assert abs(area - 1.26e-5) < 0.01e-5
    needed = ions_per_cm2 * area
    assert abs(needed - 7.8e6) < 0.1e6
    volume_l = 4 / 3 * math.pi * r**3 * 1e-3
    assert abs(volume_l - 4.19e-12) < 0.01e-12
    k_ions = 0.140 * volume_l * NA
    assert abs(k_ions - 3.5e11) < 0.1e11
    assert 1.5e-5 < needed / k_ions < 2.5e-5


def test_chord_conductance_steady_state():
    V = sp.symbols("V")
    g = sp.symbols("g1:4", positive=True)
    E = sp.symbols("E1:4", real=True)
    sol = sp.solve(sp.Eq(sum(gi * (V - Ei) for gi, Ei in zip(g, E)), 0), V)[0]
    assert sp.simplify(sol - sum(gi * Ei for gi, Ei in zip(g, E)) / sum(g)) == 0
