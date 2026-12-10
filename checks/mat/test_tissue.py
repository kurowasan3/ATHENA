"""材料 5 章「組織反応と炎症」の講義の主張の検算。"""
import math

import sympy as sp

RHO = 5e4    # 皮質の神経細胞の密度（1 mm³ あたり、説明のための目安）
SIG = 0.3


def _vol(r_um):
    return 4 / 3 * math.pi * (r_um * 1e-3) ** 3


# ---------------- 1 項：異物反応 ----------------


def test_neurons_in_recording_volume():
    """10 nA の細胞の信号が 50 µV を超えるのは距離 53 µm 以内（ne 1 章）。密度 5×10⁴ 個/mm³ でその球の中の細胞は 31.2 個。
    記録点のまわり半径 10・30・50 µm の細胞がいなくなると、31.0・25.5・5.0 個に減る。"""
    assert round(10e-9 / (4 * math.pi * SIG * 53e-6) * 1e6) == 50
    got = [round(RHO * (_vol(53) - _vol(rk)), 1) for rk in (0, 10, 30, 50)]
    assert got == [31.2, 31.0, 25.5, 5.0]


# ---------------- 2 項：グリア瘢痕 ----------------


def _r_shell(a, t, ss):
    return 1 / (4 * math.pi) * ((1 / ss) * (1 / a - 1 / (a + t)) + 1 / (SIG * (a + t)))


def test_scar_shell_resistance():
    """半径 10 µm の球形の電極の広がり抵抗 1/(4πσa) = 26.5 kΩ。まわりを導電率 σ_s の層（厚さ t）が覆うと
    (1/4π)[(1/σ_s)(1/a − 1/(a+t)) + 1/(σ(a+t))]。σ_s = 0.06 S/m で t = 50・100 µm なら 4.33・4.64 倍、σ_s = 0.03・t = 50 µm なら 8.5 倍。"""
    a = 10e-6
    r0 = 1 / (4 * math.pi * SIG * a)
    assert round(r0 / 1e3, 1) == 26.5 and math.isclose(_r_shell(a, 0, SIG), r0)
    got = [round(_r_shell(a, t, ss) / r0, 2) for t, ss in ((50e-6, 0.06), (100e-6, 0.06), (50e-6, 0.03))]
    assert got == [4.33, 4.64, 8.5]


def test_shell_formula():
    """同心球の層の抵抗は ∫ dr/(4πσr²) を層ごとに足したもの（記号計算）。"""
    r, a, b, s = sp.symbols('r a b sigma', positive=True)
    assert sp.simplify(sp.integrate(1 / (4 * sp.pi * s * r**2), (r, a, b)) - (1 / a - 1 / b) / (4 * sp.pi * s)) == 0


def test_distance_attenuation():
    """瘢痕で細胞が 20 µm から 70 µm に遠ざけられると、1/r で振幅は 0.29 倍（1/3.5）。"""
    assert round(20 / 70, 2) == 0.29 and 70 / 20 == 3.5


# ---------------- 3 項：炎症 ----------------


def test_acute_plus_chronic_model():
    """炎症の強さ I の簡単なモデル dI/dt = −I/τ + c（埋植時に I = 1）。解は I = e^{−t/τ} + cτ(1 − e^{−t/τ})（記号計算）。
    τ = 3 日、cτ = 0.2 で、1・3・7・14・28 日に 0.773・0.494・0.278・0.208・0.200（持続的な刺激がなければ 0.717・0.368・0.097・0.009・0.000）。"""
    t, tau, c = sp.symbols('t tau c', positive=True)
    I = sp.Function('I')
    sol = sp.dsolve(sp.Eq(I(t).diff(t), -I(t) / tau + c), I(t), ics={I(0): 1}).rhs
    assert sp.simplify(sol - (sp.exp(-t / tau) + c * tau * (1 - sp.exp(-t / tau)))) == 0
    f = lambda tt, cc: math.exp(-tt / 3) + cc * 3 * (1 - math.exp(-tt / 3))
    assert [round(f(d, 0.2 / 3), 3) for d in (1, 3, 7, 14, 28)] == [0.773, 0.494, 0.278, 0.208, 0.2]
    assert [round(f(d, 0), 3) for d in (1, 3, 7, 14, 28)] == [0.717, 0.368, 0.097, 0.009, 0.0]
