"""神経解剖・生理 7 章「運動系と運動制御の経路」の講義の主張の検算。"""
import math

import numpy as np


# ---------------- 1 項：一次運動野 ----------------


def population_vector(theta, pref, b=20.0, m=15.0, subtract=True):
    """余弦の同調 r = b + m cos(θ − θpref) をもつニューロン群の集団ベクトルの向き。"""
    r = b + m * np.cos(theta - pref)
    w = r - b if subtract else r
    return math.atan2((w * np.sin(pref)).sum(), (w * np.cos(pref)).sum())


def angdiff_deg(a, b):
    return abs(math.degrees((a - b + math.pi) % (2 * math.pi) - math.pi))


def test_population_vector_uniform():
    """好みの方向が 8 方向に等間隔なら、集団ベクトルは運動の方向を正確に表す（30°、100°、237°）。"""
    pref = np.arange(8) * 2 * np.pi / 8
    for deg in (30, 100, 237):
        t = math.radians(deg)
        assert angdiff_deg(population_vector(t, pref), t) < 1e-9


def test_population_vector_random_and_baseline():
    """好みの方向がランダムな 50 個（seed 0）では、36 方向での誤差は最大 2.5°、平均 1.6°。
    基礎の発火率 20 を引かずに足すと、好みの方向の偏りが効いて最大誤差は 21.4° になる。"""
    pref = np.random.default_rng(0).uniform(0, 2 * np.pi, 50)
    ts = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    e = [angdiff_deg(population_vector(t, pref), t) for t in ts]
    e2 = [angdiff_deg(population_vector(t, pref, subtract=False), t) for t in ts]
    assert round(max(e), 1) == 2.5 and round(float(np.mean(e)), 1) == 1.6
    assert round(max(e2), 1) == 21.4


# ---------------- 2 項：皮質脊髄路と運動単位 ----------------


def test_central_motor_conduction_time():
    """末梢の伝導時間を F 波法で (F + M − 1)/2 = (27.5 + 3.5 − 1)/2 = 15.0 ms とすると、MEP 潜時 20.0 ms から中枢運動伝導時間は 5.0 ms。"""
    peripheral = (27.5 + 3.5 - 1) / 2
    assert peripheral == 15.0 and 20.0 - peripheral == 5.0


def test_size_principle():
    """運動単位 100 個の張力が 1 から 100 まで指数的に並び、小さい順に動員されるとき：
    最大の半分の力を出すのに 86 個が要る。1 個加えたときの力の増分の割合は 10 個目で 12.8 %、50 個目で 5.3 %、最後で 4.8 %。"""
    n = 100
    p = np.exp(np.log(100) * np.arange(n) / (n - 1))
    c = np.cumsum(p)
    assert int(np.searchsorted(c, c[-1] / 2)) + 1 == 86
    inc = p[1:] / c[:-1]
    assert (round(inc[9] * 100, 1), round(inc[49] * 100, 1), round(inc[-1] * 100, 1)) == (12.8, 5.3, 4.8)


# ---------------- 3 項：小脳と基底核の役割 ----------------


def test_single_rate_adaptation():
    """誤差に比例して修正する x ← x + η(p − x) では、誤差は (1 − η)ⁿ 倍。η = 0.2 で 10 試行後に 0.107、10 % 未満になるのは 11 試行目。"""
    assert round(0.8 ** 10, 3) == 0.107
    assert math.ceil(math.log(0.1) / math.log(0.8)) == 11


def test_two_state_spontaneous_recovery():
    """速い過程（A = 0.59、B = 0.21）と遅い過程（A = 0.992、B = 0.02）の 2 状態モデル。
    摂動 +1 に 200 試行適応すると出力 0.745（速 0.131、遅 0.614）。摂動 −1 で 4 試行後に出力は 0 以下（速 −0.506、遅 0.493）。
    その後、誤差を 0 に固定すると、出力は 8 試行後に 0.455 まで戻る（自発的回復）。"""
    af, bf, as_, bs = 0.59, 0.21, 0.992, 0.02
    xf = xs = 0.0

    def step(p, clamp=False):
        nonlocal xf, xs
        x = xf + xs
        e = 0.0 if clamp else p - x
        xf, xs = af * xf + bf * e, as_ * xs + bs * e
        return x

    for _ in range(200):
        step(1.0)
    assert (round(xf + xs, 3), round(xf, 3), round(xs, 3)) == (0.745, 0.131, 0.614)
    n = 0
    while xf + xs > 0:
        step(-1.0)
        n += 1
    assert n == 4 and (round(xf, 3), round(xs, 3)) == (-0.506, 0.493)
    outs = [step(0.0, clamp=True) for _ in range(30)]
    assert round(max(outs), 3) == 0.455 and int(np.argmax(outs)) == 8
