"""信号処理 10 章「神経信号の情報量とデコーディング」の講義の主張の検算。"""
import math

import numpy as np

# ---------------- 共通 ----------------


def H(c):
    c = np.asarray(c, float)
    p = c[c > 0] / c.sum()
    return float(-np.sum(p * np.log2(p)))


def H_mm(c):
    """Miller–Madow の補正：H + (m − 1)/(2N ln 2)（m は 0 でない階級の数）。"""
    c = np.asarray(c, float)
    return H(c) + (np.sum(c > 0) - 1) / (2 * c.sum() * math.log(2))


# ---------------- 1 項：直接法 ----------------


def make_rate(T=2.0, dt=0.002, seed=0):
    r = np.random.default_rng(seed)
    n = int(T / dt)
    z = np.convolve(r.normal(size=n + 200), np.exp(-np.arange(-100, 101) ** 2 / (2 * 10**2)), 'same')[100:100 + n]
    z = (z - z.mean()) / z.std()
    return np.clip(20 + 15 * z, 0, None), dt


def direct_method(ntr, L, seed=1):
    """同じ刺激を ntr 回繰り返したスパイク列（2 ms の区間で 0/1）から、長さ L の語のエントロピーで情報量の速さ [bit/s] を推定する。"""
    rate, dt = make_rate()
    p = rate * dt
    S = (np.random.default_rng(seed).random((ntr, len(p))) < p).astype(np.int64)
    w = 2 ** np.arange(L)
    nw = len(p) - L + 1
    words = np.stack([S[:, i:i + L] @ w for i in range(nw)], 1)
    Htot = H(np.bincount(words.ravel(), minlength=2**L))
    Hn = np.mean([H(np.bincount(words[:, i], minlength=2**L)) for i in range(nw)])
    return (Htot - Hn) / (L * dt), Htot / (L * dt), Hn / (L * dt)


def test_direct_method_exact_single_bin():
    """平均 20.6 Hz の時間変化する発火頻度。区間が条件つきで独立なので、情報量の速さの上限は L = 1 の値
    (H_b(p̄) − ⟨H_b(p_t)⟩)/Δt = 7.98 bit/s。"""
    rate, dt = make_rate()
    p = rate * dt
    q = p[(p > 0) & (p < 1)]
    Hb = lambda x: -x * np.log2(x) - (1 - x) * np.log2(1 - x)  # noqa: E731
    pm = p.mean()
    exact = (Hb(pm) - np.sum(Hb(q)) / len(p)) / dt
    assert round(rate.mean(), 1) == 20.6 and round(exact, 2) == 7.98


def test_direct_method_bias_grows_with_word_length():
    """直接法の推定値 [bit/s]（語の長さ L = 1, 2, 4, 8）：
    50 試行で 15.0・16.2・19.1・25.8、200 試行で 9.5・10.1・11.4・15.1、1000 試行で 8.3・8.4・8.7・10.0。
    真の値は 7.98 以下なので、L とともに増えるのは推定の偏り。全エントロピーは約 123〜124 bit/s。"""
    table = {50: [15.0, 16.2, 19.1, 25.8], 200: [9.5, 10.1, 11.4, 15.1], 1000: [8.3, 8.4, 8.7, 10.0]}
    for ntr, vals in table.items():
        got = [direct_method(ntr, L) for L in (1, 2, 4, 8)]
        assert [round(g[0], 1) for g in got] == vals
        assert all(122 < g[1] < 125 for g in got)


# ---------------- 2 項：偏りの補正 ----------------


def _mi(a, b, f):
    m = max(a.max(), b.max()) + 1
    ca, cb = np.bincount(a, minlength=m), np.bincount(b, minlength=m)
    return f(ca + cb) - 0.5 * (f(ca) + f(cb))


def _corrections(n, reps=2000, nshuf=20):
    pl, mm, sh = [], [], []
    for s in range(reps):
        r = np.random.default_rng(s)
        a, b = r.poisson(0.5, n), r.poisson(2.0, n)
        pl.append(_mi(a, b, H))
        mm.append(_mi(a, b, H_mm))
        allc = np.concatenate([a, b])
        shv = []
        for _ in range(nshuf):
            p = r.permutation(allc)
            shv.append(_mi(p[:n], p[n:], H))
        sh.append(pl[-1] - np.mean(shv))
    return np.mean(pl), np.mean(mm), np.mean(sh), np.std(pl)


