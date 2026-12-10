"""神経工学 5 章「神経刺激」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp


# ---------------- 1 項：電気刺激の原理 ----------------


def test_activating_function_shape():
    """軸索から高さ h の点電流源の電位 ∝ 1/√(x² + h²) の、軸索に沿った 2 階微分は (2x² − h²)/(x² + h²)^{5/2}。
    真下（x = 0）で −1/h³、符号が変わるのは x = ±h/√2、反対符号の山は x = ±(√6/2)h で、大きさは中央の 8√10/125 = 0.202 倍。"""
    x, h = sp.symbols('x h', positive=True)
    f = sp.simplify(sp.diff(1 / sp.sqrt(x**2 + h**2), x, 2))
    assert sp.simplify(f - (2 * x**2 - h**2) / (x**2 + h**2) ** sp.Rational(5, 2)) == 0
    assert sp.simplify(f.subs(x, 0)) == -1 / h**3
    assert sp.solve(sp.Eq(f, 0), x) == [sp.sqrt(2) * h / 2]
    crit = sp.solve(sp.diff(f, x), x)
    assert crit == [sp.sqrt(6) * h / 2]
    ratio = sp.simplify(f.subs(x, crit[0]) / f.subs(x, 0))
    assert ratio == -8 * sp.sqrt(10) / 125 and round(float(-ratio), 3) == 0.202


def test_activating_function_scales_with_distance():
    """中央の値は 1/h³ に比例するので、距離が 2 倍になると 1/8。"""
    assert (1 / 2**3) == 0.125


def test_strength_duration():
    """ワイスの式 I = I_rh(1 + τ_ch/PW)、時値 τ_ch = 200 µs。パルス幅 50・100・200・500・1000 µs で、閾値電流は基電流の 5.0・3.0・2.0・1.4・1.2 倍、
    電荷（I_rh·µs 単位）は 250・300・400・700・1200、エネルギー（I_rh²·µs 単位）は 1250・900・800・980・1440。電荷はパルスが短いほど小さく、エネルギーは PW = τ_ch で最小。"""
    tc = 200
    rows = [(round(1 + tc / pw, 1), round((1 + tc / pw) * pw), round((1 + tc / pw) ** 2 * pw)) for pw in (50, 100, 200, 500, 1000)]
    assert rows == [(5.0, 250, 1250), (3.0, 300, 900), (2.0, 400, 800), (1.4, 700, 980), (1.2, 1200, 1440)]
    pw = sp.symbols('pw', positive=True)
    E = (1 + 200 / pw) ** 2 * pw
    assert sp.solve(sp.diff(E, pw), pw) == [200]


# ---------------- 2 項：電荷注入の安全限界 ----------------


def test_shannon_limit():
    """シャノンの式 log₁₀(D) = k − log₁₀(Q)（D：電荷密度 µC/cm²/相、Q：電荷 µC/相）、k = 1.85 で、許される最大の電荷は Q = √(10^k A)。
    面積 0.06 cm² では 2.06 µC（34 µC/cm²）、2000 µm²（2×10⁻⁵ cm²）では 0.0376 µC（1880 µC/cm²）。"""
    Q = lambda A: math.sqrt(10**1.85 * A)
    assert (round(Q(0.06), 2), round(Q(0.06) / 0.06)) == (2.06, 34)
    assert (round(Q(2e-5), 4), round(Q(2e-5) / 2e-5, -1)) == (0.0376, 1880)


def test_capacitive_injection_limit():
    """面積 2000 µm² の電極の二重層容量（20 µF/cm²）は 0.4 nF。10 nC を容量だけで注入すると電位は 25 V 変わる。0.6 V の変化で注入できるのは 0.24 nC。"""
    C = 20e-6 * 2e-5
    assert round(C * 1e9, 2) == 0.4
    assert round(10e-9 / C) == 25 and round(0.6 * C * 1e9, 2) == 0.24


# ---------------- 3 項：刺激波形 ----------------


def test_charge_imbalance_accumulates():
    """1 パルスあたり 0.1 nC（10 nC の 1 %）の電荷の不均衡が、100 Hz で繰り返す。容量 0.4 nF、漏れ抵抗 100 MΩ（時定数 40 ms）なら、
    電極の電位のずれは定常で (q/C)/(1 − e^{−T/τ}) = 1.13 V に達する。シミュレーションでも同じ値になる。"""
    C, R, q, Tp = 0.4e-9, 100e6, 0.1e-9, 0.01
    tau = R * C
    ss = q / C / (1 - math.exp(-Tp / tau))
    assert round(tau, 3) == 0.04 and round(ss, 2) == 1.13
    v = 0.0
    for _ in range(2000):
        v = (v + q / C) * math.exp(-Tp / tau)
    assert round(v + q / C, 2) == 1.13


def test_biphasic_balance():
    """陰極相 100 µA × 100 µs と陽極相 50 µA × 200 µs は、どちらも 10 nC で電荷がつり合う。"""
    assert math.isclose(100e-6 * 100e-6, 50e-6 * 200e-6) and math.isclose(100e-6 * 100e-6, 10e-9)
