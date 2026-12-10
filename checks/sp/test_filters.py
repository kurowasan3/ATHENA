"""信号処理 4 章「デジタルフィルタ設計」の講義の主張の検算。f_s = 1000 Hz、遮断 40 Hz の低域通過を主な例にする。"""
import math

import numpy as np
from scipy import signal

FS = 1000


def _db_at(w, H, f):
    return 20 * np.log10(np.abs(H[np.argmin(np.abs(w - f))]) + 1e-15)


# ---------------- 1 項：FIR ----------------


def test_fir_tap_tradeoff():
    """窓関数法（Hamming 窓、遮断 40 Hz）：タップ数 51・101・201 で、
    0〜30 Hz での振幅の変化 2.49・0.71・0.03 dB、60 Hz で −22.1・−51.4・−61.0 dB、遅延 25・50・100 ms。40 Hz はどれも約 −6 dB。"""
    for taps, var, a60, delay in [(51, 2.49, -22.1, 25.0), (101, 0.71, -51.4, 50.0), (201, 0.03, -61.0, 100.0)]:
        h = signal.firwin(taps, 40, fs=FS, window='hamming')
        w, H = signal.freqz(h, worN=8192, fs=FS)
        db = 20 * np.log10(np.abs(H) + 1e-15)
        pb = db[w <= 30]
        assert round(pb.max() - pb.min(), 2) == var
        assert round(_db_at(w, H, 60), 1) == a60
        assert abs(_db_at(w, H, 40) + 6.0) < 0.1
        assert (taps - 1) / 2 / FS * 1000 == delay


def test_fir_symmetric_is_linear_phase():
    """係数が左右対称な FIR は線形位相で、群遅延はどの周波数でも (N − 1)/2 サンプル（101 タップで 50）。"""
    h = signal.firwin(101, 40, fs=FS)
    assert np.allclose(h, h[::-1])
    _, gd = signal.group_delay((h, [1.0]), w=[1, 10, 20, 30], fs=FS)
    assert np.allclose(gd, 50.0, atol=1e-6)


# ---------------- 2 項：IIR ----------------


def test_butterworth_response():
    """4 次の Butterworth（遮断 40 Hz）：30 Hz で −0.41 dB、40 Hz で −3.0 dB、60 Hz で −14.5 dB、100 Hz で −32.8 dB、200 Hz で −60.8 dB。
    極の絶対値は 0.909 と 0.791（単位円の内側で安定）。"""
    b, a = signal.butter(4, 40, fs=FS)
    w, H = signal.freqz(b, a, worN=8192, fs=FS)
    got = [round(_db_at(w, H, f), 2 if f in (30,) else 1) for f in (30, 40, 60, 100, 200)]
    assert got == [-0.41, -3.0, -14.5, -32.8, -60.8]
    radii = sorted(set(np.round(np.abs(signal.tf2zpk(b, a)[1]), 3)))
    assert radii == [0.791, 0.909]


def test_iir_group_delay_varies():
    """同じ Butterworth の群遅延は 1 Hz で 10.3 ms、20 Hz で 11.8 ms、40 Hz で 14.9 ms と周波数によって変わる（非線形位相）。"""
    b, a = signal.butter(4, 40, fs=FS)
    _, gd = signal.group_delay((b, a), w=[1, 20, 40], fs=FS)
    assert [round(g / FS * 1000, 1) for g in gd] == [10.3, 11.8, 14.9]


def test_high_order_ba_breaks_sos_works():
    """1〜4 Hz の帯域通過（f_s = 1000 Hz）を b, a の係数で表すと、丸め誤差で極が単位円の外に出る
    （4 次で最大 1.008、8 次で 1.24）。8 次ではインパルス応答が発散（nan）するが、2 次区間の縦続（sos）では安定に計算できる。"""
    x = np.zeros(5000)
    x[0] = 1
    for N, rmax in [(4, 1.008), (8, 1.24)]:
        b, a = signal.butter(N, [1, 4], btype='band', fs=FS)
        assert round(max(abs(np.roots(a))), 3 if N == 4 else 2) == rmax
        sos = signal.butter(N, [1, 4], btype='band', fs=FS, output='sos')
        assert np.all(np.isfinite(signal.sosfilt(sos, x)))
    b, a = signal.butter(8, [1, 4], btype='band', fs=FS)
    with np.errstate(all='ignore'):
        y = signal.lfilter(b, a, x)
    assert not np.all(np.isfinite(y))


# ---------------- 3 項：位相特性と双一次変換 ----------------


def test_phase_shifts_peak():
    """幅 10 ms のガウス形の波を 4 次 Butterworth（40 Hz）に通すと、山が 11 ms 遅れる。filtfilt（前後 2 回）では遅れ 0。
    101 タップの FIR では 50 ms 遅れる（そのぶん後ろにずらせば戻せる）。filtfilt の振幅特性は 2 乗になり、40 Hz で −6.0 dB。"""
    t = np.arange(-500, 500) / FS
    x = np.exp(-t**2 / (2 * 0.01**2))
    b, a = signal.butter(4, 40, fs=FS)
    assert round(t[np.argmax(signal.lfilter(b, a, x))] * 1000) == 11
    assert t[np.argmax(signal.filtfilt(b, a, x))] == 0
    h = signal.firwin(101, 40, fs=FS)
    assert round(t[np.argmax(np.convolve(x, h)[:len(x)])] * 1000) == 50
    w, H = signal.freqz(b, a, worN=8192, fs=FS)
    assert round(2 * _db_at(w, H, 40), 1) == -6.0


def test_bilinear_frequency_warping():
    """双一次変換ではアナログの周波数 Ω とデジタルの f が f = (f_s/π) arctan(Ω/(2 f_s)) で対応する。
    f_s = 250 Hz、アナログで 100 Hz に設計すると、デジタルでは 71.5 Hz に縮む（scipy で −3 dB 点を確認）。
    事前のゆがみ補正では、アナログを (f_s/π) tan(πf_c/f_s) = 244.9 Hz で設計する。f_s = 1000 Hz、40 Hz ならずれは 39.8 Hz と小さい。"""
    fd = lambda fs, fc: fs / math.pi * math.atan(math.pi * fc / fs)  # noqa: E731
    assert round(fd(250, 100), 1) == 71.5 and round(fd(1000, 40), 1) == 39.8
    assert round(250 / math.pi * math.tan(math.pi * 100 / 250), 1) == 244.9
    bz, az = signal.bilinear(*signal.butter(4, 2 * math.pi * 100, analog=True), fs=250)
    w, H = signal.freqz(bz, az, worN=20000, fs=250)
    assert round(w[np.argmin(np.abs(20 * np.log10(np.abs(H)) + 3.0103))], 1) == 71.5
    bz2, az2 = signal.butter(4, 100, fs=250)  # scipy の digital 設計は補正済み
    w2, H2 = signal.freqz(bz2, az2, worN=20000, fs=250)
    assert round(w2[np.argmin(np.abs(20 * np.log10(np.abs(H2)) + 3.0103))], 1) == 100.0