def test_bias_corrections():
    """5 Hz と 20 Hz・100 ms（真の値 0.288 bit）。刺激ごとの試行数 n での推定の平均（2000 回）：
    プラグイン 0.418・0.357・0.317・0.296、Miller–Madow 0.369・0.321・0.299・0.290、シャッフルの平均を引く方法 0.230・0.254・0.271・0.283（n = 10, 20, 50, 200）。
    プラグインの標準偏差は n = 10 で 0.177、200 で 0.037。"""
    table = {10: (0.418, 0.369, 0.230, 0.177), 20: (0.357, 0.321, 0.254, None),
             50: (0.317, 0.299, 0.271, None), 200: (0.296, 0.290, 0.283, 0.037)}
    for n, (pl, mm, sh, sd) in table.items():
        got = _corrections(n)
        assert (round(got[0], 3), round(got[1], 3), round(got[2], 3)) == (pl, mm, sh)
        if sd is not None:
            assert round(got[3], 3) == sd


def test_miller_madow_formula():
    """Miller–Madow の補正項は (m − 1)/(2N ln 2)：m = 5、N = 20 で 0.144 bit。"""
    assert round((5 - 1) / (2 * 20 * math.log(2)), 3) == 0.144


# ---------------- 3 項：デコーディングと情報量 ----------------

S_, N_, T_ = 4, 10, 0.2
PREFS = np.linspace(0, 2 * np.pi, N_, endpoint=False)
STIM = np.linspace(0, 2 * np.pi, S_, endpoint=False)
LAM = (5 + 20 * np.exp(2 * (np.cos(STIM[:, None] - PREFS[None, :]) - 1))) * T_


def _confusion_mi(s, pred):
    C = np.zeros((S_, S_))
    np.add.at(C, (s, pred), 1)
    P = C / C.sum()
    m = P > 0
    return float(np.sum(P[m] * np.log2(P[m] / np.outer(P.sum(1), P.sum(0))[m])))


def _sample(M=200000, seed=0):
    rng = np.random.default_rng(seed)
    s = rng.integers(S_, size=M)
    return s, rng.poisson(LAM[s])


def test_true_information_by_monte_carlo():
    """4 方向・10 細胞（200 ms）。モデルが分かっているので、I = E[log p(r|s) − log p(r)] をモンテカルロで計算できる（20 万標本）：1.81 bit（上限 2 bit）。"""
    s, n = _sample()
    ll = n @ np.log(LAM.T) - LAM.sum(1)[None, :]
    mx = ll.max(1, keepdims=True)
    lse = np.log(np.mean(np.exp(ll - mx), 1)) + mx[:, 0]
    I = np.mean(ll[np.arange(len(s)), s] - lse) / math.log(2)
    assert round(I, 2) == 1.81


def test_decoder_information_is_lower_bound():
    """最尤の復号：正答率 95.2 %、混同行列の相互情報量 1.66 bit。集団ベクトル：94.1 %、1.61 bit。
    総スパイク数だけ（方向によらず期待値 22.34 本で同じ）では 25 %、ほぼ 0 bit。どれも真の 1.81 bit 以下（データ処理不等式）。"""
    s, n = _sample()
    ll = n @ np.log(LAM.T) - LAM.sum(1)[None, :]
    pml = np.argmax(ll, 1)
    assert round(np.mean(pml == s), 3) == 0.952 and round(_confusion_mi(s, pml), 2) == 1.66
    ang = np.angle(n @ np.exp(1j * PREFS))
    ppv = np.argmin(np.abs(np.angle(np.exp(1j * (ang[:, None] - STIM[None, :])))), 1)
    assert round(np.mean(ppv == s), 3) == 0.941 and round(_confusion_mi(s, ppv), 2) == 1.61
    assert np.allclose(LAM.sum(1), LAM.sum(1)[0], atol=1e-4) and round(LAM.sum(1)[0], 2) == 22.34
    tot = n.sum(1)
    pc = np.argmin(np.abs(tot[:, None] - LAM.sum(1)[None, :]), 1)
    assert round(np.mean(pc == s), 2) == 0.25 and _confusion_mi(s, pc) < 1e-4
