"""神経工学 7 章「BCI システム統合」の講義の主張の検算。"""
import math

import numpy as np

DT, K = 0.02, 4.0


def _loop(d, T=200):
    """カーソルの位置 x を目標 1 に向けて、使用者が速度 v = K(1 − x_{t−d}) で操作する（20 ms ごと、d 区間の遅れ）。"""
    x = np.zeros(T + 1)
    for t in range(T):
        x[t + 1] = x[t] + K * (1 - x[max(t - d, 0)]) * DT
    return x


def _settle(x, band=0.05):
    out = np.nonzero(np.abs(x - 1) > band)[0]
    return (out[-1] + 1) * DT


# ---------------- 1 項：閉ループ BCI ----------------


def test_delay_in_loop():
    """遅れ 0・40・100・200・300 ms で、行き過ぎは 0・0・0.01・0.34・0.74、目標の ±5 % に収まるまでの時間は 0.72・0.60・0.34・1.22・4.02 s。"""
    rows = []
    for d in (0, 2, 5, 10, 15):
        x = _loop(d)
        rows.append((round(max(x.max() - 1, 0), 2), round(_settle(x), 2)))
    assert rows == [(0, 0.72), (0, 0.6), (0.01, 0.34), (0.34, 1.22), (0.74, 4.02)]


def test_delay_stability_limit():
    """特性方程式 z^{d+1} − z^d + KΔt = 0 の根の最大の絶対値は、d = 19（380 ms）で 0.9998、d = 20（400 ms）で 1.0015 となり不安定になる。
    連続時間の近似 K τ = π/2 からは τ = 393 ms。"""
    r = lambda d: max(abs(np.roots([1, -1] + [0] * (d - 1) + [K * DT])))
    assert round(r(19), 4) == 0.9998 and round(r(20), 4) == 1.0015
    assert round(math.pi / (2 * K) * 1e3) == 393


# ---------------- 2 項：システム設計 ----------------


def test_power_budget():
    """96 チャネル：増幅器 5 µW/チャネルで 0.48 mW、ADC（1 変換 10 pJ、30 kS/s）で 0.029 mW、スパイク検出 1 µW/チャネルで 0.096 mW。
    スパイク数を送る（38.4 kbit/s × 1 nJ = 0.038 mW）なら計 0.643 mW、生データを送る（46.08 Mbit/s × 100 pJ = 4.61 mW）なら計 5.12 mW。"""
    amp, adc, dsp = 96 * 5e-6, 96 * 30e3 * 10e-12, 96 * 1e-6
    a = amp + adc + dsp + 38.4e3 * 1e-9
    b = amp + adc + 46.08e6 * 100e-12
    assert (round(amp * 1e3, 3), round(adc * 1e3, 3), round(dsp * 1e3, 3)) == (0.48, 0.029, 0.096)
    assert (round(a * 1e3, 3), round(b * 1e3, 2)) == (0.643, 5.12)


def test_power_to_temperature():
    """6 章 3 項の式（半径 5 mm、血流あり）で、0.643 mW と 5.12 mW の温度上昇は 0.009 ℃ と 0.071 ℃。"""
    L = math.sqrt(0.5 / (0.0083 * 4e6))
    dT = lambda P: P / (4 * math.pi * 0.5 * 5e-3 * (1 + 5e-3 / L))
    assert (round(dT(0.6432e-3), 3), round(dT(5.1168e-3), 3)) == (0.009, 0.071)


def test_latency_chain():
    """遅れの内訳：スパイク数の集計 20 ms、デコード 1 ms、無線 5 ms、画面の更新（60 Hz）16.7 ms で計 42.7 ms。"""
    assert round(20 + 1 + 5 + 1000 / 60, 1) == 42.7


# ---------------- 3 項：評価指標 ----------------


def _itr(N, P):
    return math.log2(N) + P * math.log2(P) + (1 - P) * math.log2((1 - P) / (N - 1))


def test_itr_examples():
    """ウォルパウの情報転送率。4 択・正答率 0.9・1 回 2 s で 1.37 bit/回・41.2 bit/分、2 択・0.9・1 s で 31.9 bit/分、36 択・0.9・10 s で 25.1 bit/分。"""
    got = [round(_itr(N, P) * 60 / T, 1) for N, P, T in ((4, 0.9, 2), (2, 0.9, 1), (36, 0.9, 10))]
    assert round(_itr(4, 0.9), 2) == 1.37 and got == [41.2, 31.9, 25.1]


def test_fitts_throughput():
    """フィッツの法則の難易度 log₂(D/W + 1)。距離 8、目標の幅 1 で 3.17 bit、到達に 1.5 s なら 2.11 bit/s。"""
    idx = math.log2(8 / 1 + 1)
    assert round(idx, 2) == 3.17 and round(idx / 1.5, 2) == 2.11
