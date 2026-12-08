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


# ---- 第 1 章の L1 監査（2026-12-08）で追加した検算 ----

def test_nernst_is_linear_in_log_concentration():
    """「V は ln[K]_out の一次関数（傾き RT/F）」：比例ではない。"""
    z, Fs, Rs, T, c_in, c_out = sp.symbols("z F R T c_in c_out", positive=True)
    E = Rs * T / (z * Fs) * sp.log(c_out / c_in)
    y = sp.symbols("y", real=True)  # y = ln c_out
    E_y = E.subs(c_out, sp.exp(y))
    assert sp.simplify(sp.diff(E_y, y) - Rs * T / (z * Fs)) == 0
    assert sp.simplify(sp.diff(E_y, y, 2)) == 0
    assert sp.simplify(E_y.subs(y, 0)) != 0  # 切片が 0 でない（比例ではない）


def test_np_with_constant_field_gives_linear_ode():
    """ネルンスト・プランク式に定電場 φ = V(1 − x/L) を入れると dc/dx − (u/L)c = −J/D になる。"""
    x = sp.symbols("x", real=True)
    L, D, Rs, T, Fs = sp.symbols("L D R T F", positive=True)
    z, V, J = sp.symbols("z V J", real=True)
    c = sp.Function("c")(x)
    phi = V * (1 - x / L)
    np_eq = sp.Eq(J, -D * (sp.diff(c, x) + z * Fs / (Rs * T) * c * sp.diff(phi, x)))
    u = z * Fs * V / (Rs * T)
    lhs = sp.solve(np_eq, sp.diff(c, x))[0] - u / L * c  # dc/dx − (u/L) c
    assert sp.simplify(lhs - (-J / D)) == 0


def test_ghk_current_numeric_for_negative_u():
    """GHK 電流式は u < 0（過分極・陰イオン）でも、境界条件つきの数値解と一致する。"""
    for u in (-3.0, -0.5, 0.7, 2.5):
        c_in, c_out, D, L = 2.0, 0.5, 1.0, 1.0  # beta = 1
        J = 1.0 * u * (c_in - c_out * math.exp(-u)) / (1 - math.exp(-u))  # P = Dβ/L = 1
        # dc/dx = (u/L) c − J/D を c(0) = c_in から積分し、c(L) = c_out になることを確かめる
        from scipy.integrate import solve_ivp
        sol = solve_ivp(lambda x, c: [u / L * c[0] - J / D], [0, L], [c_in], rtol=1e-11, atol=1e-12)
        assert abs(sol.y[0, -1] - c_out) < 1e-8


def test_ghk_current_limit_at_zero_voltage():
    """V = 0 では 0/0 だが、極限は I = zFP(c_in − c_out)。"""
    u, P, z, Fs, c_in, c_out = sp.symbols("u P z F c_in c_out", positive=True)
    I = z * Fs * P * u * (c_in - c_out * sp.exp(-u)) / (1 - sp.exp(-u))
    assert sp.simplify(sp.limit(I, u, 0) - z * Fs * P * (c_in - c_out)) == 0


def test_ghk_current_zero_at_nernst_and_rectifies():
    """V = E で I = 0。濃度が非対称なら、±V で電流の大きさが違う（整流）。"""
    def I(u, ci=400.0, co=20.0):
        return u * (ci - co * math.exp(-u)) / (1 - math.exp(-u))
    u_E = math.log(20 / 400)
    assert abs(I(u_E)) < 1e-9
    assert abs(I(2.0)) > 2 * abs(I(-2.0))  # 内側に多い K⁺ は外向きに流れやすい
    # 対称な濃度なら整流しない（I は u の奇関数）
    assert abs(I(2.0, 100, 100) + I(-2.0, 100, 100)) < 1e-9


