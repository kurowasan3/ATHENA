"""神経内科学 6 章「脊髄損傷」の講義の主張の検算（数値は説明のための例）。"""
import numpy as np


# ---------------- 1 項：損傷レベルと機能障害 ----------------


def test_isncsci_score_ranges():
    """運動：左右 10 の鍵の筋（C5〜T1、L2〜S1）を 0〜5 で評価して満点 100（上肢 50、下肢 50）。
    感覚：左右 28 の皮膚分節（C2〜S4-5）を触覚・痛覚それぞれ 0〜2 で、各 112 点。"""
    upper, lower = ["C5", "C6", "C7", "C8", "T1"], ["L2", "L3", "L4", "L5", "S1"]
    assert len(upper + lower) * 5 * 2 == 100 and len(upper) * 5 * 2 == 50
    dermatomes = [f"C{i}" for i in range(2, 9)] + [f"T{i}" for i in range(1, 13)] + [f"L{i}" for i in range(1, 6)] + ["S1", "S2", "S3", "S4-5"]
    assert len(dermatomes) == 28 and 28 * 2 * 2 == 112


def test_c6_example_motor_score():
    """左右とも C5 = 5、C6 = 3、それ以下 0 なら、上肢運動スコア (5 + 3) × 2 = 16 / 50、下肢 0。"""
    side = {"C5": 5, "C6": 3, "C7": 0, "C8": 0, "T1": 0}
    assert sum(side.values()) * 2 == 16


# ---------------- 2 項：機能回復 ----------------


def test_moving_average_lag():
    """1 ms 刻みの直線的に増える信号に 100 点の移動平均をかけると、出力は (100 − 1)/2 = 49.5 ms 遅れる。
    これに処理 10 ms・通信 5 ms を足すと 64.5 ms。"""
    dt = 1e-3
    t = np.arange(0, 1, dt)
    x = t.copy()
    n = 100
    y = np.convolve(x, np.ones(n) / n, mode="valid")
    lag = (t[n - 1:] - y).mean()
    assert round(lag * 1e3, 1) == 49.5
    assert round(lag * 1e3 + 10 + 5, 1) == 64.5
