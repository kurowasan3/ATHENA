"""信号処理 1 章「信号とシステム」の講義の主張の検算。"""
import math

import numpy as np
import sympy as sp

RNG = np.random.default_rng(0)


def _shift(x, k):
    """離散信号を k だけ遅らせる（前を 0 で埋める）。"""
    return np.concatenate([np.zeros(k), x[:len(x) - k]])


SYSTEMS = {
    'gain': lambda x: 2 * x,
    'square': lambda x: x**2,
    'offset': lambda x: x + 1,
    'ramp_gain': lambda x: np.arange(len(x)) * x,
    'moving_avg': lambda x: np.convolve(x, np.ones(3) / 3)[:len(x)],
    'diff': lambda x: x - _shift(x, 1),
}


def is_linear(S, trials=20):
    for _ in range(trials):
        x1, x2 = RNG.normal(size=32), RNG.normal(size=32)
        a, b = RNG.normal(size=2)
        if not np.allclose(S(a * x1 + b * x2), a * S(x1) + b * S(x2)):
            return False
    return True


def is_time_invariant(S, trials=20):
    for _ in range(trials):
        x = np.concatenate([RNG.normal(size=20), np.zeros(12)])
        k = int(RNG.integers(1, 8))
        # 遅らせて空いた先頭の k 点は比較しない（そこに何を詰めるかは約束の問題）
        if not np.allclose(S(_shift(x, k))[k:], _shift(S(x), k)[k:]):
            return False
    return True


# ---------------- 1 項：LTI システム ----------------


def test_lti_classification():
    """2x[n]・3 点移動平均・差分は線形かつ時不変。x² は非線形。x + 1 は非線形（0 を 0 に写さない）。n·x[n] は線形だが時変。"""
    expect = {'gain': (True, True), 'square': (False, True), 'offset': (False, True),
              'ramp_gain': (True, False), 'moving_avg': (True, True), 'diff': (True, True)}
    for name, (lin, ti) in expect.items():
        assert is_linear(SYSTEMS[name]) == lin, name
        assert is_time_invariant(SYSTEMS[name]) == ti, name


def test_offset_fails_zero_test():
    """線形なら S(0) = 0。y = x + 1 は S(0) = 1 なので線形でない。"""
    assert np.all(SYSTEMS['offset'](np.zeros(5)) == 1)


# ---------------- 2 項：畳み込み ----------------


def test_discrete_convolution_examples():
    """x = [1, 2, 3, 4]、h = [1, 2, 1]/4 の畳み込みは [0.25, 1, 2, 3, 2.75, 1]。長さは 4 + 3 − 1 = 6。
    [1, 1, 1] どうしは [1, 2, 3, 2, 1]。"""
    y = np.convolve([1, 2, 3, 4], np.array([1, 2, 1]) / 4)
    assert np.allclose(y, [0.25, 1, 2, 3, 2.75, 1]) and len(y) == 6
    assert list(np.convolve([1, 1, 1], [1, 1, 1])) == [1, 2, 3, 2, 1]


def test_convolution_by_definition_matches_numpy():
    """定義 y[n] = Σ_k x[k] h[n − k] をそのまま計算した結果は np.convolve と一致し、交換則・結合則・分配則を満たす。"""
    x, h, g = RNG.normal(size=7), RNG.normal(size=4), RNG.normal(size=5)
    y = np.zeros(len(x) + len(h) - 1)
    for n in range(len(y)):
        for k in range(len(x)):
            if 0 <= n - k < len(h):
                y[n] += x[k] * h[n - k]
    assert np.allclose(y, np.convolve(x, h))
    assert np.allclose(np.convolve(x, h), np.convolve(h, x))
    assert np.allclose(np.convolve(np.convolve(x, h), g), np.convolve(x, np.convolve(h, g)))
    h2 = RNG.normal(size=4)
    assert np.allclose(np.convolve(x, h + h2), np.convolve(x, h) + np.convolve(x, h2))


