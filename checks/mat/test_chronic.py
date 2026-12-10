"""材料 7 章「長期埋植の課題」の講義の主張の検算。"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ml'))
from test_neuraldecode import LAGS, _lag, _r2, _reach  # noqa: E402


# ---------------- 1 項：信号品質の経時劣化 ----------------


def test_yield_decay_fit():
    """96 チャネルのうち細胞の信号が取れるチャネルの割合が 0.8·e^{−t/36}（t は月）で減るとし、3 か月ごとの観測（二項分布の揺らぎ）に
    対数の直線を当てはめると、時定数 35.7 か月、初期値 0.796、半減期 24.7 か月（真値 36・0.8・25.0）。"""
    rng = np.random.default_rng(1)
    m = np.arange(0, 61, 3)
    obs = np.clip(rng.binomial(96, 0.8 * np.exp(-m / 36)) / 96, 1e-3, 1)
    b = np.polyfit(m, np.log(obs), 1)
    assert (round(-1 / b[0], 1), round(float(np.exp(b[1])), 3), round(-math.log(2) / b[0], 1)) == (35.7, 0.796, 24.7)
    assert round(36 * math.log(2), 1) == 25.0


def test_snr_with_scar():
    """背景雑音が一定で、瘢痕が細胞を 20 µm から 70 µm に遠ざけると、信号対雑音比も 1/3.5。100 µV・雑音 10 µV（SNR 10）なら 2.9。"""
    assert round(10 * 20 / 70, 1) == 2.9


# ---------------- 2 項：長期安定性の研究動向 ----------------


def test_decoder_with_fewer_channels():
    """ml 11 章の運動のシミュレーション（40 ニューロン）で、使えるニューロンを 40・30・20・10・5 個に減らしてウィーナーフィルタを学習し直すと、
    速度の R² は 0.813・0.780・0.730・0.616・0.422。半分になっても 0.73 を保つが、1/4 以下で急に下がる。"""
    v, s, _ = _reach(6000, 0)
    vt, st, _ = _reach(3000, 1)
    perm = np.random.default_rng(0).permutation(40)
    got = []
    for n in (40, 30, 20, 10, 5):
        idx = perm[:n]
        W = np.linalg.lstsq(_lag(s[:, idx]), v[LAGS - 1:], rcond=None)[0]
        got.append(round(_r2(_lag(st[:, idx]) @ W, vt[LAGS - 1:]), 3))
    assert got == [0.813, 0.78, 0.73, 0.616, 0.422]
