"""神経内科学 3 章「パーキンソン病と運動異常症」の講義の主張の検算（数値は説明のための例）。"""
import math

import numpy as np
from scipy.signal import welch


# ---------------- 1 項：パーキンソン病 ----------------


def test_preclinical_decline():
    """細胞数が年 10 % の率で指数的に減る（N = e^{−0.1t}）なら、半分になるまで ln2/0.1 = 6.9 年。"""
    assert round(math.log(2) / 0.1, 1) == 6.9


def test_short_half_life_fluctuation():
    """血中半減期 1.5 時間の薬を 4 時間ごとに飲むと、次の服用の直前の濃度はピークの 0.157 倍、2 時間ごとなら 0.397 倍。"""
    trough = lambda interval: math.exp(-math.log(2) * interval / 1.5)
    assert round(trough(4), 3) == 0.157 and round(trough(2), 3) == 0.397


# ---------------- 2 項：振戦 ----------------


def synthetic_tremor(f0=5.0, fs=100, dur=10.0, noise=0.5, seed=0):
    t = np.arange(0, dur, 1 / fs)
    rng = np.random.default_rng(seed)
    return np.sin(2 * np.pi * f0 * t) + noise * rng.standard_normal(t.size)


def test_tremor_peak_frequency():
    """5 Hz の正弦波に雑音を加えた 10 秒（100 Hz 標本化）の信号：FFT の分解能 0.1 Hz でピーク 5.0 Hz、
    Welch 法（256 点）の分解能 0.39 Hz でピーク 5.08 Hz。"""
    x = synthetic_tremor()
    fr = np.fft.rfftfreq(x.size, 1 / 100)
    assert math.isclose(fr[1], 0.1) and math.isclose(fr[np.argmax(np.abs(np.fft.rfft(x)))], 5.0)
    f, p = welch(x, fs=100, nperseg=256)
    assert math.isclose(f[1], 0.390625) and round(f[np.argmax(p)], 2) == 5.08


def test_mass_loading():
    """機械的な共振 f = (1/2π)√(k/m) は、質量を 2 倍にすると 1/√2 倍：10 Hz → 7.07 Hz。中枢の振動子による振戦は変わらない。"""
    assert round(10 / math.sqrt(2), 2) == 7.07


# ---------------- 3 項：基底核の病態 ----------------


def test_beta_loop_delay():
    """遅れ τ の負帰還ループ x′ = −K x(t − τ) の振動は周期 4τ（na 5 章）。20 Hz の β 振動には τ = 12.5 ms、そのときの臨界の利得 K = π/(2τ) = 125.7 s⁻¹。"""
    tau = 1 / (4 * 20)
    assert math.isclose(tau, 0.0125)
    assert round(math.pi / (2 * tau), 1) == 125.7


def test_bg_sign_model():
    """線形の符号のモデル：GPi の出力 = 1 + 0.5·(間接路) − 0.5·(直接路)、両経路の活動はドーパミン D に対して 直接路 = D、間接路 = 1 − D とする。
    D = 1 で GPi = 0.5、D = 0.2 で 1.3（抑制の出力が 2.6 倍）。視床 = 1.5 − GPi は 1.0 から 0.2 へ。"""
    gpi = lambda d: 1 + 0.5 * (1 - d) - 0.5 * d
    assert math.isclose(gpi(1), 0.5) and math.isclose(gpi(0.2), 1.3)
    assert math.isclose(gpi(0.2) / gpi(1), 2.6)
    assert math.isclose(1.5 - gpi(1), 1.0) and math.isclose(1.5 - gpi(0.2), 0.2)