def test_lti_output_equals_convolution_with_impulse_response():
    """LTI システムの出力は、インパルス応答との畳み込みに等しい（3 点移動平均で確認）。"""
    S = SYSTEMS['moving_avg']
    delta = np.zeros(32)
    delta[0] = 1
    h = S(delta)
    x = RNG.normal(size=32)
    assert np.allclose(S(x), np.convolve(x, h)[:32])


def test_continuous_convolution_examples():
    """幅 1 の矩形どうしの畳み込みは三角形（頂点 1、t = 1）。e^{−t/τ}u(t) とステップ u(t) の畳み込みは τ(1 − e^{−t/τ})。"""
    t, s, tau = sp.symbols('t s tau', positive=True)
    tri_left = sp.integrate(1, (s, 0, t))  # 0 ≤ t ≤ 1
    tri_right = sp.integrate(1, (s, t - 1, 1))  # 1 ≤ t ≤ 2
    assert tri_left.subs(t, 1) == 1 and sp.simplify(tri_right - (2 - t)) == 0
    y = sp.integrate(sp.exp(-s / tau), (s, 0, t))
    assert sp.simplify(y - tau * (1 - sp.exp(-t / tau))) == 0


# ---------------- 3 項：インパルス応答と周波数応答 ----------------


def test_rc_impulse_and_step_response():
    """τ dV/dt = −V + R I（受動膜）のインパルス応答 h(t) = (R/τ) e^{−t/τ}u(t)。ステップ応答は R I(1 − e^{−t/τ})。
    τ = 10 ms、R = 10 MΩ、I = 0.1 nA なら最終値 1 mV、10 ms で 0.632 mV。"""
    t, tau, R, I = sp.symbols('t tau R I', positive=True)
    h = R / tau * sp.exp(-t / tau)
    s_ = sp.symbols('s', positive=True)
    step = sp.integrate(h.subs(t, s_) * I, (s_, 0, t))
    assert sp.simplify(step - R * I * (1 - sp.exp(-t / tau))) == 0
    V = sp.Function('V')
    assert sp.simplify(tau * sp.diff(step, t) + step - R * I) == 0
    val = float(step.subs({R: 10, I: 0.1, tau: 10, t: 10}))
    assert round(val, 3) == 0.632
    del V


def test_bibo_stability_geometric():
    """h[n] = aⁿ u[n] は |a| < 1 で安定、Σ|h| = 1/(1 − |a|)：a = 0.5 で 2、±0.9 で 10。|a| ≥ 1 では和が発散。"""
    for a, total in [(0.5, 2.0), (0.9, 10.0), (-0.9, 10.0)]:
        assert math.isclose(sum(abs(a) ** n for n in range(2000)), total, rel_tol=1e-9)
    assert sum(1.0**n for n in range(1000)) == 1000


def test_rc_frequency_response():
    """e^{iωt} を入れると H(ω) = 1/(1 + iωτ) 倍される（R = 1 として）。τ = 10 ms：遮断周波数 1/(2πτ) = 15.9 Hz で |H| = 0.707、位相 −45°。
    1 Hz で 0.998（−3.6°）、10 Hz で 0.847（−32.1°）、50 Hz で 0.303（−72.3°）、100 Hz で 0.157（−81.0°）。"""
    t, w, tau = sp.symbols('t omega tau', positive=True)
    y = sp.exp(sp.I * w * t) / (1 + sp.I * w * tau)
    assert sp.simplify(tau * sp.diff(y, t) + y - sp.exp(sp.I * w * t)) == 0
    tau_s = 0.010
    assert round(1 / (2 * math.pi * tau_s), 1) == 15.9
    for f, mag, ph in [(1, 0.998, -3.6), (10, 0.847, -32.1), (50, 0.303, -72.3), (100, 0.157, -81.0)]:
        H = 1 / complex(1, 2 * math.pi * f * tau_s)
        assert round(abs(H), 3) == mag and round(math.degrees(math.atan2(H.imag, H.real)), 1) == ph
    Hc = 1 / complex(1, 1)
    assert round(abs(Hc), 3) == 0.707 and round(math.degrees(math.atan2(Hc.imag, Hc.real))) == -45
