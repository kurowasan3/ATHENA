"""信号処理 3 章「DFT・FFT とスペクトル推定」の講義の主張の検算。"""
import math

import numpy as np
from scipy import signal
from scipy.signal import find_peaks

# ---------------- 1 項：DFT と FFT ----------------


def test_dft_definition_matches_fft():
    """X[k] = Σ x[n] e^{−2πikn/N} を行列で計算した結果は np.fft.fft と一致する。"""
    rng = np.random.default_rng(0)
    x = rng.normal(size=64)
    n = np.arange(64)
    F = np.exp(-2j * np.pi * np.outer(n, n) / 64)
    assert np.allclose(F @ x, np.fft.fft(x))


def test_bin_frequencies_and_resolution():
    """f_s = 250 Hz、N = 500（2 s）：周波数の刻みは 0.5 Hz、k 番目の成分は k·f_s/N。10 Hz の正弦波は k = 20 に立つ。"""
    fs, N = 250, 500
    f = np.fft.rfftfreq(N, 1 / fs)
    assert f[1] == 0.5 and f[20] == 10.0
    x = np.sin(2 * np.pi * 10 * np.arange(N) / fs)
    assert int(np.argmax(np.abs(np.fft.rfft(x)))) == 20


def test_circular_convolution_wraps():
    """DFT の積の逆変換は巡回畳み込み。ゼロを詰めないと、[1,2,3,4] と [1,1] で先頭に末尾が回り込む（[5,3,5,7]）。"""
    x, h = np.array([1, 2, 3, 4.0]), np.array([1, 1, 0, 0.0])
    y = np.real(np.fft.ifft(np.fft.fft(x) * np.fft.fft(h)))
    assert np.allclose(y, [5, 3, 5, 7])
    assert np.allclose(np.convolve(x, [1, 1]), [1, 3, 5, 7, 4])


def test_fft_operation_count():
    """N = 1024 で、直接の DFT は N² = 1,048,576 回の掛け算、FFT は N log₂ N = 10,240 の程度（約 100 分の 1）。"""
    N = 1024
    assert N**2 == 1048576 and N * int(math.log2(N)) == 10240
    assert round(N**2 / (N * math.log2(N))) == 102


def test_zero_padding_does_not_resolve():
    """10 Hz と 10.6 Hz（位相差 1 rad）：1 s の記録では 16 倍にゼロを詰めても 9.625 Hz と 10.938 Hz という誤った位置に山が出る。
    2 s なら 10.0 Hz と 10.625 Hz に正しく分かれる。分解能はおよそ 1/T で決まる。"""
    fs = 256

    def peaks(T):
        n = np.arange(int(fs * T))
        x = np.sin(2 * np.pi * 10 * n / fs) + np.sin(2 * np.pi * 10.6 * n / fs + 1.0)
        X = np.abs(np.fft.rfft(x, 16 * fs))
        f = np.fft.rfftfreq(16 * fs, 1 / fs)
        m = (f > 8) & (f < 13)
        pk, _ = find_peaks(X[m])
        return [round(float(f[m][p]), 3) for p in pk if X[m][p] > 0.5 * X[m].max()]

    assert peaks(1) == [9.625, 10.938]
    assert peaks(2) == [10.0, 10.625]


# ---------------- 2 項：窓関数と漏れ ----------------


