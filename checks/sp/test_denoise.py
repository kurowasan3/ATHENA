"""信号処理 5 章「ノイズ除去とアーチファクト処理」の講義の主張の検算。"""
import numpy as np
from scipy import signal
from sklearn.decomposition import PCA, FastICA

# ---------------- 1 項：電源ノイズ ----------------


def test_notch_response():
    """iirnotch（50 Hz、Q = 30、f_s = 1000 Hz）：−3 dB の幅は約 1.67 Hz（= 50/30）。49 Hz で −2.26 dB、48 Hz で −0.67 dB、45 Hz で −0.11 dB。
    極の絶対値 0.9948（時定数 0.19 s）。50 Hz の正弦波が急に始まると、出力が 1 % 未満に収まるまで 0.88 s かかる。"""
    fs = 1000
    b, a = signal.iirnotch(50, 30, fs=fs)
    w, H = signal.freqz(b, a, worN=200000, fs=fs)
    db = 20 * np.log10(np.abs(H) + 1e-300)
    m = db < -3.0103
    assert abs((w[m].max() - w[m].min()) - 50 / 30) < 0.005
    at = lambda f: round(db[np.argmin(np.abs(w - f))], 2)  # noqa: E731
    assert (at(49), at(48), at(45)) == (-2.26, -0.67, -0.11)
    p = np.abs(np.roots(a))[0]
    assert round(p, 4) == 0.9948 and round(-1 / (fs * np.log(p)), 2) == 0.19
    t = np.arange(0, 2, 1 / fs)
    env = np.abs(signal.hilbert(signal.lfilter(b, a, np.sin(2 * np.pi * 50 * t))))
    assert round(t[np.nonzero(env < 0.01)[0][0]], 2) == 0.88


def test_notch_attenuates_nearby_signal():
    """前後 2 回かけたノッチ（filtfilt）は、48 Hz の本物の成分を 0.854 倍（−1.37 dB）にしてしまう。"""
    fs = 1000
    b, a = signal.iirnotch(50, 30, fs=fs)
    t = np.arange(0, 2, 1 / fs)
    s = 0.5 * np.sin(2 * np.pi * 48 * t + 0.3)
    y = signal.filtfilt(b, a, s + 2 * np.sin(2 * np.pi * 50 * t + 1.0))
    m = (t > 0.5) & (t < 1.5)
    assert round(np.sqrt(np.mean(y[m] ** 2)) / np.sqrt(np.mean(s[m] ** 2)), 3) == 0.854


def test_sinusoid_regression_and_its_limit():
    """50 Hz の正弦・余弦を最小二乗で当てはめて引く方法：振幅が一定なら 48 Hz の成分の誤差は 2.4 %（2.05 s）。
    50 Hz の振幅が ±20 % ゆっくり揺れると、誤差は 56 % に増える（区間を短く区切る必要がある）。"""
    fs = 1000
    t = np.arange(0, 2.05, 1 / fs)
    s = 0.5 * np.sin(2 * np.pi * 48 * t + 0.3)
    X = np.column_stack([np.sin(2 * np.pi * 50 * t), np.cos(2 * np.pi * 50 * t)])

    def rel_err(x):
        r = x - X @ np.linalg.lstsq(X, x, rcond=None)[0]
        return np.sqrt(np.mean((r - s) ** 2)) / np.sqrt(np.mean(s**2))

    assert round(rel_err(s + 2 * np.sin(2 * np.pi * 50 * t + 1.0)), 3) == 0.024
    drift = 2 * (1 + 0.2 * np.sin(2 * np.pi * 0.5 * t)) * np.sin(2 * np.pi * 50 * t + 1.0)
    assert round(rel_err(s + drift), 2) == 0.56


# ---------------- 2 項：独立成分分析 ----------------


