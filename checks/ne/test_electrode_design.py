"""神経工学 3 章「電極設計」の講義の主張の検算。"""
import math

import sympy as sp
from scipy.integrate import quad

SIG, I = 0.3, 10e-9
K, T = 1.380649e-23, 310


def _point(d):
    return I / (4 * math.pi * SIG * d)


def _disk_avg(a, d):
    """半径 a の円板の上で、軸上の距離 d にある点電流源の電位を平均したもの。"""
    return I / (4 * math.pi * SIG) * (2 / a**2) * (math.sqrt(a * a + d * d) - d)


def _noise(a):
    Rs = 1 / (4 * SIG * a)
    C = 20e-6 * math.pi * (a * 100) ** 2
    Rct = 1e9 * (10e-6 / a) ** 2
    Z = lambda f: Rs + 1 / (1 / Rct + 1j * 2 * math.pi * f * C)
    return math.sqrt(quad(lambda f: 4 * K * T * Z(f).real, 300, 5000, limit=200)[0])


# ---------------- 1 項：電極の幾何形状 ----------------


def test_disk_average_formula():
    """円板（半径 a）上の 1/√(r² + d²) の面積平均は (2/a²)(√(a² + d²) − d)（記号計算）。"""
    r, a, d = sp.symbols('r a d', positive=True)
    avg = sp.integrate(2 * sp.pi * r / sp.sqrt(r**2 + d**2), (r, 0, a)) / (sp.pi * a**2)
    assert sp.simplify(avg - 2 / a**2 * (sp.sqrt(a**2 + d**2) - d)) == 0


def test_site_size_averaging():
    """10 nA の電流源から 20 µm（点電極で 133 µV）の距離で、記録点の半径 5・10・25・50 µm の平均の電位は点電極の 0.985・0.944・0.769・0.542 倍。
    50 µm の距離（53 µV）では 0.998・0.990・0.944・0.828 倍。"""
    assert round(_point(20e-6) * 1e6) == 133 and round(_point(50e-6) * 1e6) == 53
    assert [round(_disk_avg(a, 20e-6) / _point(20e-6), 3) for a in (5e-6, 10e-6, 25e-6, 50e-6)] == [0.985, 0.944, 0.769, 0.542]
    assert [round(_disk_avg(a, 50e-6) / _point(50e-6), 3) for a in (5e-6, 10e-6, 25e-6, 50e-6)] == [0.998, 0.99, 0.944, 0.828]


def test_thermal_snr_vs_site_size():
    """2 章の等価回路（容量は面積に比例、R_s ∝ 1/a、R_ct ∝ 1/a²）で、300〜5000 Hz の熱雑音は半径 2.5・5・10・25・50 µm で
    5.69・3.85・2.66・1.65・1.16 µV rms。20 µm の距離の細胞の信号との比は 23・34・47・62・62。熱雑音だけなら、大きな記録点が不利にはならない。"""
    got = [round(_noise(a) * 1e6, 2) for a in (2.5e-6, 5e-6, 10e-6, 25e-6, 50e-6)]
    assert got == [5.69, 3.85, 2.66, 1.65, 1.16]
    snr = [round(_disk_avg(a, 20e-6) / _noise(a)) for a in (2.5e-6, 5e-6, 10e-6, 25e-6, 50e-6)]
    assert snr == [23, 34, 47, 62, 62]


def test_selectivity_near_vs_far():
    """近い細胞（20 µm）と遠い細胞（50 µm）の振幅の比は、点電極で 2.50、半径 50 µm の記録点で 1.63。大きな記録点ほど細胞を見分けにくい。"""
    assert round(_point(20e-6) / _point(50e-6), 2) == 2.5
    assert round(_disk_avg(50e-6, 20e-6) / _disk_avg(50e-6, 50e-6), 2) == 1.63


# ---------------- 2 項：多チャネル電極 ----------------


def test_trace_width_budget():
    """配線の幅と間隔がともに w のとき、N 本の配線に必要な幅は 2Nw。w = 1 µm で 16・64・256 本なら 32・128・512 µm、w = 2 µm なら 64・256・1024 µm。"""
    assert [2 * N * 1 for N in (16, 64, 256)] == [32, 128, 512]
    assert [2 * N * 2 for N in (16, 64, 256)] == [64, 256, 1024]


def test_spatial_sampling_of_footprint():
    """深さ方向に 20 µm 間隔で並んだ記録点のうち、細胞（記録点の列から 20 µm 離れ、10 nA）の電位が 50 µV を超える点は、
    点電極として 5 個（列の方向に ±40 µm 以内）。間隔 50 µm なら細胞の位置により 1〜2 個。（30 µV を基準にすると 9 個と 3〜4 個。）"""
    pot = lambda z: _point(math.hypot(20e-6, z)) * 1e6
    cnt = lambda sp_, off, th: sum(pot(k * sp_ + off) > th for k in range(-10, 11))
    assert cnt(20e-6, 0, 50) == 5
    assert [cnt(50e-6, off, 50) for off in (0, 25e-6)] == [1, 2]
    assert cnt(20e-6, 0, 30) == 9 and [cnt(50e-6, off, 30) for off in (0, 25e-6)] == [3, 4]


# ---------------- 3 項：柔軟電極 ----------------


def test_bending_stiffness():
    """曲げ剛性 EI = E w t³/12。シリコン（170 GPa）とポリイミド（2.5 GPa）のヤング率の比は 68。厚さ 15 µm のシリコンと 5 µm のポリイミド（幅 100 µm）では 1836 倍。"""
    EI = lambda E, w, t: E * w * t**3 / 12
    assert 170 / 2.5 == 68
    assert round(EI(170e9, 100e-6, 15e-6) / EI(2.5e9, 100e-6, 5e-6)) == 1836


def test_euler_buckling():
    """片端固定・他端自由の柱の座屈荷重 π²EI/(4L²)。長さ 2 mm、幅 100 µm で、シリコン 15 µm は 2.95 mN、ポリイミド 10 µm は 0.0129 mN、5 µm は 0.0016 mN。"""
    EI = lambda E, t: E * 100e-6 * t**3 / 12
    P = lambda E, t: math.pi**2 * EI(E, t) / (4 * (2e-3) ** 2) * 1e3
    assert (round(P(170e9, 15e-6), 2), round(P(2.5e9, 10e-6), 4), round(P(2.5e9, 5e-6), 4)) == (2.95, 0.0129, 0.0016)
