"""神経工学 6 章「埋植型デバイス」の講義の主張の検算。"""
import math

import sympy as sp

P_SAT = 0.062  # 37 ℃ の飽和水蒸気圧（atm、約 6.3 kPa）
KT = 0.5       # 組織の熱伝導率（W/m/K）


# ---------------- 1 項：封止 ----------------


def test_moisture_ingress_time():
    """内部の容積 V、漏れ率 L（atm·cm³/s）の容器に、外の水蒸気（分圧 0.062 atm）が入る。内部の分圧は時定数 τ = V/L で外に近づくので、
    5000 ppm（0.005 atm）に達する時間は −τ ln(1 − 0.005/0.062)。V = 0.1 cm³ で L = 10⁻¹²・10⁻¹⁰・10⁻⁹ なら 266・2.66・0.27 年。V = 0.01 cm³ なら 1/10。"""
    yr = 3.156e7
    t = lambda V, L: -(V / L) * math.log(1 - 0.005 / P_SAT) / yr
    assert [round(t(0.1, L), 2) for L in (1e-12, 1e-10, 1e-9)] == [266.42, 2.66, 0.27]
    assert math.isclose(t(0.01, 1e-12), t(0.1, 1e-12) / 10)


def test_first_order_filling():
    """dp/dt = (L/V)(p_out − p) の解は p = p_out(1 − e^{−tL/V})（記号計算）。"""
    t, L, V, po = sp.symbols('t L V p_o', positive=True)
    p = sp.Function('p')
    sol = sp.dsolve(sp.Eq(p(t).diff(t), L / V * (po - p(t))), p(t), ics={p(0): 0})
    assert sp.simplify(sol.rhs - po * (1 - sp.exp(-t * L / V))) == 0


# ---------------- 2 項：無線給電と通信 ----------------


def test_inductive_link_efficiency():
    """2 つのコイル（Q = 50 ずつ）の最大効率 η = x/(1 + √(1 + x))²、x = k²Q₁Q₂。結合係数 k = 0.02・0.05・0.1・0.2 で 0.17・0.46・0.67・0.82。"""
    eta = lambda k: (lambda x: x / (1 + math.sqrt(1 + x)) ** 2)(k * k * 2500)
    assert [round(eta(k), 2) for k in (0.02, 0.05, 0.1, 0.2)] == [0.17, 0.46, 0.67, 0.82]


def test_communication_power():
    """46.08 Mbit/s（96 チャネルの生データ）を 1 bit あたり 1 nJ・100 pJ・10 pJ で送ると 46.1・4.61・0.46 mW。"""
    assert [round(46.08e6 * e * 1e3, 2) for e in (1e-9, 1e-10, 1e-11)] == [46.08, 4.61, 0.46]


# ---------------- 3 項：発熱 ----------------


def test_sphere_temperature_rise_no_perfusion():
    """熱伝導率 0.5 W/m/K の組織の中で、半径 a の球が P を出すと、表面の温度上昇は P/(4πk a)（血流なし）。
    P = 10 mW で a = 2・5 mm なら 0.80・0.32 ℃。1 ℃ に抑えるには P ≤ 12.6・31.4 mW。"""
    dT = lambda P, a: P / (4 * math.pi * KT * a)
    assert (round(dT(10e-3, 2e-3), 2), round(dT(10e-3, 5e-3), 2)) == (0.8, 0.32)
    assert (round(4 * math.pi * KT * 2e-3 * 1e3, 1), round(4 * math.pi * KT * 5e-3 * 1e3, 1)) == (12.6, 31.4)


def test_sphere_solution_satisfies_laplace():
    """T(r) = P/(4πk r) は球対称のラプラス方程式を満たし、表面での熱流の総量は P。"""
    r, P, k = sp.symbols('r P k', positive=True)
    T = P / (4 * sp.pi * k * r)
    assert sp.simplify(sp.diff(r**2 * sp.diff(T, r), r) / r**2) == 0
    assert sp.simplify(-k * sp.diff(T, r) * 4 * sp.pi * r**2 - P) == 0


def test_perfusion_reduces_rise():
    """ペンズの生体伝熱方程式で、血流の項 w ρc（w = 0.0083 s⁻¹、ρc = 4×10⁶ J/m³/K）があると、特性長 L = √(k/(wρc)) = 3.88 mm。
    球の表面の温度上昇は P/(4πk a (1 + a/L)) で、P = 10 mW、a = 2・5 mm なら 0.53・0.14 ℃。
    T(r) = A e^{−r/L}/r が方程式を満たすこと（記号計算）。"""
    L = math.sqrt(KT / (0.0083 * 4e6))
    assert round(L * 1e3, 2) == 3.88
    dT = lambda a: 10e-3 / (4 * math.pi * KT * a * (1 + a / L))
    assert (round(dT(2e-3), 2), round(dT(5e-3), 2)) == (0.53, 0.14)
    r, Ls, A = sp.symbols('r L A', positive=True)
    T = A * sp.exp(-r / Ls) / r
    assert sp.simplify(sp.diff(r**2 * sp.diff(T, r), r) / r**2 - T / Ls**2) == 0
    # 表面の熱流が P になるように A を決めると、表面温度は P/(4πka(1 + a/L))
    a, P, k = sp.symbols('a P k', positive=True)
    Aval = sp.solve(sp.Eq(-k * sp.diff(T, r).subs(r, a) * 4 * sp.pi * a**2, P), A)[0]
    assert sp.simplify(T.subs({A: Aval, r: a}) - P / (4 * sp.pi * k * a * (1 + a / Ls))) == 0


def test_spike_count_data_rate_and_perfusion_units():
    """96 チャネルのスパイク数を 20 ms ごとに 8 bit で送ると 38.4 kbit/s で、46.08 Mbit/s の 1/1200。
    血流 100 g あたり毎分 50 mL（密度 1 として）は 0.5/60 = 0.0083 s⁻¹。"""
    rate = 96 * 50 * 8
    assert rate == 38400 and round(46.08e6 / rate) == 1200
    assert round(0.5 / 60, 4) == 0.0083
