"""脳神経外科学 8 章「脳神経外科手術と機能的脳神経外科」の講義の主張の検算（数値は説明のための例）。"""
import math


# ---------------- 1 項：開頭手術 ----------------


def test_decompression_cap_volume():
    """12 × 15 cm の骨を外し、脳が高さ 1.5 cm の球冠として膨らめるとする。底面の等価な半径 √(180/π) = 7.57 cm、
    球冠の体積 πh(3a² + h²)/6 = 136.8 mL。"""
    a = math.sqrt(12 * 15 / math.pi)
    h = 1.5
    v = math.pi * h * (3 * a * a + h * h) / 6
    assert round(a, 2) == 7.57 and round(v, 1) == 136.8


# ---------------- 2 項：定位脳手術 ----------------


def test_angular_error_at_depth():
    """刺入の向きが 1° ずれると、80 mm 先で 1.40 mm、60 mm 先で 1.05 mm 横にずれる。"""
    assert round(80 * math.tan(math.radians(1)), 2) == 1.40
    assert round(60 * math.tan(math.radians(1)), 2) == 1.05


def test_error_budget_rss():
    """独立な誤差（画像 1 mm、位置合わせ 1 mm、機械 0.5 mm）の二乗和の平方根は 1.5 mm。単純な和なら 2.5 mm。"""
    assert math.isclose(math.sqrt(1 + 1 + 0.25), 1.5) and 1 + 1 + 0.5 == 2.5


def test_stereotactic_transform():
    """AC–PC の中点を原点とする座標の点 (12, −2, −4) mm を、z 軸回りに 10° 回転し (100, 95, 110) mm だけ平行移動した装置の座標に直すと
    (112.16, 95.11, 106.00) mm。逆変換で元に戻る。"""
    th = math.radians(10)
    x, y, z = 12, -2, -4
    fx = math.cos(th) * x - math.sin(th) * y + 100
    fy = math.sin(th) * x + math.cos(th) * y + 95
    fz = z + 110
    assert (round(fx, 2), round(fy, 2), round(fz, 2)) == (112.16, 95.11, 106.00)
    bx, by = fx - 100, fy - 95
    rx = math.cos(th) * bx + math.sin(th) * by
    ry = -math.sin(th) * bx + math.cos(th) * by
    assert math.isclose(rx, 12) and math.isclose(ry, -2) and math.isclose(fz - 110, -4)


# ---------------- 3 項：脳深部刺激療法 ----------------


def test_teed_and_battery():
    """電圧 3 V、130 Hz、パルス幅 60 µs、インピーダンス 1 kΩ：TEED = V²·f·pw/R = 70.2 µW。
    変換効率 50 % と回路の 30 µW を加えて 170.4 µW。27000 J（3 V・2.5 Ah）の電池で 5.0 年。"""
    p = 3 ** 2 * 130 * 60e-6 / 1000
    assert round(p * 1e6, 1) == 70.2
    total = 2 * p + 30e-6
    assert round(total * 1e6, 1) == 170.4
    assert math.isclose(3 * 2.5 * 3600, 27000)
    assert round(27000 / total / 3.156e7, 1) == 5.0


def test_activation_volume_scaling():
    """活性化の半径が電流の平方根に比例するとすると、電流 2 倍で半径 √2 倍、体積 2^{1.5} = 2.83 倍。"""
    assert round(2 ** 1.5, 2) == 2.83
