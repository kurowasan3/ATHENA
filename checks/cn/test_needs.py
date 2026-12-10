"""10 章「神経機能の回復・補助と臨床ニーズ」の講義の主張の検算（数値は説明のための例）。"""
import math

# ---------------- 1 項：神経補綴 ----------------


def test_retinal_prosthesis_acuity():
    """電極の間隔 200 µm は、網膜上 1° = 0.297 mm として視角 0.674°。標本化の限界は 1/(2 × 0.674) = 0.742 サイクル/度で、
    視力 1.0（30 サイクル/度）の 0.0247 倍、20/809 に相当。20° × 20° の視野を覆うには 1 辺 5.93 mm、電極 881 個。"""
    mm_per_deg = 17 * math.tan(math.radians(1))
    d = 0.2 / mm_per_deg
    f = 1 / (2 * d)
    assert round(d, 3) == 0.674 and round(f, 3) == 0.742
    assert round(f / 30, 4) == 0.0247 and round(20 / (f / 30)) == 809
    side = 20 * mm_per_deg
    assert round(side, 2) == 5.93 and round((side / 0.2) ** 2) == 881


# ---------------- 2 項：未充足の臨床ニーズ ----------------


def test_eligibility_funnel():
    """人口 1 億人、有病率 0.1 %、頸髄の損傷が 5 割、重い麻痺が 5 割、手術を望む人が 4 割なら、対象は 1 万人。"""
    assert round(1e8 * 1e-3 * 0.5 * 0.5 * 0.4) == 10000


def test_icer_discounting():
    """年 0.1 QALY の改善が 10 年続く。割引なしなら 1.0 QALY、年 3 % の割引で 0.879 QALY。
    追加の費用 600 万円なら、費用対効果（ICER）は割引なしで 600 万円/QALY、割引ありで 683 万円/QALY。"""
    q = sum(0.1 / 1.03 ** t for t in range(10))
    assert round(q, 3) == 0.879
    assert round(6e6 / 1.0) == 6_000_000 and round(6e6 / q / 1e4) == 683
