"""電子工学・制御工学 9 章「ロボティクス」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp

L1, L2 = 0.3, 0.25


def _fk(q1, q2):
    return L1 * math.cos(q1) + L2 * math.cos(q1 + q2), L1 * math.sin(q1) + L2 * math.sin(q1 + q2)


def _ik(x, y, up=True):
    c = (x * x + y * y - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    s = (1 if up else -1) * math.sqrt(1 - c * c)
    q2 = math.atan2(s, c)
    return math.atan2(y, x) - math.atan2(L2 * s, L1 + L2 * c), q2


def _jac(q1, q2):
    return np.array([[-L1 * math.sin(q1) - L2 * math.sin(q1 + q2), -L2 * math.sin(q1 + q2)],
                     [L1 * math.cos(q1) + L2 * math.cos(q1 + q2), L2 * math.cos(q1 + q2)]])


# ---------------- 1 項：運動学 ----------------


def test_inverse_kinematics_two_solutions():
    """2 リンクの腕（0.30 m・0.25 m）で手先を (0.40, 0.20) m に置く関節角は 2 通り：(−5.46°, 71.54°) と (58.59°, −71.54°)。どちらも順運動学で (0.40, 0.20) に戻る。
    届く範囲は半径 0.05〜0.55 m の円環。"""
    sols = [_ik(0.4, 0.2, up) for up in (True, False)]
    assert [tuple(round(math.degrees(v), 2) for v in q) for q in sols] == [(-5.46, 71.54), (58.59, -71.54)]
    for q in sols:
        assert np.allclose(_fk(*q), (0.4, 0.2))
    assert (round(L1 + L2, 2), round(L1 - L2, 2)) == (0.55, 0.05)


def test_jacobian_determinant():
    """ヤコビ行列の行列式は l₁l₂ sin q₂（記号計算）。q₂ = 0（腕が伸びきる）で特異。"""
    q1, q2, l1, l2 = sp.symbols('q1 q2 l1 l2', real=True)
    x = l1 * sp.cos(q1) + l2 * sp.cos(q1 + q2)
    y = l1 * sp.sin(q1) + l2 * sp.sin(q1 + q2)
    J = sp.Matrix([[sp.diff(x, q1), sp.diff(x, q2)], [sp.diff(y, q1), sp.diff(y, q2)]])
    assert sp.simplify(J.det() - l1 * l2 * sp.sin(q2)) == 0


def test_singularity_blows_up_joint_speed():
    """q₁ = 0.3 rad で、手先を x 方向に 1 m/s で動かすのに要る関節速度の大きさは、q₂ = 90°・10°・1° で 3.0・42.6・440 rad/s。条件数は 2.46・27.8・279。"""
    got = []
    for d in (90, 10, 1):
        Jm = _jac(0.3, math.radians(d))
        got.append((float('%.3g' % np.linalg.norm(np.linalg.solve(Jm, [1, 0]))), float('%.3g' % np.linalg.cond(Jm))))
    assert got == [(3.0, 2.46), (42.6, 27.8), (440.0, 279.0)]


# ---------------- 2 項：軌道生成 ----------------


def test_minimum_jerk_profile():
    """最小躍度の軌道 x(τ) = 10τ³ − 15τ⁴ + 6τ⁵：両端で位置 0・1、速度と加速度 0。6 階微分が 0（躍度の 2 乗の積分の変分の条件）。
    速度の極値（両端の 0 を除く）は τ = 1/2 で 1.875（平均の速さの 1.875 倍）。躍度の 2 乗の積分は 720。"""
    t = sp.symbols('t')
    x = 10 * t**3 - 15 * t**4 + 6 * t**5
    for k, (a, b) in enumerate(((0, 1), (0, 0), (0, 0))):
        d = sp.diff(x, t, k)
        assert (d.subs(t, 0), d.subs(t, 1)) == (a, b)
    assert sp.diff(x, t, 6) == 0
    v = sp.diff(x, t)
    assert sp.solve(sp.diff(v, t), t) == [0, sp.Rational(1, 2), 1] and v.subs(t, sp.Rational(1, 2)) == sp.Rational(15, 8)
    assert sp.integrate(sp.diff(x, t, 3) ** 2, (t, 0, 1)) == 720


def test_straight_line_in_joint_space_is_curved():
    """(0.40, 0.20) から (0.20, 0.40) へ、関節角を直線的に補間すると、手先の経路は直線から最大 2.3 cm 外れる。"""
    qa, qb = np.array(_ik(0.4, 0.2)), np.array(_ik(0.2, 0.4))
    pa, pb = np.array([0.4, 0.2]), np.array([0.2, 0.4])
    d = pb - pa
    nrm = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    dev = max(abs(np.dot(np.array(_fk(*(qa + s * (qb - qa)))) - pa, nrm)) for s in np.linspace(0, 1, 201))
    assert round(dev * 100, 1) == 2.3


# ---------------- 3 項：力制御 ----------------


def _impedance(Bd, Kd=200.0, Kw=1e4, m=1.0, xd=0.01, T=2.0, dt=1e-5):
    x, v = -0.05, 0.0
    n = int(T / dt)
    Fmax, changes, inc = 0.0, 0, False
    for _ in range(n):
        fw = -Kw * x if x > 0 else 0.0
        v += (Kd * (xd - x) - Bd * v + fw) / m * dt
        x += v * dt
        Fmax = max(Fmax, -fw)
        if (x > 0) != inc:
            changes, inc = changes + 1, x > 0
    return Fmax, -fw, changes


def test_impedance_contact():
    """インピーダンス制御（剛性 200 N/m、目標は壁の 1 cm 奥、質量 1 kg）で、剛性 10⁴ N/m の壁に 5 cm 手前から近づく。
    定常の接触力は 200·10⁴/(200 + 10⁴) × 0.01 = 1.96 N。粘性 28.3 N·s/m（自由空間で臨界減衰）では最大 10.4 N で、壁で 1 度跳ね返る（接触の出入り 3 回）。
    粘性 100 では最大 2.58 N で、跳ね返らない。"""
    assert round(200 * 1e4 / (200 + 1e4) * 0.01, 2) == 1.96
    a = _impedance(2 * math.sqrt(200))
    b = _impedance(100.0)
    assert (round(a[0], 1), round(a[1], 2), a[2]) == (10.4, 1.96, 3)
    assert (round(b[0], 2), round(b[1], 2), b[2]) == (2.58, 1.96, 1)


def test_contact_numbers():
    """定常で壁にめり込む深さは 1.96 N / 10⁴ N/m = 0.196 mm。臨界減衰のときの最大の力 10.4 N は定常の 5.3 倍。"""
    assert round(1.96 / 1e4 * 1e3, 3) == 0.196 and round(10.4 / 1.96, 1) == 5.3
