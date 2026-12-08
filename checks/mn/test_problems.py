"""問題ファイルの模範解答の検算（設計書 6 章の検証手順 2〜3）。"""

import math

import sympy as sp
import yaml

from conftest import ROOT


def load(rel):
    return yaml.safe_load((ROOT / rel).read_text(encoding="utf-8"))


def test_p_mn_membrane_0001():
    p = load("content/problems/mn/membrane/p0001.yaml")
    rt_f = 1000 * 8.314 * 310.15 / 96485
    expected = rt_f * math.log(5 / 140)
    assert abs(p["answer"]["value"] - expected) <= p["answer"]["tolerance"]
    # 問題文どおりの定数でも、厳密な定数でも許容範囲内
    rt_f_exact = 1000 * 8.314462618 * 310.15 / 96485.33212
    assert abs(p["answer"]["value"] - rt_f_exact * math.log(5 / 140)) <= p["answer"]["tolerance"]


def test_p_mn_cable_0001():
    p = load("content/problems/mn/cable/p0001.yaml")
    t, tau_m, R_in, I, E_L = sp.symbols("t tau_m R_in I E_L", positive=True)
    ns = {"t": t, "tau_m": tau_m, "R_in": R_in, "I": I, "E_L": E_L}
    V = sp.sympify(p["answer"]["expr"], locals=ns)
    # 微分方程式と初期条件を満たす
    assert sp.simplify(tau_m * V.diff(t) - (-(V - E_L) + R_in * I)) == 0
    assert sp.simplify(V.subs(t, 0) - E_L) == 0
    # 90 % 到達時刻（一意）
    t90 = sp.solve(sp.Eq(1 - sp.exp(-t / tau_m), sp.Rational(9, 10)), t)
    assert len(t90) == 1 and sp.simplify(t90[0] - tau_m * sp.log(10)) == 0


def test_p_mn_hh_0001():
    p = load("content/problems/mn/hh/p0001.yaml")
    t, alpha, beta, n0 = sp.symbols("t alpha beta n0", positive=True)
    n = sp.sympify(p["answer"]["expr"], locals={"t": t, "alpha": alpha, "beta": beta, "n0": n0})
    assert sp.simplify(n.diff(t) - (alpha * (1 - n) - beta * n)) == 0
    assert sp.simplify(n.subs(t, 0) - n0) == 0
    # 数値を代入して別解（数値積分）と一致することも確かめる（一意性の確認）
    from scipy.integrate import solve_ivp
    a, b, x0 = 0.3, 0.1, 0.2
    sol = solve_ivp(lambda _t, y: [a * (1 - y[0]) - b * y[0]], [0, 10], [x0], rtol=1e-10, atol=1e-12)
    exact = float(n.subs({alpha: a, beta: b, n0: x0, t: 10}))
    assert abs(sol.y[0, -1] - exact) < 1e-8