def test_ghk_chloride_rewrite():
    """Cl⁻ の電流の分子・分母に −e^{−v} をかけた形は、元の形と等しい。"""
    v, P, Fs, ci, co = sp.symbols("v P F c_i c_o", positive=True)
    a = Fs * P * v * (ci - co * sp.exp(v)) / (1 - sp.exp(v))
    b = Fs * P * v * (co - ci * sp.exp(-v)) / (1 - sp.exp(-v))
    assert sp.simplify(a - b) == 0
    # 元の GHK 電流式に z = −1、u = −v を入れると a になる
    z, u = -1, -v
    I = z * Fs * P * u * (ci - co * sp.exp(-u)) / (1 - sp.exp(-u))
    assert sp.simplify(I - a) == 0


def test_ghk_voltage_symbolic():
    """3 種類の電流の和 = 0 を e^{−v} について解くと GHK 電位式になる（記号計算）。"""
    w = sp.symbols("w", positive=True)  # w = e^{-v}
    PK, PNa, PCl, Ki, Ko, Nai, Nao, Cli, Clo = sp.symbols("P_K P_Na P_Cl K_i K_o Na_i Na_o Cl_i Cl_o", positive=True)
    total = PK * (Ki - Ko * w) + PNa * (Nai - Nao * w) + PCl * (Clo - Cli * w)
    w_sol = sp.solve(total, w)[0]
    v = -sp.log(w_sol)
    expected = sp.log((PK * Ko + PNa * Nao + PCl * Cli) / (PK * Ki + PNa * Nai + PCl * Clo))
    assert sp.simplify(sp.expand_log(v - expected, force=True)) == 0


def test_equivalent_circuit_relaxes_with_time_constant():
    """c_m dV/dt = −Σ g_i (V − E_i) の解は、時定数 c_m/Σg_i で V_∞ に近づく。"""
    t = sp.symbols("t", positive=True)
    cm, g1, g2, g3 = sp.symbols("c_m g1 g2 g3", positive=True)
    E1, E2, E3, V0 = sp.symbols("E1 E2 E3 V0", real=True)
    V = sp.Function("V")
    G = g1 + g2 + g3
    rhs = -(g1 * (V(t) - E1) + g2 * (V(t) - E2) + g3 * (V(t) - E3))
    sol = sp.dsolve(sp.Eq(cm * V(t).diff(t), rhs), V(t), ics={V(0): V0}).rhs
    vinf = (g1 * E1 + g2 * E2 + g3 * E3) / G
    expected = vinf + (V0 - vinf) * sp.exp(-t * G / cm)
    assert sp.simplify(sol - expected) == 0


def test_lecture_numbers_misc():
    # 1 μF/cm² = 0.01 F/m²
    assert abs(1e-6 / 1e-4 - 0.01) < 1e-15
    # 講義 3 の実装例の出力（約 −77.9 mV）
    assert abs((1 * -89 + 0.05 * 61 + 0.3 * -64) / 1.35 - (-77.9)) < 0.05
    # 6.3 °C では同じ濃度比でも |E| が小さい
    assert abs(rt_f_mv(6.3) * math.log(5 / 140)) < abs(rt_f_mv(37) * math.log(5 / 140))
    # 1 章の例示濃度で透過係数をすべて等しくしても膜電位は 0 にならない（講義から外した記述の反例）
    num, den = 5 + 145 + 10, 140 + 15 + 110
    assert abs(rt_f_mv(37) * math.log(num / den)) > 10


def test_steady_state_problem_numbers():
    """問題 p.mn.membrane.0020 の解答の数値：−59 mV で K⁺ は外向き（+13 mV）、Na⁺ は内向き（−111 mV）。"""
    rt = rt_f_mv(6.3)
    e_k, e_na = rt * math.log(20 / 400), rt * math.log(440 / 50)
    assert round(e_k) == -72 and round(e_na) == 52
    v = round(ghk_voltage(P, CI, CO, 6.3))
    assert v == -59
    assert v - round(e_k) == 13 and v - round(e_na) == -111
