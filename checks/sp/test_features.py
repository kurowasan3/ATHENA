"""信号処理 9 章「神経信号の特徴抽出」の講義の主張の検算。"""
import math

import numpy as np
from scipy import signal, stats
from scipy.linalg import eigh
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA
from sklearn.model_selection import StratifiedKFold, cross_val_score

FS = 250
A1, A2 = 1.840308006144399, -0.9025  # 8 章の 10 Hz の AR(2)


# ---------------- 1 項：帯域パワー ----------------


def _trial(rng, scale, T=2.0):
    n = int(FS * T) + 500
    al = signal.lfilter([1], [1, -A1, -A2], rng.normal(size=n))[500:]
    return scale * al + 3 * rng.normal(size=int(FS * T))


def _bandpower(x, lo=8, hi=12):
    f, P = signal.welch(x, FS, nperseg=250)
    m = (f >= lo) & (f <= hi)
    return np.sum(P[m]) * (f[1] - f[0])


def test_erd_from_band_power():
    """10 Hz の律動（8 章の AR(2)）＋白色雑音（標準偏差 3）。課題中に律動の振幅が半分になると、8〜12 Hz の帯域パワー（2 s、200 試行）は
    49.9 → 12.2、ERD = −75.5 %（振幅が半分なら律動のパワーは 1/4 で −75 %。推定のばらつきの範囲で一致）。
    帯域通過＋Hilbert 包絡の 2 乗でも −74.2 %。"""
    rng = np.random.default_rng(0)
    rest = np.array([_bandpower(_trial(rng, 1.0)) for _ in range(200)])
    task = np.array([_bandpower(_trial(rng, 0.5)) for _ in range(200)])
    assert round(rest.mean(), 1) == 49.9 and round(task.mean(), 1) == 12.2
    assert round(100 * (task.mean() - rest.mean()) / rest.mean(), 1) == -75.5
    sos = signal.butter(4, [8, 12], btype='band', fs=FS, output='sos')
    env = lambda x: np.mean(np.abs(signal.hilbert(signal.sosfiltfilt(sos, x))) ** 2)  # noqa: E731
    r = [env(_trial(rng, 1.0)) for _ in range(200)]
    t = [env(_trial(rng, 0.5)) for _ in range(200)]
    assert round(100 * (np.mean(t) - np.mean(r)) / np.mean(r), 1) == -74.2


def test_log_power_is_less_skewed():
    """試行ごとの帯域パワーは右に裾を引く（歪度 0.75）が、対数をとると歪度 −0.27 と対称に近づく。"""
    rng = np.random.default_rng(0)
    rest = np.array([_bandpower(_trial(rng, 1.0)) for _ in range(200)])
    assert round(stats.skew(rest), 2) == 0.75 and round(stats.skew(np.log(rest)), 2) == -0.27


def test_erd_formula_with_noise():
    """律動のパワー S、帯域内の雑音のパワー N で、律動の振幅が α 倍になると ERD = (α² − 1)S/(S + N)。N = S なら α = 0.5 で −37.5 %。"""
    for S, N, a, exp in [(1, 0, 0.5, -75.0), (1, 1, 0.5, -37.5)]:
        assert 100 * ((a * a - 1) * S) / (S + N) == exp


# ---------------- 2 項：スパイク検出と分類 ----------------

FSS = 30000
TT = np.arange(-15, 30) / FSS * 1000  # ms
TEMPL_A = -6 * np.exp(-TT**2 / (2 * 0.15**2)) + 2 * np.exp(-(TT - 0.4) ** 2 / (2 * 0.3**2))
TEMPL_B = -4.5 * np.exp(-TT**2 / (2 * 0.25**2)) + 1.0 * np.exp(-(TT - 0.6) ** 2 / (2 * 0.4**2))


def test_noise_estimate_robust_to_spikes():
    """雑音（標準偏差 1）に、谷の深さ −5.18 のスパイクを 0・20・100 Hz で加える（30 kHz、10 s）。
    標準偏差は 1.001・1.077・1.331 と膨らむが、中央値に基づく推定 median(|x|)/0.6745 は 1.001・1.019・1.097 にとどまる。"""
    rng = np.random.default_rng(0)
    n = FSS * 10
    x = rng.normal(0, 1, n)
    assert round(TEMPL_A.min(), 2) == -5.18
    res = []
    for rate in (0, 20, 100):
        y = x.copy()
        if rate:
            for t0 in np.sort(rng.choice(np.arange(100, n - 100), rate * 10, replace=False)):
                y[t0 - 15:t0 + 30] += TEMPL_A
        res.append((round(y.std(), 3), round(np.median(np.abs(y)) / 0.6745, 3)))
    assert res == [(1.001, 1.001), (1.077, 1.019), (1.331, 1.097)]


def test_threshold_false_positive_rate():
    """白色ガウス雑音で、−kσ を下回る標本の数（30 kHz）：k = 3 で 40.5 /s、4 で 0.95 /s、5 で 0.0086 /s。"""
    got = [stats.norm.sf(k) * FSS for k in (3, 4, 5)]
    assert [round(got[0], 1), round(got[1], 2), round(got[2], 4)] == [40.5, 0.95, 0.0086]


