"""神経内科学 7 章「脳腫瘍」の講義の主張の検算（数値は説明のための例）。"""
import math


# ---------------- 1 項：分類 ----------------


def test_volume_doubling_and_diameter():
    """体積は直径の 3 乗に比例するので、直径が 2 倍になるには体積の倍加 3 回。直径 1 cm → 3 cm は体積 27 倍で log₂27 = 4.75 回、
    体積倍加時間 60 日なら 285 日。"""
    assert 2 ** 3 == 8
    assert round(math.log2(27), 2) == 4.75 and round(math.log2(27) * 60) == 285


def test_cells_in_sphere():
    """1 cm³ に 10⁹ 個の細胞があるとすると、直径 3 cm の球（14.1 cm³）は 1.4×10¹⁰ 個。99.9 % を取り除いても 1.4×10⁷ 個が残る。"""
    v = math.pi / 6 * 3 ** 3
    assert round(v, 1) == 14.1
    n = 1e9 * v
    assert round(n / 1e10, 1) == 1.4 and round(n * 1e-3 / 1e7, 1) == 1.4


# ---------------- 2 項：治療 ----------------


def bed(n, d, ab):
    return n * d * (1 + d / ab)


def test_bed_eqd2():
    """線形二次モデル BED = nd(1 + d/(α/β))。60 Gy/30 回：BED₁₀ = 72、BED₃ = 100 Gy（EQD2 はどちらも 60 Gy）。40 Gy/15 回：BED₁₀ = 50.7、BED₃ = 75.6 Gy。
    40 Gy/15 回を 2 Gy 換算（EQD2）すると、α/β = 10 で 42.2 Gy、α/β = 3 で 45.3 Gy。"""
    assert math.isclose(bed(30, 2, 10), 72) and math.isclose(bed(30, 2, 3), 100)
    assert math.isclose(bed(30, 2, 10) / 1.2, 60) and math.isclose(bed(30, 2, 3) / (1 + 2 / 3), 60)
    d = 40 / 15
    assert round(bed(15, d, 10), 1) == 50.7 and round(bed(15, d, 3), 1) == 75.6
    assert round(bed(15, d, 10) / (1 + 2 / 10), 1) == 42.2
    assert round(bed(15, d, 3) / (1 + 2 / 3), 1) == 45.3
