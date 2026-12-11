"""mn（数理神経科学）5 章以降の問題の正解の再計算。"""
import math

from scipy.optimize import brentq


def _fhn_fixed_v(i_ext, a=0.7, b=0.8):
    return brentq(lambda v: v - v ** 3 / 3 - (v + a) / b + i_ext, -3, 3)


def _fhn_tr0_current(eps, a=0.7, b=0.8):
    v = -math.sqrt(1 - eps * b)
    return (v + a) / b - v + v ** 3 / 3


def _fhn_kind_at(i_ext, eps=0.08, a=0.7, b=0.8):
    v = _fhn_fixed_v(i_ext, a, b)
    tr = 1 - v * v - eps * b
    det = (1 - v * v) * (-eps * b) + eps
    assert round(tr, 3) == -0.208 and round(det, 3) == 0.089
    if det < 0:
        return 2
    if tr < 0:
        return 1 if tr * tr < 4 * det else 0
    return 3


NUMERIC = {
    "p.mn.reduced.0001": lambda: _fhn_fixed_v(0.2),
    "p.mn.reduced.0002": lambda: _fhn_tr0_current(0.1),
    "p.mn.reduced.0004": lambda: 5 * math.sqrt(4 / 1),
}

CHOICE = {
    "p.mn.reduced.0003": lambda: _fhn_kind_at(0.2),
}


def _lif_rate(tau, r_meg, i_na, th, tref):
    v_inf = r_meg * i_na
    return 1000 / (tref + tau * math.log(v_inf / (v_inf - th)))


def _self_exc_fixed(i_ext, w=8, theta=4):
    phi = lambda x: 1 / (1 + math.exp(-(x - theta)))
    # 根がちょうど 1 つであることも確かめる
    import numpy as np
    rs = np.linspace(0, 1, 20001)
    g = rs - 1 / (1 + np.exp(-(w * rs + i_ext - theta)))
    assert np.sum(np.sign(g[:-1]) != np.sign(g[1:])) == 1
    return brentq(lambda r: r - phi(w * r + i_ext), 0.5, 1)


def _lif_rheobase(expr, s):
    import sympy as sp
    # 電流 I_rh のとき V∞ = E_L + R_in I がちょうど閾値になる
    assert sp.simplify(s["E_L"] + s["R_in"] * expr - s["V_th"]) == 0


def _stp_steady(u, tau, rate):
    e = math.exp(-1000 / rate / tau)
    return (1 - e) / (1 - (1 - u) * e)


def _isn_di_dhi(wee, wei, wie, wii, te=10, ti=5):
    import numpy as np
    j = np.array([[(wee - 1) / te, -wei / te], [wie / ti, -(1 + wii) / ti]])
    assert np.trace(j) < 0 and np.linalg.det(j) > 0 and wee > 1
    d = (1 - wee) * (1 + wii) + wei * wie
    return (1 - wee) / d


NUMERIC.update({
    "p.mn.lif.0001": lambda: _lif_rate(20, 10, 2.5, 15, 3),
    "p.mn.lif.0003": lambda: 20 * math.log(1 / 0.1),
    "p.mn.lif.0004": lambda: _self_exc_fixed(1.5),
    "p.mn.spikestats.0001": lambda: 1 - math.exp(-10 * 0.2),
    "p.mn.spikestats.0002": lambda: (1 / 40 - 0.005) / (1 / 40),
    "p.mn.spikestats.0003": lambda: 1 + 3 ** 2 * 0.5 / 10,
    "p.mn.synapse.0001": lambda: 1 * 10 / (10 - 1) * math.log(10 / 1),
    "p.mn.synapse.0002": lambda: 1 / (1 + 1 / 3.57 * math.exp(-0.062 * -40)),
    "p.mn.synapse.0003": lambda: _stp_steady(0.4, 500, 10),
    "p.mn.synapse.0004": lambda: _isn_di_dhi(1.5, 2, 2, 0.5),
})

TRUTH = {
    ("p.mn.lif.0002", 0): _lif_rheobase,
}


def _kalman_steady(a, q, info):
    p = 1.0
    for _ in range(10000):
        p_new = 1 / (1 / (a * a * p + q) + info)
        if abs(p_new - p) < 1e-15:
            break
        p = p_new
    return p


def _gauss_tuning_fisher(x_deg, t=0.1):
    f = 2 + 48 * math.exp(-x_deg ** 2 / 800)
    fp = -48 * math.exp(-x_deg ** 2 / 800) * x_deg / 400
    return t * fp * fp / f


NUMERIC.update({
    "p.mn.bifurcation.0001": lambda: math.pi / math.sqrt(0.04),
    "p.mn.bifurcation.0002": lambda: math.sqrt(0.02 / 0.5),
    "p.mn.population.0001": lambda: 8 / (5 * 0.25 - 1),
    "p.mn.population.0002": lambda: 400 * 0.2 * 0.020 * (10 + 15 * (1 - 6 * 0.25)),
    "p.mn.population.0003": lambda: math.sqrt(400 * 0.2 ** 2 * 0.020 * (10 + 15 * (1 + 6 ** 2 * 0.25))),
    "p.mn.coding.0001": lambda: 2 + 48 * math.exp(-30 ** 2 / (2 * 20 ** 2)),
    "p.mn.coding.0002": lambda: _gauss_tuning_fisher(30),
    "p.mn.coding.0003": lambda: -sum(p * math.log2(p) for p in (0.5, 0.25, 0.125, 0.125)),
    "p.mn.coding.0004": lambda: 0.5 * math.log2(1 + 7),
    "p.mn.decoding.0001": lambda: (8 / 36) / (1 / 36 + 1 / 100),
    "p.mn.decoding.0002": lambda: _kalman_steady(0.9, 1, 2),
    "p.mn.frontier.0001": lambda: sum([4, 4, 1, 1]) ** 2 / sum(x * x for x in [4, 4, 1, 1]),
    "p.mn.frontier.0002": lambda: math.log2(8 / 1 + 1) / 1.5,
})
