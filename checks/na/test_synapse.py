"""神経解剖・生理 3 章「シナプス伝達と神経伝達物質」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp


# ---------------- 1 項：化学シナプス ----------------


def test_quantal_binomial():
    """放出部位 n = 10、放出確率 p = 0.3、量子の大きさ q = 0.5 mV の二項モデルで、平均 1.5 mV、標準偏差 0.72 mV、失敗（何も放出されない）の確率 0.028。
    10 万回のシミュレーションでも平均 1.50・標準偏差 0.73・失敗 0.028。"""
    n, p, q = 10, 0.3, 0.5
    assert (round(n * p * q, 2), round(q * math.sqrt(n * p * (1 - p)), 2), round((1 - p) ** n, 3)) == (1.5, 0.72, 0.028)
    k = np.random.default_rng(0).binomial(n, p, 100000) * q
    assert (round(float(k.mean()), 2), round(float(k.std()), 2), round(float(np.mean(k == 0)), 3)) == (1.5, 0.73, 0.028)


def test_quantal_parameters_from_moments():
    """平均 m = npq と分散 v = nq²p(1 − p) から、q と n が既知なら p = 1 − v/(mq)（記号計算）。"""
    n, p, q = sp.symbols('n p q', positive=True)
    m = n * p * q
    v = n * q**2 * p * (1 - p)
    assert sp.simplify(1 - v / (m * q) - p) == 0


def test_calcium_cooperativity():
    """放出が Ca²⁺ 濃度の 4 乗に比例するなら、Ca²⁺ が半分で放出は 1/16、2 倍で 16 倍。"""
    assert 0.5**4 == 1 / 16 and 2**4 == 16


# ---------------- 2 項：電気シナプスと受容体 ----------------


def test_electrical_coupling():
    """同じ 2 つの細胞（入力抵抗 100 MΩ）をギャップ結合（500 MΩ）でつなぐと、直流の結合係数は 100/(100 + 500) = 0.167（隣の細胞の負荷を簡単化した見積もり）。"""
    assert round(100 / (100 + 500), 3) == 0.167


def test_shunting_inhibition():
    """静止のコンダクタンス g_L = 10 nS（E_L = −65 mV）、興奮性 g_e = 1 nS（E_e = 0 mV）で EPSP は 5.91 mV。
    逆転電位 −64 mV の抑制性 g_i = 10 nS を同時に開くと、膜電位はほとんど変わらない（−64.5 mV）が、EPSP は 3.07 mV に半減する（シャント抑制）。"""
    V = lambda gs: sum(g * E for g, E in gs) / sum(g for g, _ in gs)
    rest = V([(10, -65)])
    e = V([(10, -65), (1, 0)]) - rest
    ri = V([(10, -65), (10, -64)])
    ei = V([(10, -65), (1, 0), (10, -64)]) - ri
    assert (round(e, 2), round(ri, 1), round(ei, 2)) == (5.91, -64.5, 3.07)


# ---------------- 3 項：神経伝達物質 ----------------


def test_cleft_diffusion_and_concentration():
    """シナプス間隙 20 nm を、拡散係数 0.3×10⁻⁹ m²/s で横切る時間 L²/(2D) は 0.67 µs。
    小胞 1 個の 4000 分子が、半径 100 nm・高さ 20 nm の円柱に広がると 10.6 mM。"""
    assert round((20e-9) ** 2 / (2 * 0.3e-9) * 1e6, 2) == 0.67
    vol_L = math.pi * (100e-9) ** 2 * 20e-9 * 1e3
    assert round(4000 / 6.02214076e23 / vol_L * 1e3, 1) == 10.6
