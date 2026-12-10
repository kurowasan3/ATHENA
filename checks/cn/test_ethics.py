"""9 章「医療倫理・医療機器規制・臨床研究」の講義の主張の検算（数値は説明のための例）。"""
import math
from collections import Counter

from scipy.stats import norm

# ---------------- 1 項：研究倫理 ----------------

RECORDS = [
    ("20代", "女", "関東"), ("20代", "女", "関東"), ("20代", "男", "関東"),
    ("30代", "男", "関西"), ("30代", "男", "関西"), ("30代", "男", "関西"),
    ("40代", "女", "九州"), ("40代", "女", "関東"), ("40代", "男", "関東"),
    ("50代", "男", "関西"), ("50代", "男", "関西"), ("60代", "女", "北海道"),
]


def test_k_anonymity():
    """年代・性別・地域の 3 つで 12 人を分けると、組み合わせ 8 通りのうち 5 通りが 1 人だけ（k = 1）。
    地域を除くと 7 通りで最小は 1 人（60 代女性）、さらに年代を 20〜30 代・40〜60 代にまとめると 4 通り・最小 2 人（k = 2）。"""
    c = Counter(RECORDS)
    assert len(c) == 8 and sum(1 for v in c.values() if v == 1) == 5 and min(c.values()) == 1
    c2 = Counter((a, s) for a, s, _ in RECORDS)
    assert len(c2) == 7 and min(c2.values()) == 1
    band = lambda a: "20〜30代" if a in ("20代", "30代") else "40〜60代"
    c3 = Counter((band(a), s) for a, s, _ in RECORDS)
    assert len(c3) == 4 and min(c3.values()) == 2


# ---------------- 2 項：医療機器規制 ----------------


def test_fleet_failure_and_series_reliability():
    """年間故障率 0.1 % の機器が 1 万台使われていれば、1 年に平均 10 台が故障し、1 台以上故障する確率は 0.99995。
    信頼度 0.999 の部品 3 つが直列なら全体は 0.997。"""
    assert math.isclose(10000 * 0.001, 10)
    assert round(1 - 0.999 ** 10000, 5) == 0.99995
    assert round(0.999 ** 3, 3) == 0.997


# ---------------- 3 項：臨床試験 ----------------


def test_sample_size_two_proportions():
    """30 % と 40 % の差を、両側 α = 0.05・検出力 80 % で検出するには、1 群 (1.96 + 0.8416)²(0.21 + 0.24)/0.1² = 353.2 → 354 人。30 % と 35 % なら 1374 人（3.9 倍）。"""
    za, zb = norm.ppf(0.975), norm.ppf(0.8)
    assert round(za, 2) == 1.96 and round(zb, 4) == 0.8416
    n = (za + zb) ** 2 * (0.3 * 0.7 + 0.4 * 0.6) / 0.1 ** 2
    assert round(n, 1) == 353.2 and math.ceil(n) == 354
    n2 = (za + zb) ** 2 * (0.3 * 0.7 + 0.35 * 0.65) / 0.05 ** 2
    assert math.ceil(n2) == 1374 and round(n2 / n, 1) == 3.9


def test_multiple_comparisons():
    """独立な 20 の評価項目をそれぞれ α = 0.05 で検定すると、効果がなくても 1 つ以上が有意になる確率は 0.642。ボンフェローニの補正では各 0.0025。"""
    assert round(1 - 0.95 ** 20, 3) == 0.642 and math.isclose(0.05 / 20, 0.0025)