def _waveforms(noise, seed=1, n=400):
    rng = np.random.default_rng(seed)
    lab = rng.integers(2, size=n)
    W = np.array([(TEMPL_A if l == 0 else TEMPL_B) + rng.normal(0, noise, len(TT)) for l in lab])
    return W, lab


def _acc(pred, lab):
    a = np.mean(pred == lab)
    return max(a, 1 - a)


def test_spike_sorting_pca_kmeans():
    """2 種類の細胞の波形（45 点、400 本）。雑音 1：PCA 2 成分＋k-means で 100 % 正しく分類（第 1 成分の説明率 0.301）、
    谷の深さだけで中央値で分けると 72 %。雑音 2：PCA＋k-means で 99 %（99.25 %）、谷の深さだけでは 51 %（ほぼ偶然）。"""
    for noise, seed, acc_exp, amp_exp in [(1.0, 1, 1.0, 0.72), (2.0, 2, 0.99, 0.51)]:
        W, lab = _waveforms(noise, seed)
        P = PCA(2).fit(W)
        km = KMeans(2, n_init=10, random_state=0).fit(P.transform(W))
        assert round(_acc(km.labels_, lab), 2) == acc_exp
        amp = W.min(1)
        assert round(_acc(amp < np.median(amp), lab == 0), 2) == amp_exp
        if noise == 1.0:
            assert round(P.explained_variance_ratio_[0], 3) == 0.301


# ---------------- 3 項：共通空間パターン ----------------


def _csp_data(g, C=16, Tn=125, ntr=60, seed=0):
    rng = np.random.default_rng(seed)
    M = rng.normal(size=(C, C))

    def trial(cls):
        s = rng.normal(size=(C, Tn))
        s[0] *= g if cls == 0 else 1.0
        s[1] *= 1.0 if cls == 0 else g
        return M @ s

    X = np.array([trial(0) for _ in range(ntr)] + [trial(1) for _ in range(ntr)])
    return X, np.array([0] * ntr + [1] * ntr)


def _csp_fit(X, y):
    covs = lambda Z: np.array([x @ x.T / np.trace(x @ x.T) for x in Z])  # noqa: E731
    return eigh(covs(X[y == 0]).mean(0), covs(X[y == 0]).mean(0) + covs(X[y == 1]).mean(0))


def _csp_feats(X, V):
    F = np.concatenate([V[:, :1], V[:, -1:]], 1)
    return np.array([np.log(np.var(F.T @ x, axis=1)) for x in X])


def _csp_scores(g, C=16, ntr=60):
    X, y = _csp_data(g, C=C, ntr=ntr)
    cv = StratifiedKFold(5, shuffle=True, random_state=0)
    accs = []
    for tr, te in cv.split(X, y):
        _, V = _csp_fit(X[tr], y[tr])
        accs.append(LDA().fit(_csp_feats(X[tr], V), y[tr]).score(_csp_feats(X[te], V), y[te]))
    w, V = _csp_fit(X, y)
    leak = cross_val_score(LDA(), _csp_feats(X, V), y, cv=cv).mean()
    Lv = np.array([np.log(np.var(x, axis=1)) for x in X])
    single = max(cross_val_score(LDA(), Lv[:, [c]], y, cv=cv).mean() for c in range(C))
    return np.mean(accs), leak, single, w


def test_csp_beats_single_channel():
    """16 チャネル、2 つの源の標準偏差がクラスで 1.3 倍入れ替わる（60 試行ずつ、0.5 s）。
    CSP（両端の 2 フィルタの対数分散＋LDA、5 分割交差検証）は 100 %、最良の 1 チャネルの対数分散は 62.5 %。
    両端の一般化固有値は 0.368 と 0.638。g = 1.5 で単一チャネル 73.3 %、2.0 で 88.3 %。"""
    acc, _, single, w = _csp_scores(1.3)
    assert acc == 1.0 and single == 0.625
    assert round(w[0], 3) == 0.368 and round(w[-1], 3) == 0.638
    assert round(_csp_scores(1.5)[2], 3) == 0.733 and round(_csp_scores(2.0)[2], 3) == 0.883


def test_csp_leakage_overfits():
    """クラスで違いのないデータ（g = 1、30 試行ずつ）：CSP を全データで求めてから交差検証すると 16 チャネルで 80 %、32 チャネルで 88 % と
    偽の高精度が出る。CSP を各分割の学習データだけで求めると 42 %・58 %（偶然の水準 50 % 付近）。"""
    a16, l16, _, _ = _csp_scores(1.0, C=16, ntr=30)
    a32, l32, _, _ = _csp_scores(1.0, C=32, ntr=30)
    assert (round(l16, 2), round(l32, 2)) == (0.80, 0.88)
    assert (round(a16, 2), round(a32, 2)) == (0.42, 0.58)
