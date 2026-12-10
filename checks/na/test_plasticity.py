"""神経解剖・生理 8 章「可塑性と学習の神経基盤」の講義の主張の検算。"""
import math

import numpy as np

AP, AM, TP, TM = 0.005, 0.00525, 0.020, 0.020


# ---------------- 1 項：長期増強 ----------------


def mg_unblock(v, mg=1.0):
    return 1 / (1 + mg / 3.57 * math.exp(-0.062 * v))


def test_nmda_coincidence():
    """Mg²⁺ 1 mM で、NMDA 受容体の開いている割合は −70 mV で 0.044、−20 mV で 0.51、0 mV で 0.78。−70 mV から −20 mV で 11.4 倍。"""
    assert round(mg_unblock(-70), 3) == 0.044
    assert round(mg_unblock(-20), 2) == 0.51 and round(mg_unblock(0), 2) == 0.78
    assert round(mg_unblock(-20) / mg_unblock(-70), 1) == 11.4


def stdp_drift(pre, post, t_total):
    """すべての前後のスパイクの組に STDP の窓を足し合わせ、1 秒あたりの重みの変化を返す（±200 ms まで）。"""
    lo = np.searchsorted(pre, post - 0.2)
    hi = np.searchsorted(pre, post + 0.2)
    dw = 0.0
    for t, a, b in zip(post, lo, hi):
        d = t - pre[a:b]
        dw += (AP * np.exp(-d[d > 0] / TP)).sum() - (AM * np.exp(d[d < 0] / TM)).sum()
    return dw / t_total


def test_stdp_uncorrelated_and_causal():
    """窓の積分 A₊τ₊ − A₋τ₋ = −5×10⁻⁶ s。前後が独立な 10 Hz のポアソン発火なら変化は 10·10·(−5×10⁻⁶) = −5×10⁻⁴ /s（抑圧）。
    前の発火の 2 割に 5 ms 遅れて後が発火する成分を加えると、理論値は 10·0.2·A₊e^{−5/20} + 10·12·(−5×10⁻⁶) = +7.19×10⁻³ /s（増強）、
    2000 秒のシミュレーション（seed 0）では 7.08×10⁻³ /s（差 2 % 未満）。"""
    assert math.isclose(AP * TP - AM * TM, -5e-6)
    assert math.isclose(10 * 10 * (AP * TP - AM * TM), -5e-4)
    theory = 10 * 0.2 * AP * math.exp(-0.25) + 10 * 12 * (AP * TP - AM * TM)
    assert round(theory * 1e3, 2) == 7.19
    rng = np.random.default_rng(0)
    t_total = 2000.0
    pre = np.sort(rng.uniform(0, t_total, rng.poisson(10 * t_total)))
    post0 = rng.uniform(0, t_total, rng.poisson(10 * t_total))
    trig = pre[rng.random(pre.size) < 0.2] + 0.005
    post = np.sort(np.concatenate([post0, trig]))
    sim = stdp_drift(pre, post, t_total)
    assert round(sim * 1e3, 2) == 7.08 and abs(sim / theory - 1) < 0.02


# ---------------- 2 項：長期抑圧と BCM 則 ----------------


def bcm_run(w0, eta=0.01, steps=20000):
    """2 つの直交する入力パターンを等確率で与える BCM 則（θ = E[y²]）の平均の更新。"""
    w = np.array(w0, float)
    for _ in range(steps):
        y = w.copy()
        th = np.mean(y ** 2)
        w = w + eta * 0.5 * y * (y - th)
    return w


def test_bcm_selectivity():
    """初期値 (0.6, 0.5) からは (2, 0)、(0.5, 0.6) からは (0, 2) に収束する（一方のパターンだけに応答する選択性）。"""
    assert np.allclose(bcm_run([0.6, 0.5]), [2, 0], atol=1e-6)
    assert np.allclose(bcm_run([0.5, 0.6]), [0, 2], atol=1e-6)


def test_bcm_fixed_point_stability():
    """平均の力学 f(w) = ½ y(y − θ) のヤコビ行列の固有値は、対称な固定点 (1, 1) で ±½（鞍点）、選択的な固定点 (2, 0) で −1, −1（安定）。"""

    def f(w):
        return 0.5 * w * (w - np.mean(w ** 2))

    def jac(w0, e=1e-6):
        j = np.zeros((2, 2))
        for k in range(2):
            d = np.zeros(2)
            d[k] = e
            j[:, k] = (f(w0 + d) - f(w0 - d)) / (2 * e)
        return np.sort(np.linalg.eigvals(j).real)

    assert np.allclose(jac(np.array([1.0, 1.0])), [-0.5, 0.5], atol=1e-6)
    assert np.allclose(jac(np.array([2.0, 0.0])), [-1, -1], atol=1e-6)


# ---------------- 3 項：皮質の再編成 ----------------


def subtractive_hebb(c, w0, eta=0.01, steps=2000):
    w = np.array(w0, float)
    for _ in range(steps):
        g = c @ w
        w = np.clip(w + eta * (g - g.mean()), 0, 1)
    return w


def test_ocular_dominance():
    """両眼の入力の相関行列 [[1, 0.5], [0.5, 1]] の固有値は 0.5（差のモード）と 1.5（和のモード）。
    和を保つ減算型の正規化のヘブ則では差のモードだけが育ち、(0.51, 0.49) から (1, 0) になる（片眼の優位）。"""
    c = np.array([[1, 0.5], [0.5, 1]])
    assert np.allclose(np.linalg.eigvalsh(c), [0.5, 1.5])
    assert np.allclose(subtractive_hebb(c, [0.51, 0.49]), [1, 0])


def test_monocular_deprivation():
    """片眼（1 番）の入力の振幅を半分にすると相関行列は [[0.25, 0.25], [0.25, 1]]。
    等しい (0.5, 0.5) からも、遮蔽した眼を有利にした (0.7, 0.3) からも (0, 1) になり、遮蔽した眼の結合が失われる。"""
    c = np.array([[0.25, 0.25], [0.25, 1.0]])
    assert np.allclose(subtractive_hebb(c, [0.5, 0.5]), [0, 1])
    assert np.allclose(subtractive_hebb(c, [0.7, 0.3]), [0, 1])
