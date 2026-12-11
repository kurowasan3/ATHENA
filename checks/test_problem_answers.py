"""問題の正解と受理例・拒否例の検算（設計書 6 章の検証手順 2〜4）。

- 数値の問題：正解値を独立に計算し直し、問題ファイルの値と一致すること
- 式の問題：正解の式が物理的に正しいこと（微分方程式を満たす等）を SymPy で確かめる
- 受理例は正解と記号的に等価で、拒否例は等価でないこと（ブラウザの採点器とは独立に確認）
"""

import math
import re
from pathlib import Path

import pytest
import sympy as sp
import yaml

from conftest import ROOT

R, F, NA, QE, EPS0 = 8.314, 96485, 6.022e23, 1.602e-19, 8.854e-12


def rt_f(temp_c):
    return 1000 * R * (temp_c + 273.15) / F


def ghk(p_na):
    p, ci, co = {"K": 1, "Na": p_na, "Cl": 0.45}, {"K": 400, "Na": 50, "Cl": 40}, {"K": 20, "Na": 440, "Cl": 560}
    num = p["K"] * co["K"] + p["Na"] * co["Na"] + p["Cl"] * ci["Cl"]
    den = p["K"] * ci["K"] + p["Na"] * ci["Na"] + p["Cl"] * co["Cl"]
    return rt_f(6.3) * math.log(num / den)


def sphere_fraction():
    r = 5e-4  # cm
    need = 1e-6 * 0.1 / QE * 4 * math.pi * r**2
    k = 0.140 * 4 / 3 * math.pi * r**3 * 1e-3 * NA
    return need / k


# 数値の問題：問題文の定数で独立に計算した値
NUMERIC = {
    "p.mn.membrane.0001": lambda: rt_f(37) * math.log(5 / 140),
    "p.mn.membrane.0002": lambda: rt_f(37) * math.log(145 / 15),
    "p.mn.membrane.0003": lambda: -rt_f(37) * math.log(110 / 10),
    "p.mn.membrane.0004": lambda: rt_f(37) / 2 * math.log(2 / 1e-4),
    "p.mn.membrane.0005": lambda: rt_f(20) * math.log(10),
    "p.mn.membrane.0007": lambda: 140 * math.exp(-70 / rt_f(37)),
    "p.mn.membrane.0009": lambda: ghk(0.04),
    "p.mn.membrane.0010": lambda: ghk(20),
    "p.mn.membrane.0013": lambda: 2.1 * EPS0 / 3e-9 * 100,
    "p.mn.membrane.0014": lambda: 1e-6 * 0.08 * 1e-8 / QE,
    "p.mn.membrane.0015": sphere_fraction,
    "p.mn.membrane.0017": lambda: (1 * -89 + 0.05 * 61 + 0.3 * -64) / 1.35,
    "p.mn.membrane.0018": lambda: 0.5 * (-70 - (-89)),
    "p.mn.cable.0002": lambda: 2e4 / (4 * math.pi * (20e-4) ** 2) * 20e-12 * 1000,
    "p.mn.cable.0003": lambda: _euler_two_steps(),
    "p.mn.cable.0006": lambda: 10 * math.exp(-0.1 / math.sqrt(2e-4 * 2e4 / (2 * 100))),
    "p.mn.hh.0003": lambda: 1740 / (10 - (-77)),
    "p.mn.hh.0005": lambda: _n4_fraction(),
    "p.mn.hh.0006": lambda: _alpha_n_at(-55.0),
    "p.mn.hh.0007": lambda: 36 * 0.318**4 * (-65 + 77),
    "p.mn.hh.0010": lambda: _hh_rate_scipy(20.0),
    "p.mn.numerics.0001": lambda: abs((1 - 2 / 10) ** 5 - math.exp(-1)),
    "p.mn.numerics.0003": lambda: math.log2((0.3678797744 - 0.3678794611) / (0.3678794611 - 0.3678794424)),
    "p.mn.numerics.0004": lambda: 1 - 15 / 10,
    "p.mn.numerics.0007": lambda: 2 / ((300 + 36 + 0.3) / 1 + 40),
    "p.mn.numerics.0008": lambda: _richardson_problem(),
    "p.mn.numerics.0010": lambda: 5.20 + 0.05 * (0 - (-0.9)) / (1.5 - (-0.9)),
}


