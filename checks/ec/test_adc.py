"""電子工学 4 章「ADC・DAC」の講義の主張の検算。"""
import math

import numpy as np


# ---------------- 1 項：量子化 ----------------


def test_sqnr_formula():
    """全範囲の正弦波を N bit で量子化したときの信号対量子化雑音比は 6.02N + 1.76 dB。
    数値で N = 8・10・12 は 50.02・62.01・74.03 dB（式では 49.92・61.96・74.00）。"""
    n = 2**16
    x = np.sin(2 * np.pi * np.arange(n) * 1021 / n)
    got = []
    for N in (8, 10, 12):
        q = 2 / 2**N
        e = np.round(x / q) * q - x
        got.append(round(float(10 * np.log10(np.mean(x**2) / np.mean(e**2))), 2))
    assert got == [50.02, 62.01, 74.03]
    assert [round(6.02 * N + 1.76, 2) for N in (8, 10, 12)] == [49.92, 61.96, 74.0]


def test_sqnr_derivation():
    """一様な量子化誤差の分散 Δ²/12、振幅 A = 2^{N−1}Δ の正弦波の電力 A²/2。比は 1.5 × 2^{2N} で、10 log₁₀ は 6.02N + 1.76。"""
    assert round(10 * math.log10(1.5), 2) == 1.76 and round(20 * math.log10(2), 2) == 6.02


def test_dither():
    """0.3 LSB の一定の入力は、そのまま丸めると常に 0。±0.5 LSB の一様なディザを加えて 10 万回平均すると 0.299。"""
    rng = np.random.default_rng(0)
    assert np.mean(np.round(np.full(100000, 0.3))) == 0
    assert round(float(np.mean(np.round(0.3 + rng.uniform(-0.5, 0.5, 100000)))), 3) == 0.299


# ---------------- 2 項：逐次比較型 ----------------


def _sar_convert(v, N, levels):
    """二分探索：上の桁から 1 を仮に立て、DAC の出力が入力以下なら残す。"""
    code = 0
    for b in range(N - 1, -1, -1):
        trial = code | (1 << b)
        if levels(trial) <= v:
            code = trial
    return code


def test_sar_binary_search_ideal():
    """理想の 10 bit の逐次比較型で、0〜1 の入力の変換結果は ⌊v·2¹⁰⌋（10 回の比較）。"""
    N = 10
    for v in np.linspace(0, 1 - 1e-9, 1001):
        assert _sar_convert(v, N, lambda c: c / 2**N) == math.floor(v * 2**N)


def _mismatch(N, sig, seed=0):
    rng = np.random.default_rng(seed)
    w = 2.0 ** np.arange(N - 1, -1, -1)
    c = w * (1 + sig * rng.normal(size=N) / np.sqrt(w))
    codes = np.arange(2**N)
    bits = (codes[:, None] >> np.arange(N - 1, -1, -1)) & 1
    dac = bits @ c / (c.sum() + 1)
    dnl = np.diff(dac) * 2**N - 1
    return float(np.max(abs(dnl))), bool(np.all(np.diff(dac) > 0))


def test_capacitor_mismatch_dnl():
    """2 進の重みの容量（単位容量の相対ばらつき σ、重み w の容量のばらつきは σ/√w）で、10 bit の DAC の微分非直線性の最大は
    σ = 0・0.5・2 % で 0・0.060・0.239 LSB。いずれも単調。"""
    got = [(round(d, 3), m) for d, m in (_mismatch(10, s) for s in (0.0, 0.005, 0.02))]
    assert got == [(0.0, True), (0.06, True), (0.239, True)]


def test_walden_fom():
    """ワルデンの性能指数 P/(2^ENOB f_s)：ENOB 9.5、30 kS/s、1 µW で 46 fJ/変換ステップ。"""
    assert round(1e-6 / (2**9.5 * 30e3) * 1e15) == 46


# ---------------- 3 項：デルタシグマ型 ----------------


def _delta_sigma(order, osr, N=2**15):
    k = np.arange(N)
    fin = int(N / (2 * osr) / 4)
    x = 0.5 * np.sin(2 * np.pi * fin * k / N)
    y = np.zeros(N)
    i1 = i2 = 0.0
    prev = 0.0
    for t in range(N):
        i1 += x[t] - prev
        if order == 1:
            prev = 1.0 if i1 >= 0 else -1.0
        else:
            i2 += i1 - prev
            prev = 1.0 if i2 >= 0 else -1.0
        y[t] = prev
    X = np.abs(np.fft.rfft(y * np.hanning(N))) ** 2
    band = int(N / (2 * osr))
    s = X[fin - 3:fin + 4].sum()
    return 10 * np.log10(s / (X[1:band].sum() - s))


def test_delta_sigma_noise_shaping():
    """1 bit のデルタシグマ変調器（入力は振幅 0.5 の正弦波）の帯域内の信号対雑音比。オーバーサンプリング比 32・64・128・256 で
    1 次は 40.4・47.2・53.4・64.2 dB、2 次は 54.5・69.0・86.0・100.0 dB。2 次は 2 倍ごとに約 15 dB 上がる（理論値 15 dB）。"""
    assert [round(float(_delta_sigma(1, r)), 1) for r in (32, 64, 128, 256)] == [40.4, 47.2, 53.4, 64.2]
    assert [round(float(_delta_sigma(2, r)), 1) for r in (32, 64, 128, 256)] == [54.5, 69.0, 86.0, 100.0]


def test_noise_shaping_theory():
    """L 次の雑音整形で、オーバーサンプリング比を 2 倍にすると帯域内の雑音は 2^{2L+1} 分の 1、つまり (2L + 1) × 3.01 dB。1 次 9.03 dB、2 次 15.05 dB。
    整形なし（単純なオーバーサンプリング）なら 3.01 dB。"""
    assert [round((2 * L + 1) * 10 * math.log10(2), 2) for L in (0, 1, 2)] == [3.01, 9.03, 15.05]


def test_dnl_peaks_at_major_transitions():
    """容量のばらつき（σ = 0.5・2 %、乱数 5 通りずつ）で、DNL の最大は常に 64 の倍数の符号への遷移（上位 4 桁が切り替わるところ）で起きる。"""
    for sig in (0.005, 0.02):
        for seed in range(5):
            rng = np.random.default_rng(seed)
            w = 2.0 ** np.arange(9, -1, -1)
            c = w * (1 + sig * rng.normal(size=10) / np.sqrt(w))
            codes = np.arange(1024)
            dac = ((codes[:, None] >> np.arange(9, -1, -1)) & 1) @ c / (c.sum() + 1)
            k = int(np.argmax(abs(np.diff(dac) * 1024 - 1)))
            assert (k + 1) % 64 == 0
