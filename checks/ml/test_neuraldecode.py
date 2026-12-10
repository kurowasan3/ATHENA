"""機械学習 11 章「神経信号からの運動・意図・発話推定」の講義の主張の検算（シミュレーション）。"""
import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

DT, N, LAGS = 0.05, 40, 5


def _r2(p, t):
    return float(1 - ((p - t) ** 2).sum() / ((t - t.mean(0)) ** 2).sum())


def _lag(s):
    return np.c_[np.ones(len(s) - LAGS + 1), np.hstack([s[LAGS - 1 - k:len(s) - k] for k in range(LAGS)])]


# ---------------- 1 項：運動デコーダ ----------------


def _reach(T, seed):
    """2 次元の速度（AR(1)、係数 0.9）。40 個のニューロンが余弦チューニング（発火率 10 + 8 v·d Hz）でポアソン発火、50 ms ごとに数える。"""
    rng = np.random.default_rng(seed)
    v = np.zeros((T, 2))
    for t in range(1, T):
        v[t] = 0.9 * v[t - 1] + 0.1 * rng.normal(0, 3, 2)
    pd = np.random.default_rng(100).uniform(0, 2 * np.pi, N)
    D = np.c_[np.cos(pd), np.sin(pd)]
    return v, rng.poisson(np.clip(10 + 8 * v @ D.T, 0, None) * DT), D


def test_motor_decoders():
    """学習 6000 区間（5 分）、テスト 3000 区間。速度の復号の R² は、集団ベクトル 0.631、線形回帰（今の区間のみ）0.725、
    ウィーナーフィルタ（過去 5 区間）0.813、カルマンフィルタ 0.818。"""
    v, s, _ = _reach(6000, 0)
    vt, st, D = _reach(3000, 1)
    pv = ((st / DT - 10) / 8) @ D * (2 / N)
    W = np.linalg.lstsq(np.c_[np.ones(len(s)), s], v, rcond=None)[0]
    ols = np.c_[np.ones(len(st)), st] @ W
    W2 = np.linalg.lstsq(_lag(s), v[LAGS - 1:], rcond=None)[0]
    A = np.linalg.lstsq(v[:-1], v[1:], rcond=None)[0].T
    Wn = np.cov((v[1:] - v[:-1] @ A.T).T)
    Hc = np.linalg.lstsq(np.c_[v, np.ones(len(v))], s, rcond=None)[0]
    H, c = Hc[:2].T, Hc[2]
    Qn = np.cov((s - v @ H.T - c).T)
    m, P, out = np.zeros(2), np.eye(2), []
    for y in st:
        m, P = A @ m, A @ P @ A.T + Wn
        K = P @ H.T @ np.linalg.inv(H @ P @ H.T + Qn)
        m = m + K @ (y - H @ m - c)
        P = (np.eye(2) - K @ H) @ P
        out.append(m)
    got = [round(x, 3) for x in (_r2(pv, vt), _r2(ols, vt), _r2(_lag(st) @ W2, vt[LAGS - 1:]), _r2(np.array(out), vt))]
    assert got == [0.631, 0.725, 0.813, 0.818]


# ---------------- 2 項：発話デコーダ ----------------

K_PH = 10


def _speech():
    rng = np.random.default_rng(0)
    T = np.full((K_PH, K_PH), 0.01)
    for i in range(K_PH):
        T[i, rng.choice(K_PH, 3, replace=False)] += [0.5, 0.3, 0.15]
    T /= T.sum(1, keepdims=True)
    M = rng.normal(0, 1, (K_PH, 20)) * 0.4

    def seq(n, r):
        z = [r.integers(K_PH)]
        for _ in range(n - 1):
            z.append(r.choice(K_PH, p=T[z[-1]]))
        return np.array(z)

    ztr = seq(3000, np.random.default_rng(1))
    Xtr = M[ztr] + np.random.default_rng(2).normal(size=(3000, 20))
    zte = seq(2000, np.random.default_rng(3))
    Xte = M[zte] + np.random.default_rng(4).normal(size=(2000, 20))
    return ztr, Xtr, zte, Xte


