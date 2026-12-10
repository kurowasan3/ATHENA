"""材料 3 章「生体適合性」の講義の主張の検算。"""
import math

from scipy import stats


def _power(n, d, alpha=0.05):
    df = 2 * n - 2
    tc = stats.t.ppf(1 - alpha / 2, df)
    nc = d * math.sqrt(n / 2)
    return 1 - stats.nct.cdf(tc, df, nc) + stats.nct.cdf(-tc, df, nc)


def _n_needed(d):
    n = 2
    while _power(n, d) < 0.8:
        n += 1
    return n


# ---------------- 1 項：生体適合性の評価 ----------------


def test_sample_size_for_viability():
    """細胞の生存率の 2 群比較（t 検定、有意水準 5 %、検出力 80 %）。標準偏差 8 % で 10 % の低下を検出するには各群 12 試料（検出力 0.83）、
    5 % の低下なら 42 試料。"""
    assert _n_needed(10 / 8) == 12 and round(_power(12, 10 / 8), 2) == 0.83
    assert _n_needed(5 / 8) == 42


def test_leachable_concentration():
    """半径 2 mm の埋植物から、ある物質が 1 日 1 ng ずつ溶け出す。組織の中の拡散係数 10⁻¹⁰ m²/s、除去の速さ 10⁻⁴ s⁻¹（特性長 1 mm）として、
    表面の定常の濃度は R/(4πDa(1 + a/L)) = 1.54 ng/mL（ne 6 章 3 項の発熱と同じ式）。除去がなければ 4.61 ng/mL。"""
    R = 1e-12 / 86400        # kg/s
    D, k, a = 1e-10, 1e-4, 2e-3
    L = math.sqrt(D / k)
    c = R / (4 * math.pi * D * a * (1 + a / L))     # kg/m³ = mg/mL
    c0 = R / (4 * math.pi * D * a)
    assert round(L * 1e3, 1) == 1.0
    assert (round(c * 1e6, 2), round(c0 * 1e6, 2)) == (1.54, 4.61)


# ---------------- 2 項：機械的不整合 ----------------


def test_force_to_bend_with_tissue():
    """長さ 2 mm、幅 100 µm の針の先を 10 µm 横に動かすのに要る力 3EIδ/L³：シリコン 15 µm で 17.9 µN、ポリイミド 5 µm で 0.0098 µN。
    組織（応力 100 Pa）が針の側面 100 µm × 2 mm に及ぼす力は 20 µN。"""
    EI = lambda E, t: E * 100e-6 * t**3 / 12
    F = lambda E, t: 3 * EI(E, t) * 10e-6 / (2e-3) ** 3 * 1e6
    assert (round(F(170e9, 15e-6), 1), round(F(2.5e9, 5e-6), 4)) == (17.9, 0.0098)
    assert round(100 * 100e-6 * 2e-3 * 1e6) == 20


def test_modulus_mismatch_orders():
    """ヤング率：シリコン 170 GPa、ポリイミド 2.5 GPa、シリコーン 1 MPa、脳 1 kPa（目安）。シリコンと脳の比は 1.7×10⁸（8 桁）、ポリイミドと脳は 2.5×10⁶。"""
    assert round(math.log10(170e9 / 1e3), 1) == 8.2 and 2.5e9 / 1e3 == 2.5e6
