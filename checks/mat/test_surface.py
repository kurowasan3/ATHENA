"""材料 6 章「表面処理・コーティング」の講義の主張の検算。"""
import math

import sympy as sp


def _pore_depth(f, rp=50e-9, sigma=1.5, cdl=0.2):
    """細孔（半径 r_p、電解液の導電率 σ、壁の二重層容量 C_dl（F/m²））に交流が入り込む深さ √(r_pσ/(2ωC_dl))（デ・レヴィの伝送線モデル）。"""
    return math.sqrt(rp * sigma / (2 * 2 * math.pi * f * cdl))


def _release(t, D=1e-16, L=10e-6):
    return 1 - sum(8 / ((2 * n + 1) ** 2 * math.pi**2) * math.exp(-(2 * n + 1) ** 2 * math.pi**2 * D * t / (4 * L * L)) for n in range(200))


# ---------------- 1 項：表面改質 ----------------


def test_roughness_factor():
    """実効面積が見かけの面積の r 倍なら、低い周波数の二重層容量も r 倍、容量のインピーダンスは 1/r。r = 50 なら 20 µF/cm² が 1 mF/cm²。"""
    assert 20e-6 * 50 == 1e-3


def test_pore_penetration_depth():
    """半径 50 nm の細孔（電解液 1.5 S/m、壁の二重層 20 µF/cm²）に交流が入り込む深さは、100 Hz・1 kHz・10 kHz で 17.3・5.46・1.73 µm。周波数に対して 1/√f。"""
    assert [round(_pore_depth(f) * 1e6, 2) for f in (100, 1e3, 1e4)] == [17.27, 5.46, 1.73]
    assert math.isclose(_pore_depth(100) / _pore_depth(1e4), 10)


def test_transmission_line_depth_formula():
    """伝送線の単位長さの抵抗 1/(σπr_p²) とアドミタンス jωC_dl·2πr_p から、減衰の長さ 1/√(RY) の大きさは √(r_pσ/(2ωC_dl))（記号計算）。"""
    r, s, w, c = sp.symbols('r_p sigma omega C', positive=True)
    R = 1 / (s * sp.pi * r**2)
    Y = w * c * 2 * sp.pi * r
    assert sp.simplify(1 / sp.sqrt(R * Y) - sp.sqrt(r * s / (2 * w * c))) == 0


# ---------------- 2 項：生体活性コーティング ----------------


def test_drug_release_slab():
    """片面を封じた厚さ 10 µm の膜から、拡散係数 10⁻¹⁶ m²/s の薬が放出される割合（クランクの級数解）。1・7・30・90 日で 0.332・0.818・0.9986・1.000。
    初期の近似 2√(Dt/(πL²)) は 1 日で 0.332（一致）、7 日で 0.878（ずれ始める）。"""
    got = [round(_release(d * 86400), 4) for d in (1, 7, 30, 90)]
    assert got == [0.3317, 0.8177, 0.9986, 1.0]
    approx = lambda d: 2 * math.sqrt(1e-16 * d * 86400 / (math.pi * (10e-6) ** 2))
    assert (round(approx(1), 3), round(approx(7), 3)) == (0.332, 0.878)


def test_release_time_scale():
    """拡散の時間の目安 L²/D は 10 µm・10⁻¹⁶ m²/s で 10⁶ s（11.6 日）。厚さ 2 倍で 4 倍。"""
    assert round((10e-6) ** 2 / 1e-16) == 1_000_000 and round(1e6 / 86400, 1) == 11.6
