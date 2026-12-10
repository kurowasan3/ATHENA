"""材料 4 章「腐食・劣化」の講義の主張の検算。"""
import math

import sympy as sp

F = 96485.33212
KB_EV = 8.617333e-5


# ---------------- 1 項：腐食機構 ----------------


def test_mixed_potential():
    """仮の金属：酸化（溶出）の電流 10⁻⁹·10^{(E+0.3)/0.06}、還元（溶存酸素など）の電流 10⁻⁷·10^{−(E−0.2)/0.12}（A/cm²）。
    両者が等しくなる腐食電位は −0.0533 V（厳密に −0.16/3）、腐食電流は 12.9 µA/cm²（記号計算と数値）。"""
    E = sp.symbols('E')
    sol = sp.solve(sp.Eq(-9 + (E + sp.Rational(3, 10)) / sp.Rational(6, 100), -7 - (E - sp.Rational(1, 5)) / sp.Rational(12, 100)), E)
    assert sol == [sp.Rational(-4, 75)]
    ic = 1e-9 * 10 ** ((float(sol[0]) + 0.3) / 0.06)
    assert round(float(sol[0]), 4) == -0.0533 and round(ic * 1e6, 1) == 12.9


def test_corrosion_rate_from_current():
    """腐食電流密度 i から、厚さの減る速さは iM/(nFρ)。白金（M = 195.08、n = 2、ρ = 21.45 g/cm³）が 1 µA/cm² で溶け続けると 14.9 µm/年。"""
    r = 1e-6 * 195.08 / (2 * F * 21.45)
    assert round(r * 3.156e7 * 1e4, 1) == 14.9


# ---------------- 2 項：絶縁膜の劣化 ----------------


def test_water_time_lag():
    """厚さ L の膜を水が拡散で抜けて定常に達する時間の目安（時間遅れ）L²/(6D)。L = 10 µm、D = 10⁻⁹ cm²/s で 167 s。厚さ 2 倍で 4 倍。"""
    assert round((10e-4) ** 2 / (6 * 1e-9)) == 167
    L, D = sp.symbols('L D', positive=True)
    assert sp.simplify(((2 * L) ** 2 / (6 * D)) / (L**2 / (6 * D))) == 4


def test_insulation_capacitance():
    """幅 10 µm・長さ 2 mm の配線を、比誘電率 3.15・厚さ 5 µm の絶縁膜で覆うと、外の液体との間の容量は 0.11 pF。
    膜に水が入って比誘電率が上がる、膜が薄くなると、この容量と漏れが増える。"""
    assert round(8.854e-12 * 3.15 * (10e-6 * 2e-3) / 5e-6 * 1e12, 2) == 0.11


# ---------------- 3 項：加速劣化試験 ----------------


def _af(Ea, T2c, T1c=37.0):
    return math.exp(Ea / KB_EV * (1 / (273.15 + T1c) - 1 / (273.15 + T2c)))


def test_arrhenius_acceleration():
    """アレニウスの加速係数 exp((E_a/k)(1/T₁ − 1/T₂))、37 ℃ を基準に。E_a = 0.5・0.7・1.0 eV で、67 ℃ は 5.2・10.1・27.1 倍、87 ℃ は 13.4・37.9・180 倍。
    「10 ℃ で 2 倍」の規則では 67 ℃ で 8 倍、87 ℃ で 32 倍。"""
    got = [(round(_af(e, 67), 1), round(_af(e, 87), 1)) for e in (0.5, 0.7, 1.0)]
    assert got == [(5.2, 13.4), (10.1, 37.9), (27.1, 180.3)]
    assert (2 ** ((67 - 37) / 10), 2 ** ((87 - 37) / 10)) == (8.0, 32.0)


def test_weibull_b10():
    """ワイブル分布（形状 β、尺度 η）で 10 % が故障する時間 B10 = η(−ln 0.9)^{1/β}。87 ℃ で η = 100 日、β = 2 なら 32.5 日。
    E_a = 0.7 eV の加速係数 37.9 で 37 ℃ に換算すると η = 10.4 年、B10 = 3.4 年。"""
    b10 = lambda eta, beta: eta * (-math.log(0.9)) ** (1 / beta)
    assert round(b10(100, 2), 1) == 32.5
    af = _af(0.7, 87)
    assert round(100 * af / 365.25, 1) == 10.4 and round(b10(100, 2) * af / 365.25, 1) == 3.4