def _richardson_problem():
    # 問題文の 2 つの値が 2 章の受動膜の Euler 法の結果であることも確かめる
    def eul(dt):
        v = -65.0
        for _ in range(int(round(4.0 / dt))):
            v = v + dt / 20 * (-(v + 65) + 16)
        return v
    y1, y2 = eul(1.0), eul(0.5)
    assert abs(y1 - (-62.0321)) < 5e-5 and abs(y2 - (-62.0664)) < 5e-5
    return 2 * (-62.0664) - (-62.0321)


def _n4_fraction():
    # 問題文の値（n0 = 0.318、n∞ = 0.909）で t = τ/2 のときの n^4 の進み具合
    n0, ninf = 0.318, 0.909
    n = ninf + (n0 - ninf) * math.exp(-0.5)
    return (n**4 - n0**4) / (ninf**4 - n0**4)


def _alpha_n_at(v):
    # 0/0 の点は極限を記号計算で求める（数値実装を使わない）
    x = sp.symbols("x")
    return float(sp.limit(0.01 * x / (1 - sp.exp(-x / 10)), x, v + 55))


def _hh_rate_scipy(amp):
    # 画面（JS）とは独立に、SciPy の参照実装で 490 ms の刺激の後半の発火頻度を求める
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    import hh_reference as hh
    t, v = hh.simulate(amp, t_max=500.0, t_on=10.0)
    ts = hh.spike_times(t, v)
    late = ts[ts >= 10 + 490 / 2]
    return (len(late) - 1) / (late[-1] - late[0]) * 1000


def _euler_two_steps():
    v, tau, el, drive = -65.0, 20.0, -65.0, 16.0
    for _ in range(2):
        v = v + 1.0 / tau * (-(v - el) + drive)
    return v


def _ode_rc(expr, s):
    t, tau, R_in, I, EL = s["t"], s["tau_m"], s["R_in"], s["I"], s["E_L"]
    assert sp.simplify(tau * sp.diff(expr, t) - (-(expr - EL) + R_in * I)) == 0
    assert sp.simplify(expr.subs(t, 0) - EL) == 0


def _t90(expr, s):
    tau = s["tau_m"]
    assert sp.simplify(1 - sp.exp(-expr / tau) - sp.Rational(9, 10)) == 0


def _gating(expr, s):
    t, a, b, n0 = s["t"], s["alpha"], s["beta"], s["n0"]
    assert sp.simplify(sp.diff(expr, t) - (a * (1 - expr) - b * expr)) == 0
    assert sp.simplify(expr.subs(t, 0) - n0) == 0


def _nernst_boltzmann(expr, s):
    # c_in / c_out = exp(-z F V / (R T)) を満たす
    lhs = s["c_in"] / s["c_out"]
    rhs = sp.exp(-s["z"] * s["F"] * expr / (s["R"] * s["T"]))
    assert sp.simplify(sp.expand_log(sp.log(lhs) - sp.log(rhs), force=True)) == 0


def _zero_flux(expr, s):
    # d ln c/dx = -k dphi/dx を内（phi = V）から外（phi = 0）へ積分した結果と一致
    x, k, V = sp.symbols("x"), s["k"], s["V"]
    integral = sp.integrate(-k * 1, (x, V, 0))  # ∫_{phi_in}^{phi_out} -k dphi
    assert sp.simplify(sp.log(expr) - integral) == 0


def _ghk_two_ions(expr, s):
    v = sp.symbols("v", real=True)
    total = s["P_K"] * (s["K_i"] - s["K_o"] * sp.exp(-v)) + s["P_Na"] * (s["Na_i"] - s["Na_o"] * sp.exp(-v))
    v_sol = expr * s["F"] / (s["R"] * s["T"])
    assert sp.simplify(total.subs(v, v_sol)) == 0


def _ghk_current(expr, s):
    # J = expr（P = Dβ/L）が、c' − (u/L)c = −J/D と両端の境界条件 c(0) = βc_in・c(L) = βc_out を満たす
    x = sp.symbols("x", real=True)
    D, L, beta = sp.symbols("D L beta", positive=True)
    u, c_in, c_out = s["u"], s["c_in"], s["c_out"]
    J = expr.subs(s["P"], D * beta / L)
    c = sp.Function("c")
    sol = sp.dsolve(sp.Eq(c(x).diff(x) - u / L * c(x), -J / D), c(x), ics={c(0): beta * c_in}).rhs
    assert sp.simplify(sol.subs(x, L) - beta * c_out) == 0