def test_language_model_reduces_errors():
    """10 種類の音素の列（各音素の後に来やすい 3 つが決まっているマルコフ連鎖）。20 次元の神経特徴量から音素を判別する。
    区間ごとの線形判別の正答率 0.628（誤り 37.2 %）。学習データから推定した遷移確率と組み合わせたビタビ復号で 0.757（誤り 24.4 %）。"""
    ztr, Xtr, zte, Xte = _speech()
    P = LinearDiscriminantAnalysis().fit(Xtr, ztr).predict_proba(Xte)
    assert round(float(np.mean(P.argmax(1) == zte)), 3) == 0.628
    Th = np.ones((K_PH, K_PH))
    for a, b in zip(ztr[:-1], ztr[1:]):
        Th[a, b] += 1
    Th /= Th.sum(1, keepdims=True)
    prior = np.bincount(ztr, minlength=K_PH) / len(ztr)
    logE, lT = np.log(P / prior), np.log(Th)
    n = len(zte)
    dp, bp = np.log(prior) + logE[0], np.zeros((n, K_PH), int)
    for t in range(1, n):
        sc = dp[:, None] + lT
        bp[t] = sc.argmax(0)
        dp = sc.max(0) + logE[t]
    path = [int(dp.argmax())]
    for t in range(n - 1, 0, -1):
        path.append(int(bp[t][path[-1]]))
    acc = float(np.mean(np.array(path[::-1]) == zte))
    assert round(acc, 4) == 0.7565


def test_edit_distance():
    """単語誤り率は編集距離（置換・挿入・削除の最小回数）を正解の単語数で割る。「今日 は 晴れ」→「今日 晴れ です」は 2/3。"""
    def ed(a, b):
        d = list(range(len(b) + 1))
        for i, x in enumerate(a, 1):
            prev, d[0] = d[0], i
            for j, y in enumerate(b, 1):
                prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (x != y))
        return d[-1]
    assert ed(['今日', 'は', '晴れ'], ['今日', '晴れ', 'です']) == 2


# ---------------- 3 項：閉ループでの適応 ----------------


def test_drift_and_adaptation():
    """毎日、各ニューロンの好みの方向が標準偏差 0.25 rad で、基礎発火率が約 10 % ずつランダムに変わる（11 日間）。
    初日に 5 分で学習した固定のデコーダの R² は 0・5・10 日目で 0.808・0.704・0.645。その日の 30 秒だけで学習し直すと 0.681・0.732・0.733。
    前日までの統計を半分に減らして当日の 30 秒を足す適応的なデコーダは 0.808・0.779・0.794。"""
    rng = np.random.default_rng(0)
    pd, base = rng.uniform(0, 2 * np.pi, N), np.full(N, 10.0)
    days = []
    for d in range(11):
        if d > 0:
            pd = pd + rng.normal(0, 0.25, N)
            base = np.clip(base * np.exp(rng.normal(0, 0.1, N)), 2, None)
        days.append((pd.copy(), base.copy()))

    def data(d, T, seed):
        r = np.random.default_rng(seed)
        v = np.zeros((T, 2))
        for t in range(1, T):
            v[t] = 0.9 * v[t - 1] + 0.3 * r.normal(size=2)
        p, b = days[d]
        s = r.poisson(np.clip(b + 8 * v @ np.c_[np.cos(p), np.sin(p)].T, 0, None) * DT)
        return _lag(s), v[LAGS - 1:]

    ridge = lambda X, Y: np.linalg.solve(X.T @ X + np.eye(X.shape[1]), X.T @ Y)
    X0, Y0 = data(0, 6000, 1)
    W0 = ridge(X0, Y0)
    XtX, XtY = X0.T @ X0, X0.T @ Y0
    fixed, recal, ad = [], [], []
    for d in range(11):
        Xc, Yc = data(d, 600, 100 + d)
        Xt, Yt = data(d, 3000, 200 + d)
        fixed.append(round(_r2(Xt @ W0, Yt), 3))
        recal.append(round(_r2(Xt @ ridge(Xc, Yc), Yt), 3))
        if d > 0:
            XtX, XtY = 0.5 * XtX + Xc.T @ Xc, 0.5 * XtY + Xc.T @ Yc
        ad.append(round(_r2(Xt @ np.linalg.solve(XtX + np.eye(len(XtX)), XtY), Yt), 3))
    assert [fixed[i] for i in (0, 5, 10)] == [0.808, 0.704, 0.645]
    assert [recal[i] for i in (0, 5, 10)] == [0.681, 0.732, 0.733]
    assert [ad[i] for i in (0, 5, 10)] == [0.808, 0.779, 0.794]
    assert min(ad) > max(fixed[5:]) - 0.01 and min(ad[1:]) >= 0.777