def window_stats(w, Z=262144):
    N = len(w)
    W = np.abs(np.fft.fft(w, Z))
    W /= W[0]
    db = 20 * np.log10(W + 1e-300)
    k = 1
    while W[k + 1] < W[k]:
        k += 1
    return k * N / Z, db[k:Z // 2].max(), 20 * np.log10(W[Z // (2 * N)])


def test_window_characteristics():
    """N = 1024。最初の零点（ビン）・最大のサイドローブ・ビンの中間での減衰：
    矩形 1、−13.3 dB、−3.92 dB。Hann 2、−31.5 dB、−1.42 dB。Hamming 2、−42.7 dB、−1.75 dB。"""
    N = 1024
    table = {'rect': (np.ones(N), 1.0, -13.3, -3.92),
             'hann': (signal.windows.hann(N, sym=False), 2.0, -31.5, -1.42),
             'hamming': (signal.windows.hamming(N, sym=False), 2.0, -42.7, -1.75)}
    for name, (w, null, sl, sc) in table.items():
        a, b, c = window_stats(w)
        assert round(a, 3) == null, name
        assert round(b, 1) == sl, name
        assert round(c, 2) == sc, name


def test_leakage_hides_small_component():
    """10.5 Hz（振幅 1）と 20 Hz（振幅 0.01、−40 dB）、f_s = 256 Hz、1 s。最大の山を 0 dB として：
    矩形窓では 20 Hz の位置が −28.2 dB、17 Hz が −24.7 dB、23 Hz が −32.0 dB と漏れに埋もれる。
    Hann 窓では 20 Hz が −38.6 dB、17 Hz が −57.2 dB、23 Hz が −74.7 dB と、小さな成分がはっきり見える。"""
    fs = 256
    n = np.arange(256)
    x = np.sin(2 * np.pi * 10.5 * n / fs) + 0.01 * np.sin(2 * np.pi * 20 * n / fs)
    res = {}
    for name, w in [('rect', np.ones(256)), ('hann', signal.windows.hann(256, sym=False))]:
        X = np.abs(np.fft.rfft(x * w))
        db = 20 * np.log10(X / X.max())
        res[name] = (round(db[20], 1), round(db[17], 1), round(db[23], 1))
    assert res['rect'] == (-28.2, -24.7, -32.0)
    assert res['hann'] == (-38.6, -57.2, -74.7)


# ---------------- 3 項：パワースペクトル密度 ----------------


def test_periodogram_does_not_converge():
    """分散 1 の白色雑音、f_s = 250 Hz、60 s。片側の PSD の真の値は 2/f_s = 0.008 /Hz。
    ピリオドグラム（刻み 0.0167 Hz）は平均 0.0079 だが、値の CV は 1.00（記録を長くしても減らない）。"""
    rng = np.random.default_rng(0)
    fs = 250
    x = rng.normal(0, 1, fs * 60)
    f, P = signal.periodogram(x, fs)
    m = (f > 5) & (f < 100)
    assert round(P[m].mean(), 4) == 0.0079
    assert round(P[m].std() / P[m].mean(), 2) == 1.00
    assert round(f[1], 4) == 0.0167


def test_welch_tradeoff():
    """同じデータで Welch 法（Hann 窓、50 % の重なり）：区間 250 点（刻み 1 Hz、119 区間）で CV 0.099、
    500 点（0.5 Hz、59 区間）で 0.133、1000 点（0.25 Hz、29 区間）で 0.200。分解能を上げるとばらつきが増える。"""
    rng = np.random.default_rng(0)
    fs = 250
    x = rng.normal(0, 1, fs * 60)
    for nper, df, K, cv in [(250, 1.0, 119, 0.099), (500, 0.5, 59, 0.133), (1000, 0.25, 29, 0.200)]:
        f, P = signal.welch(x, fs, nperseg=nper)
        m = (f > 5) & (f < 100)
        assert f[1] == df
        assert (len(x) - nper) // (nper // 2) + 1 == K
        assert round(P[m].std() / P[m].mean(), 3) == cv
        assert abs(P[m].mean() - 0.008) < 0.0002


def test_psd_integrates_to_variance():
    """PSD を周波数で積分すると、信号の分散（パワー）に戻る（Parseval）。"""
    rng = np.random.default_rng(1)
    fs = 250
    x = rng.normal(0, 2, fs * 60)
    f, P = signal.welch(x, fs, nperseg=500)
    assert abs(np.sum(P) * (f[1] - f[0]) - x.var()) / x.var() < 0.02
