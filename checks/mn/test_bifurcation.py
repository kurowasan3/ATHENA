"""数理神経科学 9 章「分岐理論と興奮性」の講義の主張の検算。

鞍点–結節（SNIC）と Hopf の標準形、第 1 リアプノフ係数、位相応答曲線（PRC）。
Morris–Lecar のパラメータは 5 章（checks/mn/test_reduced.py）と同じ。
"""
import math

import numpy as np
import sympy as sp
from scipy import integrate
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

# ---------------- 共通：第 1 リアプノフ係数 ----------------


def first_lyapunov(fexpr, xs, point, subs=None):
    """Kuznetsov の不変な公式で第 1 リアプノフ係数を求める。
    q は A q = iω q（numpy の固有ベクトル、長さ 1）、p は Aᵀp = −iω p、⟨p, q⟩ = 1 と規格化する。
    値の大きさは q の規格化に依存するが、符号（負：超臨界、正：亜臨界）はよらない。"""
    x = sp.Matrix(xs)
    F = sp.Matrix(fexpr).subs(subs or {})
    n = len(xs)
    pt = dict(zip(xs, point))
    A = np.array(F.jacobian(x).subs(pt), dtype=float)
    ev, V = np.linalg.eig(A)
    k = int(np.argmax(ev.imag))
    om, q = ev[k].imag, V[:, k]
    evt, Wt = np.linalg.eig(A.T)
    p = Wt[:, int(np.argmin(np.abs(evt + 1j * om)))]
    p = p / np.conj(np.vdot(p, q))
    H = np.array([[[complex(sp.diff(F[i], x[j], x[l]).subs(pt)) for l in range(n)] for j in range(n)] for i in range(n)])
    T = np.array([[[[complex(sp.diff(F[i], x[j], x[l], x[m]).subs(pt)) for m in range(n)] for l in range(n)]
                   for j in range(n)] for i in range(n)])
    B = lambda a, b: np.einsum('ijk,j,k->i', H, a, b)  # noqa: E731
    C3 = lambda a, b, c: np.einsum('ijkl,j,k,l->i', T, a, b, c)  # noqa: E731
    qb = np.conj(q)
    h11 = np.linalg.solve(A, B(q, qb))
    h20 = np.linalg.solve(2j * om * np.eye(n) - A, B(q, q))
    val = np.vdot(p, C3(q, q, qb)) - 2 * np.vdot(p, B(q, h11)) + np.vdot(p, B(qb, h20))
    return om, val.real / (2 * om)


V_, W_, I_ = sp.symbols('v w I')

# ---------------- 1 項：鞍点–結節と SNIC ----------------


def test_saddle_node_bottleneck_time():
    """dx/dt = μ + x² で x = −∞ から +∞ まで通り抜ける時間は π/√μ。"""
    x, mu = sp.symbols('x mu', positive=True)
    assert sp.simplify(sp.integrate(1 / (mu + x**2), (x, -sp.oo, sp.oo)) - sp.pi / sp.sqrt(mu)) == 0


def test_theta_neuron_period():
    """θ ニューロン dθ/dt = (1 − cos θ) + (1 + cos θ) I の周期は π/√I。I = 0.01 で 31.4、0.04 で 15.7（4 倍で半分）。"""
    for I in [0.01, 0.04, 0.25, 1.0]:
        T = integrate.quad(lambda th: 1 / ((1 - math.cos(th)) + (1 + math.cos(th)) * I), -math.pi, math.pi, limit=200)[0]
        assert abs(T - math.pi / math.sqrt(I)) < 1e-6 * T
    assert round(math.pi / math.sqrt(0.01), 1) == 31.4 and round(math.pi / math.sqrt(0.04), 1) == 15.7


def test_theta_neuron_is_saddle_node_normal_form():
    """x = tan(θ/2) と置くと dx/dt = I + x²（時間を 2 倍に読み替えると μ + x² の形）。"""
    th, I = sp.symbols('theta I')
    x = sp.tan(th / 2)
    dth = (1 - sp.cos(th)) + (1 + sp.cos(th)) * I
    dx = sp.diff(x, th) * dth
    assert sp.simplify(sp.expand_trig(dx - (I + x**2))) == 0


# ---------------- 2 項：Hopf 分岐 ----------------