def _ica_setup():
    rng = np.random.default_rng(0)
    fs = 250
    t = np.arange(0, 20, 1 / fs)
    alpha = np.sin(2 * np.pi * 10 * t)
    blink = np.zeros_like(t)
    for c in rng.uniform(1, 19, 8):
        blink += 4 * np.exp(-(t - c) ** 2 / (2 * 0.1**2))
    noise = rng.laplace(0, 1, len(t))
    S = np.column_stack([alpha, blink, noise])
    A = np.array([[1.0, 2.0, 0.3], [0.8, 1.2, 0.5], [0.5, 0.4, 0.6], [0.3, 0.1, 0.8]])
    return S, A, S @ A.T


def test_ica_recovers_sources_pca_does_not():
    """3 つの源（10 Hz の律動、瞬目のような山、ラプラス雑音）を 4 チャネルに混ぜる。
    FastICA の成分と真の源の相関（絶対値）は、それぞれ 0.999 以上。PCA の成分では最大でも 0.933・0.818・0.865 で、源が混ざったまま。"""
    S, _, X = _ica_setup()
    Sh = FastICA(n_components=3, random_state=0, whiten='unit-variance', max_iter=1000).fit_transform(X)
    C = np.abs(np.corrcoef(S.T, Sh.T)[:3, 3:])
    assert np.all(C.max(axis=1) > 0.999)
    P = PCA(3).fit_transform(X)
    Cp = np.abs(np.corrcoef(S.T, P.T)[:3, 3:])
    assert [round(v, 3) for v in Cp.max(axis=1)] == [0.933, 0.818, 0.865]


def test_ica_artifact_removal():
    """瞬目の成分を 0 にして戻すと、チャネル 1 の最大値は 10.64 から 4.05 に下がり、瞬目との相関は 0.013。
    10 Hz の律動は残る（雑音の寄与を除いた残りと律動の相関 0.998）。"""
    S, A, X = _ica_setup()
    ica = FastICA(n_components=3, random_state=0, whiten='unit-variance', max_iter=1000)
    Sh = ica.fit_transform(X)
    k = int(np.argmax(np.abs(np.corrcoef(S.T, Sh.T)[1, 3:])))
    Sh[:, k] = 0
    Xc = ica.inverse_transform(Sh)
    assert round(X[:, 0].max(), 2) == 10.64 and round(Xc[:, 0].max(), 2) == 4.05
    assert round(abs(np.corrcoef(Xc[:, 0], S[:, 1])[0, 1]), 3) == 0.013
    assert round(np.corrcoef(Xc[:, 0] - A[0, 2] * S[:, 2], S[:, 0])[0, 1], 3) == 0.998


# ---------------- 3 項：参照電極 ----------------


def test_reference_signal_appears_everywhere():
    """記録されるのは V_i − V_ref。参照電極の位置にだけある信号 r(t) は、すべてのチャネルに −r(t) として現れる。"""
    rng = np.random.default_rng(0)
    V = rng.normal(size=(4, 100))
    r = np.sin(np.linspace(0, 10, 100))
    rec = V - (0 + r)  # 参照電極の真の電位 = 0 + r
    for i in range(4):
        assert np.allclose(rec[i] - V[i], -r)


def test_common_average_reference():
    """共通平均参照（CAR）：各時刻でチャネルの平均を引く。どの参照で記録しても結果は同じ。
    CAR 後は各時刻の和が 0 になり、データの階数は N − 1（8 チャネルなら 7）に下がる。"""
    rng = np.random.default_rng(1)
    V = rng.normal(size=(8, 500))
    car = lambda X: X - X.mean(axis=0, keepdims=True)  # noqa: E731
    ref1, ref2 = rng.normal(size=500), rng.normal(size=500)
    assert np.allclose(car(V - ref1), car(V - ref2))
    Y = car(V)
    assert np.allclose(Y.sum(axis=0), 0)
    assert np.linalg.matrix_rank(Y) == 7


def test_bipolar_cancels_common_signal():
    """双極導出（隣り合う電極の差）では、両方に同じ大きさで入る信号（共通の参照、遠くの源）が消える。"""
    rng = np.random.default_rng(2)
    common = rng.normal(size=300)
    a, b = rng.normal(size=300), rng.normal(size=300)
    assert np.allclose((a + common) - (b + common), a - b)
