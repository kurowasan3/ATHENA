"""信号処理 8 章「時系列解析」の講義の主張の検算。f_s = 250 Hz。"""
import math

import numpy as np
from scipy import signal, stats

FS = 250
R, F0 = 0.95, 10.0
A1, A2 = 2 * R * math.cos(2 * math.pi * F0 / FS), -R * R


def yule_walker(x, p):
    x = x - x.mean()
    N = len(x)
    rr = np.array([np.dot(x[:N - k], x[k:]) / N for k in range(p + 1)])
    Rm = np.array([[rr[abs(i - j)] for j in range(p)] for i in range(p)])
    a = np.linalg.solve(Rm, rr[1:p + 1])
    return a, rr[0] - a @ rr[1:p + 1]


# ---------------- 1 項：AR モデル ----------------


def test_ar2_coefficients_and_spectrum():
    """極の半径 0.95・角度 2π·10/250 の AR(2)：a₁ = 1.8403、a₂ = −0.9025。
    PSD の山は 9.79 Hz（極の角度の 10 Hz より少し低い）、半値全幅 4.27 Hz（目安 (1 − r)f_s/π = 3.98 Hz）。"""
    assert round(A1, 4) == 1.8403 and A2 == -0.9025
    w = np.linspace(0, math.pi, 200001)
    P = 1 / np.abs(1 - A1 * np.exp(-1j * w) - A2 * np.exp(-2j * w)) ** 2
    assert round(w[np.argmax(P)] * FS / (2 * math.pi), 2) == 9.79
    m = P > P.max() / 2
    assert round((w[m].max() - w[m].min()) * FS / (2 * math.pi), 2) == 4.27
    assert round((1 - R) * FS / math.pi, 2) == 3.98


def test_yule_walker_and_bic():
    """120 s のシミュレーションから Yule–Walker 法で推定すると a ≈ (1.837, −0.900)、雑音の分散 1.006。
    次数を BIC で選ぶと 2（p = 1〜6 で最小）。"""
    rng = np.random.default_rng(0)
    n = FS * 120
    x = signal.lfilter([1], [1, -A1, -A2], rng.normal(size=n))
    a, s2 = yule_walker(x, 2)
    assert np.allclose(a, [1.837, -0.900], atol=0.001) and round(s2, 3) == 1.006
    bic = [n * math.log(yule_walker(x, p)[1]) + p * math.log(n) for p in range(1, 7)]
    assert int(np.argmin(bic)) + 1 == 2


# ---------------- 2 項：コヒーレンス ----------------


def test_coherence_common_signal():
    """共通の AR(2) 信号 s に独立な白色雑音を加えた x、y：10 Hz での雑音と信号の PSD の比が 1 なら理論のコヒーレンスは 0.25、3 なら 0.0625。
    120 s・2 s の区間で 20 回推定した平均は 0.261（標準偏差 0.044）と 0.074（0.029）。"""
    for ratio, mean_exp, sd_exp in [(1, 0.261, 0.044), (3, 0.074, 0.029)]:
        assert (1 / (1 + ratio)) ** 2 == (0.25 if ratio == 1 else 0.0625)
        vals = []
        for seed in range(20):
            rng = np.random.default_rng(100 + seed)
            s = signal.lfilter([1], [1, -A1, -A2], rng.normal(size=FS * 120))
            _, Pss = signal.welch(s, FS, nperseg=500)
            sd = math.sqrt(ratio * Pss[20] * FS / 2)
            f, C = signal.coherence(s + rng.normal(0, sd, len(s)), s + rng.normal(0, sd, len(s)), FS, nperseg=500)
            assert f[20] == 10.0
            vals.append(C[20])
        assert round(np.mean(vals), 3) == mean_exp and round(np.std(vals), 3) == sd_exp


def test_coherence_bias_for_independent_noise():
    """独立な白色雑音どうしでもコヒーレンスは 0 にならず、平均はおよそ 1/K（K は区間の数）：
    K = 239 で 0.0040、119 で 0.0093、23 で 0.047。"""
    rng = np.random.default_rng(10)
    n = FS * 120
    for nper, K, mean_exp in [(250, 239, 0.0040), (500, 119, 0.0093), (2500, 23, 0.047)]:
        x, y = rng.normal(size=n), rng.normal(size=n)
        f, C = signal.coherence(x, y, FS, nperseg=nper)
        assert (n - nper) // (nper // 2) + 1 == K
        assert round(C[(f > 1) & (f < 100)].mean(), 4 if nper < 2500 else 3) == mean_exp
        assert 0.8 < C[(f > 1) & (f < 100)].mean() * K < 1.2


