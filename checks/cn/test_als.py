"""神経内科学 4 章「ALS と神経筋疾患」の講義の主張の検算（数値は説明のための例）。"""
import math

from scipy.stats import norm


# ---------------- 1 項：ALS ----------------


def test_alsfrs_progression_rate():
    """ALSFRS-R（満点 48）が発症 10 か月で 38 点なら、進行速度 ΔFS = (48 − 38)/10 = 1.0 点/月。この速さが続くと、24 点まではさらに 14 か月。"""
    rate = (48 - 38) / 10
    assert rate == 1.0 and (38 - 24) / rate == 14


def itr_bits(n, p):
    return math.log2(n) + p * math.log2(p) + (1 - p) * math.log2((1 - p) / (n - 1))


def test_speller_effective_rate():
    """36 択のスペラーで 1 分に 4 回選ぶ。正答率 0.9 で ITR 4.19 bit/回 = 16.8 bit/分、0.7 で 2.75 bit/回 = 11.0 bit/分（0.66 倍）。
    誤りを 1 回の削除で直すとすると、1 回の選択で進む文字は 2P − 1：0.9 で 3.2 文字/分、0.7 で 1.6 文字/分（0.5 倍）。"""
    assert round(itr_bits(36, 0.9), 2) == 4.19 and round(itr_bits(36, 0.9) * 4, 1) == 16.8
    assert round(itr_bits(36, 0.7), 2) == 2.75 and round(itr_bits(36, 0.7) * 4, 1) == 11.0
    assert round(itr_bits(36, 0.7) / itr_bits(36, 0.9), 2) == 0.66
    assert math.isclose((2 * 0.9 - 1) * 4, 3.2) and math.isclose((2 * 0.7 - 1) * 4, 1.6)


# ---------------- 2 項：神経筋疾患 ----------------


def responding_fraction(n, mean_sf, sd=0.3, p=0.05):
    """n 発目の刺激で、終板電位が閾値を越える筋線維の割合。安全係数（1 発目の終板電位/閾値）が N(mean_sf, sd)、
    放出できる量が毎回 (1 − p) 倍に減る（補充なし）とする。"""
    thr = 1 / (1 - p) ** (n - 1)
    return norm.sf((thr - mean_sf) / sd)


def test_repetitive_stimulation_decrement():
    """安全係数の平均 1.3（重症筋無力症のモデル）：反応する線維の割合は 1〜5 発目で 0.841、0.795、0.739、0.672、0.595。
    4 発目の 1 発目に対する減衰は 20.1 %。安全係数の平均 3（正常のモデル）ではほぼすべての線維が反応し続ける（5 発目でも 0.999999 超）。"""
    f = [round(responding_fraction(n, 1.3), 3) for n in range(1, 6)]
    assert f == [0.841, 0.795, 0.739, 0.672, 0.595]
    dec = 1 - responding_fraction(4, 1.3) / responding_fraction(1, 1.3)
    assert round(dec * 100, 1) == 20.1
    assert responding_fraction(5, 3.0) > 0.999999