def test_hopf_normal_form_amplitudes():
    """超臨界 r' = μr − r³：振幅 √μ。亜臨界 r' = μr + r³ − r⁵：μ > −1/4 で r² = (1 ± √(1 + 4μ))/2 の周期解、
    μ = −1/4 で 2 つが r² = 1/2 で合体（周期解の鞍点–結節）、μ = 0 で大きい周期解は r = 1。"""
    mu, r = sp.symbols('mu r', real=True)
    sols = sp.solve(sp.Eq(mu + r**2 - r**4, 0), r**2)
    assert set(sp.simplify(s) for s in sols) == {(1 - sp.sqrt(1 + 4 * mu)) / 2, (1 + sp.sqrt(1 + 4 * mu)) / 2}
    assert [s.subs(mu, sp.Rational(-1, 4)) for s in sols] == [sp.Rational(1, 2)] * 2
    assert max(s.subs(mu, 0) for s in sols) == 1


def test_lyapunov_normal_form_sign():
    """検算の検算：x' = −y − x(x² + y²)、y' = x − y(x² + y²) は超臨界（係数が負）。"""
    x, y = sp.symbols('x y')
    om, l1 = first_lyapunov([-y - x * (x**2 + y**2), x - y * (x**2 + y**2)], [x, y], [0, 0])
    assert abs(om - 1) < 1e-12 and l1 < 0


def test_fhn_hopf_is_subcritical():
    """FHN（a = 0.7、b = 0.8、ε = 0.08）の 2 つの Hopf 点（I ≈ 0.331、1.419）はどちらも亜臨界（係数 > 0）。
    固有値の虚部 ω ≈ 0.276。"""
    a, b, eps = 0.7, 0.8, 0.08
    vh = math.sqrt(1 - eps * b)
    for vs, Iexp in [(-vh, 0.331), (vh, 1.419)]:
        wv = (vs + a) / b
        Ih = -(vs - vs**3 / 3 - wv)
        assert round(Ih, 3) == Iexp
        om, l1 = first_lyapunov([V_ - V_**3 / 3 - W_ + I_, eps * (V_ + a - b * W_)], [V_, W_], [vs, wv], {I_: Ih})
        assert round(om, 3) == 0.276 and l1 > 0


def test_bvdp_hopf_is_supercritical_and_sqrt_amplitude():
    """b = 0（Bonhoeffer–van der Pol 型）、ε = 0.1：a = 1 の Hopf は超臨界。
    a = 0.9995 と 0.998（1 からの距離が 4 倍）で振幅は 0.064 と 0.130、比は約 2.05（√ 則）。a = 0.985 では振幅が急に約 1.86 に跳ぶ（カナード爆発）。"""
    om, l1 = first_lyapunov([V_ - V_**3 / 3 - W_, 0.1 * (V_ + 1)], [V_, W_], [-1.0, -2 / 3])
    assert l1 < 0

    def amp(a, T):
        s = solve_ivp(lambda t, y: [y[0] - y[0]**3 / 3 - y[1], 0.1 * (y[0] + a)], [0, T],
                      [-a + 0.01, -a + a**3 / 3], rtol=1e-10, atol=1e-12, max_step=0.5)
        late = s.y[0][s.t > T * 0.75]
        return (late.max() - late.min()) / 2

    a1, a2 = amp(0.9995, 60000), amp(0.998, 16000)
    assert round(a1, 3) == 0.064 and round(a2, 3) == 0.130
    assert round(a2 / a1, 2) == 2.05
    assert round(amp(0.985, 6000), 2) == 1.86


ML_BASE = dict(vk=-84.0, vl=-60.0, vca=120.0, gk=8.0, gl=2.0, c=20.0, v1=-1.2, v2=18.0)
ML_HOPF = dict(v3=2.0, v4=30.0, phi=0.04, gca=4.4)
ML_SNIC = dict(v3=12.0, v4=17.4, phi=1 / 15, gca=4.0)


def ml_sym(pp):
    p = {**ML_BASE, **pp}
    minf = 0.5 * (1 + sp.tanh((V_ - p['v1']) / p['v2']))
    winf = 0.5 * (1 + sp.tanh((V_ - p['v3']) / p['v4']))
    tauw = 1 / sp.cosh((V_ - p['v3']) / (2 * p['v4']))
    F = (I_ - p['gca'] * minf * (V_ - p['vca']) - p['gk'] * W_ * (V_ - p['vk']) - p['gl'] * (V_ - p['vl'])) / p['c']
    G = p['phi'] * (winf - W_) / tauw
    return F, G, winf


