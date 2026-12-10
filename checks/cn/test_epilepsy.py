"""神経内科学 5 章「てんかん」の講義の主張の検算（数値は説明のための例）。"""
import math

import numpy as np
from scipy.signal import butter, filtfilt


# ---------------- 1 項：発作の分類 ----------------


def test_poisson_month_variability():
    """月平均 4 回の発作がポアソン過程なら、発作のない月の確率は e⁻⁴ = 0.018、2 回以下（半分以下）の月は 13e⁻⁴ = 0.238。"""
    assert round(math.exp(-4), 3) == 0.018
    assert round(math.exp(-4) * (1 + 4 + 8), 3) == 0.238


# ---------------- 2 項：脳波 ----------------

FS = 256


def spike_wave(t):
    """3 Hz の棘徐波の模型：周期の最初の 8 % で −150 µV の棘、残りで +60 µV の徐波。"""
    ph = (t * 3) % 1
    return np.where(ph < 0.08, -150 * np.sin(np.pi * ph / 0.08), 60 * np.sin(np.pi * (ph - 0.08) / 0.92))


def background(t, seed=0):
    b, a = butter(4, 30 / (FS / 2))
    x = filtfilt(b, a, np.random.default_rng(seed).standard_normal(t.size))
    return 10 * x / x.std()


def line_length(x, dur):
    return np.abs(np.diff(x)).sum() / dur


def test_line_length():
    """棘徐波 1 周期の変動の総和は 300 + 120 = 420 µV、3 Hz で 1260 µV/s（数値では 4 秒で 1251.7、差 1 % 未満）。
    30 Hz 以下に帯域制限した 10 µV の背景の線長は 802 µV/s、棘徐波を加えると 1655 µV/s（2.06 倍）。"""
    t = np.arange(0, 4, 1 / FS)
    assert (300 + 120) * 3 == 1260
    sw = line_length(spike_wave(t), 4)
    assert round(sw, 1) == 1251.7 and abs(sw / 1260 - 1) < 0.01
    bg = background(t)
    assert round(line_length(bg, 4)) == 802 and round(line_length(bg + spike_wave(t), 4)) == 1655
    assert round(line_length(bg + spike_wave(t), 4) / line_length(bg, 4), 2) == 2.06


def test_false_alarm_rate():
    """1 秒の窓ごとに判定し、発作のない窓での特異度が 0.999 なら、誤検出は 1 時間に 3600 × 0.001 = 3.6 回、1 日で 86.4 回。"""
    assert math.isclose(3600 * (1 - 0.999), 3.6) and math.isclose(24 * 3600 * (1 - 0.999), 86.4)


# ---------------- 3 項：外科治療 ----------------


def test_seeg_sampling_fraction():
    """半径 5 mm の球を 1 つの接点が「見る」範囲とすると、100 接点で 52.4 cm³、脳 1200 cm³ の 4.4 %。"""
    v = 100 * 4 / 3 * math.pi * 0.5 ** 3
    assert round(v, 1) == 52.4 and round(v / 1200 * 100, 1) == 4.4
