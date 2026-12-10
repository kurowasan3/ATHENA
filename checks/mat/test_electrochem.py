"""材料 1 章「電気化学の基礎」の講義の主張の検算。"""
import math

import sympy as sp

F, R, T = 96485.33212, 8.314462618, 310.15   # 37 ℃
KB, E0, NA = 1.380649e-23, 1.602176634e-19, 6.02214076e23
EPS0 = 8.854e-12


# ---------------- 1 項：電極反応 ----------------


def test_nernst_slope():
    """37 ℃ の RT/F = 26.7 mV。ネルンストの式 E = E° + (RT/nF) ln([Ox]/[Red]) で、1 電子の反応の濃度比 10 倍あたりの電位の変化は 61.5 mV。"""
    assert round(R * T / F * 1e3, 1) == 26.7 and round(math.log(10) * R * T / F * 1e3, 1) == 61.5


def test_faraday_law():
    """ファラデーの法則：電荷 Q で反応する電子の物質量は Q/F。10 nC なら 1.04×10⁻¹³ mol（6.2×10¹⁰ 個）。
    これがすべて水の還元（2H₂O + 2e⁻ → H₂ + 2OH⁻）に使われると、水素 5.2×10⁻¹⁴ mol。"""
    n = 10e-9 / F
    assert round(n * 1e13, 2) == 1.04 and round(n * NA / 1e10, 1) == 6.2
    assert round(n / 2 * 1e14, 1) == 5.2


# ---------------- 2 項：電気二重層 ----------------


def _debye(c_molar):
    n = c_molar * 1000 * NA
    return math.sqrt(78.5 * EPS0 * KB * T / (2 * n * E0 * E0))


def test_debye_length():
    """1:1 電解質のデバイ長 λ_D = √(εkT/(2nq²))（37 ℃、比誘電率 78.5）。0.15 mol/L（体液の目安）で 0.80 nm、0.001 mol/L で 9.8 nm。"""
    assert (round(_debye(0.15) * 1e9, 2), round(_debye(0.001) * 1e9, 1)) == (0.8, 9.8)


def test_stern_capacitance():
    """ヘルムホルツ層（比誘電率 6、厚さ 0.3 nm）の容量 ε/d = 17.7 µF/cm²。拡散層（ゼロ電荷電位で ε/λ_D）は 0.15 mol/L で 86.8 µF/cm²。
    直列にすると 14.7 µF/cm²（小さい方のヘルムホルツ層が支配的）。"""
    ch = 6 * EPS0 / 0.3e-9 * 100
    cd = 78.5 * EPS0 / _debye(0.15) * 100
    assert (round(ch, 1), round(cd, 1), round(1 / (1 / ch + 1 / cd), 1)) == (17.7, 86.8, 14.7)


def test_linearized_poisson_boltzmann():
    """線形化したポアソン—ボルツマン方程式 φ'' = φ/λ² の、遠くで 0 になる解は φ₀ e^{−x/λ}（記号計算）。"""
    x, lam, p0 = sp.symbols('x lambda phi0', positive=True)
    phi = p0 * sp.exp(-x / lam)
    assert sp.simplify(sp.diff(phi, x, 2) - phi / lam**2) == 0


# ---------------- 3 項：ファラデー過程と非ファラデー過程 ----------------


def _bv(eta, a=0.5):
    f = F / (R * T)
    return math.exp(a * f * eta) - math.exp(-(1 - a) * f * eta)


def test_butler_volmer_values():
    """バトラー—ボルマーの式 i/i₀ = e^{αfη} − e^{−(1−α)fη}（α = 0.5、f = F/RT、37 ℃）。η = 5・50・100・200 mV で 0.187・2.16・6.34・42.1。"""
    assert [round(_bv(e), 3) for e in (0.005, 0.05, 0.1, 0.2)] == [0.187, 2.156, 6.339, 42.141]


def test_charge_transfer_resistance():
    """η が小さいとき i ≈ i₀ fη（記号計算で 1 次の係数が f）。電荷移動抵抗 R_ct = RT/(F i₀)。i₀ = 1 µA なら 26.7 kΩ。"""
    eta, f, a = sp.symbols('eta f alpha', positive=True)
    i = sp.exp(a * f * eta) - sp.exp(-(1 - a) * f * eta)
    assert sp.simplify(sp.diff(i, eta).subs(eta, 0) - f) == 0
    assert round(R * T / (F * 1e-6) / 1e3, 1) == 26.7


def test_tafel_slope():
    """η が大きいとき i ≈ i₀ e^{αfη}。電流が 10 倍になる電位の増分（ターフェル勾配）は ln10/(αf) = 123 mV（α = 0.5、37 ℃）。"""
    assert round(math.log(10) / (0.5 * F / (R * T)) * 1e3) == 123
