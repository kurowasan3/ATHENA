"""神経工学 1 章「神経信号の記録手法」の講義の主張の検算。"""
import math

import sympy as sp

SIGMA = 0.3  # 脳組織の導電率（S/m）


def _mono(I, r):
    return I / (4 * math.pi * SIGMA * r)


def test_point_source_potential():
    """一様な導体（σ = 0.3 S/m）の中の点電流源の電位 φ = I/(4πσr)。I = 1 nA、r = 50 µm で 5.3 µV。
    I = 10 nA なら r = 20・50・100 µm で 133・53・27 µV。"""
    assert round(_mono(1e-9, 50e-6) * 1e6, 1) == 5.3
    assert [round(_mono(10e-9, r) * 1e6) for r in (20e-6, 50e-6, 100e-6)] == [133, 53, 27]


def test_point_source_solves_laplace():
    """1/r はラプラス方程式を満たす（原点以外）。"""
    x, y, z = sp.symbols('x y z', real=True)
    phi = 1 / sp.sqrt(x**2 + y**2 + z**2)
    assert sp.simplify(sum(sp.diff(phi, v, 2) for v in (x, y, z))) == 0


def test_dipole_decay():
    """±10 nA を 200 µm 離した双極子の軸上の電位は、r = 0.5・1・2・4 mm で 2.21・0.536・0.133・0.033 µV（距離 2 倍で約 1/4）。
    単極子（0.5 mm で 5.31 µV）との比は 0.42・0.20・0.10・0.05 と距離に反比例して小さくなる。"""
    I, d = 10e-9, 200e-6
    dip = lambda r: I / (4 * math.pi * SIGMA) * (1 / (r - d / 2) - 1 / (r + d / 2))
    rs = (0.5e-3, 1e-3, 2e-3, 4e-3)
    assert [round(dip(r) * 1e6, 3) for r in rs] == [2.21, 0.536, 0.133, 0.033]
    assert round(_mono(I, 0.5e-3) * 1e6, 2) == 5.31
    assert [round(dip(r) / _mono(I, r), 2) for r in rs] == [0.42, 0.2, 0.1, 0.05]


def test_dipole_footprint_width():
    """深さ h の放射状の双極子が真上の面につくる電位 ∝ h/(r² + h²)^{3/2} の半値全幅は 2h√(2^{2/3} − 1) = 1.533h。
    h = 1.5 mm（ECoG の目安）で 2.3 mm、h = 15 mm（頭皮上の EEG の目安、頭蓋による広がりを除く）で 23 mm。振幅は h² に反比例し 100 倍違う。"""
    r, h = sp.symbols('r h', positive=True)
    prof = h / (r**2 + h**2) ** sp.Rational(3, 2)
    peak = prof.subs(r, 0)
    sol = sp.solve(sp.Eq(prof, peak / 2), r)
    assert len(sol) == 1
    width = sp.simplify(2 * sol[0] / h)
    assert abs(float(width) - 2 * math.sqrt(2 ** (2 / 3) - 1)) < 1e-12
    assert round(float(width), 3) == 1.533
    assert (round(1.533 * 1.5, 1), round(1.533 * 15)) == (2.3, 23)
    assert (15 / 1.5) ** 2 == 100


def test_data_rates():
    """データ量：微小電極 96 チャネル × 30 kHz × 16 bit = 46.08 Mbit/s、EEG 64 チャネル × 500 Hz × 24 bit = 0.768 Mbit/s、
    1024 チャネル × 30 kHz × 10 bit = 307.2 Mbit/s。"""
    assert 96 * 30000 * 16 / 1e6 == 46.08
    assert 64 * 500 * 24 / 1e6 == 0.768
    assert 1024 * 30000 * 10 / 1e6 == 307.2

