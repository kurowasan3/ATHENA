"""電子工学 6 章「低消費電力設計」の講義の主張の検算。"""
import math

import sympy as sp

K, Q, T = 1.380649e-23, 1.602176634e-19, 300
UT = K * T / Q
N = 1.5


def _gm_over_id(ic):
    """EKV モデルの補間式 g_m/I_D = (1/(nU_T))·2/(1 + √(1 + 4IC))。"""
    return 1 / (N * UT) * 2 / (1 + math.sqrt(1 + 4 * ic))


# ---------------- 1 項：弱反転領域 ----------------


def test_inversion_coefficient():
    """反転係数 IC = 0.01・0.1・1・10・100 で g_m/I_D は 25.5・23.6・15.9・6.97・2.45 V⁻¹（弱反転の上限 1/(nU_T) の 0.99・0.92・0.62・0.27・0.095 倍）。"""
    got = [(round(_gm_over_id(ic), 2), round(_gm_over_id(ic) * N * UT, 3)) for ic in (0.01, 0.1, 1, 10, 100)]
    assert got == [(25.53, 0.99), (23.62, 0.916), (15.94, 0.618), (6.97, 0.27), (2.45, 0.095)]


def test_interpolation_limits():
    """補間式は IC → 0 で 1/(nU_T)（弱反転）、IC → ∞ で 1/(nU_T√IC)（強反転の 2 乗則に対応）。"""
    ic = sp.symbols('IC', positive=True)
    f = 2 / (1 + sp.sqrt(1 + 4 * ic))
    assert sp.limit(f, ic, 0) == 1
    assert sp.limit(f * sp.sqrt(ic), ic, sp.oo) == 1


def test_speed_needs_little_current():
    """負荷 1 pF で帯域 10 kHz（g_m = 2π·10 kHz·1 pF = 62.8 nS）に必要な電流は、弱反転で g_m·nU_T = 2.4 nA。"""
    gm = 2 * math.pi * 10e3 * 1e-12
    assert round(gm * 1e9, 1) == 62.8 and round(gm * N * UT * 1e9, 1) == 2.4


# ---------------- 2 項：電力と雑音のトレードオフ ----------------


def _current_for_noise(v, nef=2.2, bw=10e3):
    return nef**2 * math.pi * UT * 4 * K * T * bw / (2 * v * v)


def test_current_for_noise_target():
    """NEF の定義を逆に解くと I = NEF²·πU_T·4kT·BW/(2v²)。NEF 2.2、帯域 10 kHz で、入力換算雑音 1・2・3・4 µV に 32.6・8.14・3.62・2.04 µA。
    1.0 V の電源なら同じ数の µW、1000 チャネルなら 32.6・8.14・3.62・2.04 mW。"""
    got = [round(_current_for_noise(v) * 1e6, 2) for v in (1e-6, 2e-6, 3e-6, 4e-6)]
    assert got == [32.56, 8.14, 3.62, 2.04]


def test_diminishing_returns_with_electrode_noise():
    """電極の熱雑音 2.66 µV（神経工学 2 章）と増幅器の雑音を 2 乗和すると、増幅器 1・2・3・4 µV で全体 2.84・3.33・4.01・4.80 µV。
    増幅器を 2 µV から 1 µV にすると電力は 4 倍になるが、全体の雑音は 15 % しか下がらない。"""
    tot = [round(math.hypot(2.66, a), 2) for a in (1, 2, 3, 4)]
    assert tot == [2.84, 3.33, 4.01, 4.8]
    assert round(_current_for_noise(1e-6) / _current_for_noise(2e-6)) == 4
    assert round((1 - 2.84 / 3.33) * 100) == 15


def test_pef():
    """電力効率係数 PEF = NEF²·V_DD。NEF 2.2、V_DD 1.0 V で 4.84、0.5 V なら 2.42。"""
    assert (round(2.2**2 * 1.0, 2), round(2.2**2 * 0.5, 2)) == (4.84, 2.42)