def _ode_two_ions(expr, s):
    # キルヒホッフの電流則：I_ext = C_m dV/dt + g1(V − E1) + g2(V − E2)
    C, g1, g2, E1, E2, V, I = (s[k] for k in ("C_m", "g1", "g2", "E1", "E2", "V", "I_ext"))
    assert sp.simplify(I - (C * expr + g1 * (V - E1) + g2 * (V - E2))) == 0


def _length_constant(expr, s):
    # λ² が、ケーブル方程式で v_xx にかかる係数 (π a²/R_i)·R_m/(2π a) に等しく、λ > 0
    a, Rm, Ri = s["a"], s["R_m"], s["R_i"]
    assert sp.simplify(expr**2 - (sp.pi * a**2 / Ri) * Rm / (2 * sp.pi * a)) == 0
    assert expr.subs({a: 1, Rm: 1, Ri: 1}) > 0


def _hh_voltage_equation(expr, s):
    # 電流の保存：I_ext = C_m dV/dt + Na・K・漏れの電流（外向き正）。べきは m^3 h と n^4
    k = {n: s[n] for n in ("C_m", "gNa", "gK", "gL", "ENa", "EK", "EL", "m", "h", "n", "V", "I_ext")}
    ion = k["gNa"] * k["m"]**3 * k["h"] * (k["V"] - k["ENa"]) + k["gK"] * k["n"]**4 * (k["V"] - k["EK"]) + k["gL"] * (k["V"] - k["EL"])
    assert sp.simplify(k["I_ext"] - (k["C_m"] * expr + ion)) == 0


def _rk4_factor(expr, s):
    # RK4 を dy/dt = λy に 1 ステップ記号的に適用した結果と一致する
    lam, h, y0 = sp.symbols("lambda h y0")
    f = lambda y: lam * y
    k1 = f(y0); k2 = f(y0 + h / 2 * k1); k3 = f(y0 + h / 2 * k2); k4 = f(y0 + h * k3)
    y1 = y0 + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    assert sp.simplify(sp.expand(y1 / y0).subs(h, s["z"] / lam) - expr) == 0


def _backward_euler_factor(expr, s):
    # y1 = y0 + z·y1 を満たす（y0 = 1）
    z = s["z"]
    assert sp.simplify(expr - (1 + z * expr)) == 0


def _chord(expr, s):
    g1, g2, E1, E2 = s["g1"], s["g2"], s["E1"], s["E2"]
    assert sp.simplify(g1 * (expr - E1) + g2 * (expr - E2)) == 0


# 式の問題：正解の式そのものが正しいことの確認（問題 ID と解答欄の番号ごと）
TRUTH = {
    ("p.mn.cable.0001", 0): _ode_rc,
    ("p.mn.cable.0001", 1): _t90,
    ("p.mn.hh.0001", 0): _gating,
    ("p.mn.membrane.0006", 0): _nernst_boltzmann,
    ("p.mn.membrane.0008", 0): _zero_flux,
    ("p.mn.membrane.0011", 0): _ghk_two_ions,
    ("p.mn.membrane.0016", 0): _chord,
    ("p.mn.membrane.0019", 0): _ghk_current,
    ("p.mn.membrane.0021", 0): _ode_two_ions,
    ("p.mn.cable.0004", 0): _length_constant,
    ("p.mn.hh.0008", 0): _hh_voltage_equation,
    ("p.mn.numerics.0002", 0): _rk4_factor,
    ("p.mn.numerics.0005", 0): _backward_euler_factor,
}


from problem_answers import collect as _collect

_N, _T, CHOICE = _collect()
assert not set(_N) & set(NUMERIC) and not set(_T) & set(TRUTH), "問題 ID の重複"
NUMERIC.update(_N)
TRUTH.update(_T)


def problems():
    for path in sorted((ROOT / "content" / "problems").rglob("*.yaml")):
        yield yaml.safe_load(path.read_text(encoding="utf-8"))


def parts(p):
    a = p["answer"]
    return a.get("parts", [a])


def to_sympy(text, symbols):
    t = text.replace("−", "-").replace("×10^", "e").replace("^", "**")
    t = re.sub(r"\bln\s*\(", "log(", t)
    t = re.sub(r"\be\*\*", "E**", t)
    return sp.sympify(t, locals={**symbols, "log": sp.log, "exp": sp.exp, "E": sp.E}, rational=True)