def test_volume_conduction_vs_lag():
    """同じ源を瞬時に混ぜた 2 チャネル（体積伝導）：10 Hz のコヒーレンス 0.96、位相 −0.2°（虚部 −0.004）。
    一方を 2 サンプル（8 ms）遅らせた場合：コヒーレンス 0.987、位相 −28.7°（純粋な遅れの予想 −360° × 10 Hz × 8 ms = −28.8°）、虚部 −0.48。"""
    rng = np.random.default_rng(11)
    n = FS * 120
    src = signal.lfilter([1], [1, -A1, -A2], rng.normal(size=n))

    def cohy(x, y):
        _, Pxy = signal.csd(x, y, FS, nperseg=500)
        _, Pxx = signal.welch(x, FS, nperseg=500)
        _, Pyy = signal.welch(y, FS, nperseg=500)
        return (Pxy / np.sqrt(Pxx * Pyy))[20]

    c = cohy(src + rng.normal(0, 3, n), 0.5 * src + rng.normal(0, 3, n))
    assert round(abs(c) ** 2, 2) == 0.96 and round(math.degrees(np.angle(c)), 1) == -0.2 and round(c.imag, 3) == -0.004
    c2 = cohy(src + rng.normal(0, 3, n), np.roll(src, 2) + rng.normal(0, 3, n))
    assert round(abs(c2) ** 2, 3) == 0.987
    assert round(math.degrees(np.angle(c2)), 1) == -28.7 and round(c2.imag, 2) == -0.48
    assert round(-360 * 10 * 2 / FS, 1) == -28.8


# ---------------- 3 項：Granger 因果 ----------------


def _lag(v, p):
    return np.column_stack([v[p - k - 1:len(v) - k - 1] for k in range(p)])


def granger(x, y, p=2):
    """x → y の Granger 因果の F 検定。F、p 値、残差の分散の対数比を返す。"""
    Y = y[p:]
    Xr = np.column_stack([np.ones(len(Y)), _lag(y, p)])
    Xf = np.column_stack([Xr, _lag(x, p)])
    rr = Y - Xr @ np.linalg.lstsq(Xr, Y, rcond=None)[0]
    rf = Y - Xf @ np.linalg.lstsq(Xf, Y, rcond=None)[0]
    n, k = len(Y), Xf.shape[1]
    F = ((rr @ rr - rf @ rf) / p) / ((rf @ rf) / (n - k))
    return F, stats.f.sf(F, p, n - k), math.log((rr @ rr) / (rf @ rf))


def test_granger_true_direction():
    """y_t = 0.5y_{t−1} + 0.4x_{t−1} + e：x → y は F = 499（p < 10⁻¹⁹⁰）、y → x は F = 0.56（p = 0.57）。"""
    n = 5000
    rng = np.random.default_rng(0)
    x, y = np.zeros(n), np.zeros(n)
    ex, ey = rng.normal(size=n), rng.normal(size=n)
    for t in range(1, n):
        x[t] = 0.5 * x[t - 1] + ex[t]
        y[t] = 0.5 * y[t - 1] + 0.4 * x[t - 1] + ey[t]
    F, p, _ = granger(x, y)
    assert round(F) == 499 and p < 1e-190
    F2, p2, _ = granger(y, x)
    assert round(F2, 2) == 0.56 and round(p2, 2) == 0.57


def test_granger_common_driver():
    """共通の源 z が x に 1 ステップ、y に 3 ステップ遅れて届く（x と y の間に直接の結合はない）：
    x → y は F = 1490、y → x も F = 15.0（p = 3 × 10⁻⁷）。直接の結合がなくても有意になる。"""
    n = 5000
    rng = np.random.default_rng(1)
    z = np.zeros(n)
    ez = rng.normal(size=n)
    for t in range(1, n):
        z[t] = 0.8 * z[t - 1] + ez[t]
    x = np.roll(z, 1) + rng.normal(size=n)
    y = np.roll(z, 3) + rng.normal(size=n)
    x[:5], y[:5] = 0, 0
    F, _, _ = granger(x, y)
    F2, p2, _ = granger(y, x)
    assert round(F) == 1490 and round(F2, 1) == 15.0 and p2 < 1e-6


def test_granger_instantaneous_mixing():
    """独立な 2 つの源（AR(2) と AR(1)）を瞬時に混ぜ、雑音を加えた 2 チャネル：x → y は F = 261、y → x は F = 13.0 と、
    源の間に因果がないのに両方向とも有意になる（体積伝導による見かけの因果）。"""
    n = 5000
    rng = np.random.default_rng(2)
    s1, s2 = np.zeros(n), np.zeros(n)
    e1, e2 = rng.normal(size=n), rng.normal(size=n)
    for t in range(2, n):
        s1[t] = 1.2 * s1[t - 1] - 0.5 * s1[t - 2] + e1[t]
        s2[t] = 0.3 * s2[t - 1] + e2[t]
    x = s1 + 0.5 * s2 + 0.5 * rng.normal(size=n)
    y = 0.5 * s1 + s2 + 0.5 * rng.normal(size=n)
    F, p, _ = granger(x, y)
    F2, p2, _ = granger(y, x)
    assert round(F) == 261 and p < 1e-100
    assert round(F2, 1) == 13.0 and p2 < 1e-5
