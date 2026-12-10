"""神経解剖・生理 2 章「膜興奮と活動電位の生理」の講義の主張の検算。"""
import math

import sympy as sp

RTF = 8.314462618 * 310.15 / 96485.33212   # 37 ℃


def _nernst(o, i, z=1):
    return RTF / z * math.log(o / i) * 1e3


def _ghk(pna, pk=1.0, pcl=0.45):
    return RTF * math.log((pk * 5 + pna * 145 + pcl * 10) / (pk * 140 + pna * 12 + pcl * 110)) * 1e3


# ---------------- 1 項：静止膜電位とイオンチャネル ----------------


def test_nernst_potentials():
    """濃度（mM、外/内）K⁺ 5/140、Na⁺ 145/12、Cl⁻ 110/10、37 ℃ で、平衡電位は E_K = −89.1、E_Na = +66.6、E_Cl = −64.1 mV。"""
    assert (round(_nernst(5, 140), 1), round(_nernst(145, 12), 1), round(_nernst(110, 10, -1), 1)) == (-89.1, 66.6, -64.1)


def test_ghk_resting_potential():
    """GHK の式で透過性の比 p_K : p_Na : p_Cl = 1 : 0.05 : 0.45 なら静止膜電位 −64.9 mV。p_Na を 0.01・0.1 にすると −76.2・−55.4 mV。"""
    assert [round(_ghk(p), 1) for p in (0.01, 0.05, 0.1)] == [-76.2, -64.9, -55.4]


def test_single_channel_current():
    """単一チャネルのコンダクタンス 20 pS、駆動力 100 mV で 2 pA。1 nA の電流には同時に 500 個が開く必要がある。"""
    assert math.isclose(20e-12 * 0.1, 2e-12) and round(1e-9 / (20e-12 * 0.1)) == 500


# ---------------- 2 項：活動電位の伝導 ----------------


def _lambda(d_cm, Rm=2e4, Ri=100.0):
    return math.sqrt(Rm * d_cm / (4 * Ri))


def test_length_constant():
    """長さ定数 λ = √(R_m d/(4R_i))（R_m = 20 kΩ·cm²、R_i = 100 Ω·cm）。直径 1 µm で 707 µm、10 µm で 2236 µm。直径 4 倍で 2 倍（記号計算で √d に比例）。"""
    assert (round(_lambda(1e-4) * 1e4), round(_lambda(1e-3) * 1e4)) == (707, 2236)
    d, Rm, Ri = sp.symbols('d R_m R_i', positive=True)
    lam = sp.sqrt(Rm * d / (4 * Ri))
    assert sp.simplify(lam.subs(d, 4 * d) / lam) == 2


def test_unmyelinated_vs_myelinated_speed():
    """無髄の伝導速度が √d に比例し 1 µm で 1 m/s とすると、60 m/s には直径 3600 µm（3.6 mm）が要る。
    有髄で 1 µm あたり 6 m/s とすれば、10 µm で 60 m/s。"""
    assert (60 / 1) ** 2 == 3600 and 6 * 10 == 60


# ---------------- 3 項：髄鞘と跳躍伝導 ----------------


def test_myelin_length_constant_and_attenuation():
    """直径 10 µm の軸索で、髄鞘が膜抵抗を 50 倍にすると λ は √50 倍の 15.8 mm。絞輪の間隔 1 mm での受動的な減衰（直流）は e^{−1/15.8} = 0.94。"""
    lam = _lambda(1e-3, Rm=2e4 * 50)
    assert round(lam * 10, 1) == 15.8 and round(math.exp(-0.1 / lam), 2) == 0.94


def test_saltatory_speed():
    """絞輪の間隔 1 mm、1 つの絞輪あたりの遅れ 20 µs なら、伝導速度は 50 m/s。"""
    assert round(1e-3 / 20e-6) == 50