def test_answers_recomputed():
    seen = set()
    for p in problems():
        for spec in parts(p):
            if spec["kind"] != "numeric":
                continue
            assert p["id"] in NUMERIC, f"{p['id']}: 正解値を計算し直す関数が NUMERIC にない"
            expected = NUMERIC[p["id"]]()
            tol = spec.get("tolerance") or abs(spec["value"]) * spec["rel_tolerance"]
            # 正解値は、独立に計算した値から許容誤差の 1/5 以内にあること
            assert abs(spec["value"] - expected) <= tol / 5, f"{p['id']}: 正解 {spec['value']} と再計算 {expected}"
            seen.add(p["id"])
    assert seen, "数値の問題が 1 つもない"


@pytest.mark.parametrize("problem", list(problems()), ids=lambda p: p["id"])
def test_expression_variants_match_sympy(problem):
    for i, spec in enumerate(parts(problem)):
        if spec["kind"] != "expression":
            continue
        syms = {name: sp.Symbol(name, positive=lo >= 0, real=True) for name, (lo, hi) in spec["variables"].items()}
        ref = to_sympy(spec["expr"], syms)
        key = (problem["id"], i)
        assert key in TRUTH, f"{problem['id']}#{i}: 正解の式を確かめる関数が TRUTH にない"
        TRUTH[key](ref, syms)
        for x in spec.get("accept", []):
            d = sp.simplify(sp.expand_log(to_sympy(x, syms) - ref, force=True))
            assert d == 0, f"受理例「{x}」が正解と等価でない"
            # 記号計算に加え、高精度の数値でも範囲内のすべての点で一致すること
            assert _max_rel_diff(to_sympy(x, syms), ref, spec["variables"], syms) < 1e-30, f"受理例「{x}」が数値で一致しない"
        for x in spec.get("reject", []):
            # simplify が 0 にできないだけでは「等価でない」証明にならない。値が違う点（反例）を実際に示す
            assert _max_rel_diff(to_sympy(x, syms), ref, spec["variables"], syms) > 1e-6, f"拒否例「{x}」が正解と区別できない（反例が見つからない）"


def _max_rel_diff(a, b, variables, syms, n=40):
    """変数の範囲内の点で、2 つの式の相対差の最大値を 50 桁の精度で求める（範囲の両端も含める）。"""
    import random
    import mpmath
    mpmath.mp.dps = 50
    rnd = random.Random(12345)
    names = list(variables)
    fa = sp.lambdify([syms[k] for k in names], a, "mpmath")
    fb = sp.lambdify([syms[k] for k in names], b, "mpmath")
    worst = mpmath.mpf(0)
    for j in range(n):
        pt = [mpmath.mpf(variables[k][0] if j == 0 else variables[k][1] if j == 1 else variables[k][0] + (variables[k][1] - variables[k][0]) * rnd.random()) for k in names]
        va, vb = fa(*pt), fb(*pt)
        if not (mpmath.isfinite(va) and mpmath.isfinite(vb)) or mpmath.im(va) != 0 or mpmath.im(vb) != 0:
            continue
        worst = max(worst, abs(va - vb) / max(abs(va), abs(vb), mpmath.mpf("1e-40")))
    return worst


def test_self_graded_have_rubric():
    for p in problems():
        if any(spec["kind"] == "self-graded" for spec in parts(p)):
            assert p.get("rubric"), f"{p['id']}: 採点基準がない"


def test_choice_answers():
    """選択問題：選択肢が重複せず、正解の番号が範囲内にあること。計算で決まるものは CHOICE で正解の番号を計算し直す。"""
    ids = set()
    for p in problems():
        for spec in parts(p):
            if spec["kind"] != "choice":
                continue
            opts = spec["options"]
            assert len(set(opts)) == len(opts), f"{p['id']}: 選択肢が重複している"
            assert 0 <= spec["correct"] < len(opts), f"{p['id']}: 正解の番号が範囲外"
            if p["id"] in CHOICE:
                assert CHOICE[p["id"]]() == spec["correct"], f"{p['id']}: 計算した正解の番号と一致しない"
            ids.add(p["id"])
    assert set(CHOICE) <= ids, f"CHOICE にあるが選択問題でない：{set(CHOICE) - ids}"