def test_ml_hopf_lyapunov_and_linear_frequency():
    """ML の Hopf の組：I ≈ 93.86 の Hopf は亜臨界（5 章で見た 91.3〜93.86 の双安定と整合）。
    Hopf 点での固有値の虚部から求めた周波数は約 12.7 Hz。上側の Hopf（I ≈ 212.0、約 23.7 Hz）も亜臨界。"""
    F, G, winf = ml_sym(ML_HOPF)
    fF, fW = sp.lambdify((V_, W_, I_), F), sp.lambdify(V_, winf)
    trf = sp.lambdify((V_, W_, I_), sp.Matrix([F, G]).jacobian([V_, W_]).trace())

    def rest(Iv):
        return brentq(lambda v: fF(v, fW(v), Iv), -80, 40)

    def tr_at(Iv):
        v0 = rest(Iv)
        return trf(v0, fW(v0), Iv)

    for (lo, hi), Iexp, fexp in [((80, 100), 93.86, 12.7), ((150, 400), 212.0, 23.7)]:
        IH = brentq(tr_at, lo, hi)
        v0 = rest(IH)
        om, l1 = first_lyapunov([F, G], [V_, W_], [v0, fW(v0)], {I_: IH})
        assert round(IH, 2 if Iexp < 100 else 1) == Iexp
        assert round(om / (2 * math.pi) * 1000, 1) == fexp
        assert l1 > 0


# ---------------- 3 項：興奮性の分類と PRC ----------------


def _ml_rhs(pp):
    p = {**ML_BASE, **pp}
    minf = lambda v: 0.5 * (1 + np.tanh((v - p['v1']) / p['v2']))  # noqa: E731
    winf = lambda v: 0.5 * (1 + np.tanh((v - p['v3']) / p['v4']))  # noqa: E731
    tauw = lambda v: 1 / np.cosh((v - p['v3']) / (2 * p['v4']))  # noqa: E731

    def rhs(t, y, I):
        v, w = y
        return [(I - p['gca'] * minf(v) * (v - p['vca']) - p['gk'] * w * (v - p['vk']) - p['gl'] * (v - p['vl'])) / p['c'],
                p['phi'] * (winf(v) - w) / tauw(v)]
    return rhs, winf


def _upcross(t, y, I):
    return y[0]


_upcross.direction = 1


def ml_prc(pp, I, dv=0.5, n=20):
    """膜電位が 0 mV を上向きに横切る時刻を位相 0 とし、位相 k/n で膜電位を dv だけ上げたときの位相の前進（周期の割合 / mV）。"""
    rhs, winf = _ml_rhs(pp)
    s = solve_ivp(rhs, [0, 20000], [-20, winf(-20)], args=(I,), events=_upcross, rtol=1e-10, atol=1e-10, max_step=2)
    te, ye = s.t_events[0], s.y_events[0]
    T, y0 = te[-1] - te[-2], ye[-1]
    out = []
    for k in range(n):
        ph = k / n
        y = np.array(y0, dtype=float)
        if ph > 0:
            y = solve_ivp(rhs, [0, ph * T], y0, args=(I,), rtol=1e-10, atol=1e-10, max_step=2).y[:, -1].copy()
        y[0] += dv
        s2 = solve_ivp(rhs, [ph * T, ph * T + 3 * T], y, args=(I,), events=_upcross, rtol=1e-10, atol=1e-10, max_step=2)
        tn = [t for t in s2.t_events[0] if t > ph * T + 1e-6][1]
        out.append((2 * T - tn) / T / dv)
    return T, np.array(out)


def test_prc_type_snic_vs_hopf():
    """SNIC の組（I = 42、約 6.9 Hz）：PRC はほぼ正だけで、最大約 0.066 /mV（位相 0.65）。負の部分は最大値の 3 % 未満。
    Hopf の組（I = 95、約 11.0 Hz）：位相 0.2〜0.65 付近に負の領域があり、最小約 −0.0052 /mV（最大 0.024 の約 2 割）。"""
    T, z = ml_prc(ML_SNIC, 42.0)
    assert round(1000 / T, 1) == 6.9
    assert round(z.max(), 3) == 0.066 and int(np.argmax(z)) == 13
    assert z.min() > -0.03 * z.max()
    T, z = ml_prc(ML_HOPF, 95.0)
    assert round(1000 / T, 1) == 11.0
    assert round(z.min(), 4) == -0.0052 and round(z.max(), 3) == 0.024
    neg = np.nonzero(z < -0.0005)[0] / 20
    assert neg.min() <= 0.2 and neg.max() >= 0.6
    assert 0.15 < -z.min() / z.max() < 0.25


def test_theta_neuron_prc_nonnegative():
    """θ ニューロンの位相応答（入力 I の小さな増加に対する感度）は ∝ 1 + cos θ で、負にならない。"""
    th = sp.symbols('theta')
    sens = sp.diff((1 - sp.cos(th)) + (1 + sp.cos(th)) * sp.Symbol('I'), sp.Symbol('I'))
    assert sp.simplify(sens - (1 + sp.cos(th))) == 0
    xs = np.linspace(-np.pi, np.pi, 1001)
    assert (1 + np.cos(xs)).min() >= 0
