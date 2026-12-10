"""機械学習 8 章「自己教師あり学習」の講義の主張の検算（線形のモデルで実装）。"""
import math

import numpy as np
from scipy.linalg import subspace_angles
from scipy.special import logsumexp
from sklearn.linear_model import LogisticRegression

C, K, NOISE = 30, 3, 3.0
A_TRUE = np.random.default_rng(0).normal(size=(K, C))


def _infonce_bound(rho, d, N, reps, seed=0):
    """相関 ρ の d 次元ガウスの組 (x, y) で、最適な評価関数（真の対数密度比）を使った InfoNCE の値 log N − L の平均。"""
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(reps):
        x = rng.normal(size=(N, d))
        y = rho * x + math.sqrt(1 - rho**2) * rng.normal(size=(N, d))
        f = -((y[None] - rho * x[:, None]) ** 2).sum(-1) / (2 * (1 - rho**2)) + (y[None] ** 2).sum(-1) / 2
        L = -np.mean(np.diag(f) - logsumexp(f, axis=1))
        vals.append(math.log(N) - L)
    return float(np.mean(vals))


def _gen(n, rng, A=A_TRUE):
    Z = rng.normal(size=(n, K))
    return Z, Z @ A + NOISE * rng.normal(size=(n, C))


def _masked_fit(X, rng, frac=0.15, iters=30):
    """各試行の 15 % の成分を隠し、残りから低ランクモデル X ≈ ZB を交互最小二乗で当てはめる。隠した成分の予測誤差も返す。"""
    M = rng.random(X.shape) > frac
    B = rng.normal(size=(K, C))
    for _ in range(iters):
        Z = np.array([np.linalg.solve(B[:, m] @ B[:, m].T, B[:, m] @ x[m]) for x, m in zip(X, M)])
        B = np.array([np.linalg.lstsq(Z[M[:, c]], X[M[:, c], c], rcond=None)[0] for c in range(C)]).T
    Z = np.array([np.linalg.solve(B[:, m] @ B[:, m].T, B[:, m] @ x[m]) for x, m in zip(X, M)])
    return B, float(((Z @ B - X)[~M] ** 2).mean())


# ---------------- 1 項：対照学習 ----------------


def test_infonce_bounded_by_log_n():
    """相関 0.9 のガウスの組。真の相互情報量は d = 1 で 0.830、d = 5 で 4.152 nat。最適な評価関数の InfoNCE の推定値（log N − L）は
    d = 1：N = 4・16・64・256 で 0.545・0.765・0.804・0.826、d = 5：1.311・2.457・3.281・3.761（log N = 1.386・2.773・4.159・5.545 を超えない）。"""
    rho = 0.9
    assert round(-0.5 * math.log(1 - rho**2), 3) == 0.830 and round(-2.5 * math.log(1 - rho**2), 3) == 4.152
    est1 = [round(_infonce_bound(rho, 1, N, 200), 3) for N in (4, 16, 64, 256)]
    est5 = [round(_infonce_bound(rho, 5, N, 200), 3) for N in (4, 16, 64, 256)]
    assert est1 == [0.545, 0.765, 0.804, 0.826]
    assert est5 == [1.311, 2.457, 3.281, 3.761]
    for N, e in zip((4, 16, 64, 256), est5):
        assert e < math.log(N)


# ---------------- 2 項：マスク予測 ----------------


def test_masked_prediction_recovers_subspace():
    """30 チャネルが 3 次元の潜在変数で決まり、雑音の標準偏差 3（ラベルなし 2000 試行）。15 % を隠して低ランクモデルを当てはめると、
    隠した成分の 2 乗誤差は 10.10（チャネルの平均で答えると 11.73、雑音だけの下限 9.0）。学習した部分空間と真の部分空間の角度は 10.7°・5.4°・3.0°。"""
    _, Xu = _gen(2000, np.random.default_rng(1))
    B, err = _masked_fit(Xu, np.random.default_rng(2))
    assert round(err, 2) == 10.10 and round(float(Xu.var(0).mean()), 2) == 11.73
    ang = np.degrees(subspace_angles(B.T, A_TRUE.T))
    assert np.allclose(np.round(np.sort(ang)[::-1], 1), [10.7, 5.4, 3.0])


# ---------------- 3 項：事前学習と転移 ----------------


def test_pretrained_representation_helps_with_few_labels():
    """下流の課題：潜在変数の第 1 成分の符号を当てる（ラベル付き n 試行、テスト 5000、50 回の平均）。
    生の 30 チャネル：n = 10・20・50・200・1000 で 0.635・0.680・0.692・0.768・0.801。
    マスク予測で事前学習した 3 次元の表現：0.732・0.766・0.790・0.803・0.806。
    別の領域（潜在の構造が違うデータ）で事前学習した表現：0.510・0.510・0.518・0.533・0.543。"""
    _, Xu = _gen(2000, np.random.default_rng(1))
    B, _ = _masked_fit(Xu, np.random.default_rng(2))
    Q = np.linalg.qr(B.T)[0].T
    A_other = np.random.default_rng(5).normal(size=(K, C))
    _, Xo = _gen(2000, np.random.default_rng(6), A=A_other)
    Bo, _ = _masked_fit(Xo, np.random.default_rng(7))
    Qo = np.linalg.qr(Bo.T)[0].T

    def task(n, seed):
        r = np.random.default_rng(seed)
        Z, X = _gen(n, r)
        return X, (Z[:, 0] > 0).astype(int)

    Xt, yt = task(5000, 99)
    res = []
    for n in (10, 20, 50, 200, 1000):
        acc = []
        for s in range(50):
            X, y = task(n, s)
            if len(set(y)) < 2:
                continue
            f = lambda P: LogisticRegression(max_iter=1000).fit(X @ P.T, y).score(Xt @ P.T, yt)
            acc.append((f(np.eye(C)), f(Q), f(Qo)))
        res.append(tuple(np.round(np.mean(acc, 0), 3)))
    assert [r[0] for r in res] == [0.635, 0.68, 0.692, 0.768, 0.801]
    assert [r[1] for r in res] == [0.732, 0.766, 0.79, 0.803, 0.806]
    assert [r[2] for r in res] == [0.51, 0.51, 0.518, 0.533, 0.543]


def test_masked_subspace_matches_pca_and_signal_fraction():
    """2 項のデータで、信号の分散の割合は (11.73 − 9)/11.73 ≈ 0.23。マスク予測で学習した部分空間と、主成分分析の上位 3 成分の部分空間の角度は 4.5°・1.9°・1.5°（真の部分空間との角度より小さい）。"""
    _, Xu = _gen(2000, np.random.default_rng(1))
    v = float(Xu.var(0).mean())
    assert round((v - 9) / v, 2) == 0.23
    B, _ = _masked_fit(Xu, np.random.default_rng(2))
    Vt = np.linalg.svd(Xu - Xu.mean(0), full_matrices=False)[2]
    assert np.allclose(np.round(np.degrees(subspace_angles(B.T, Vt[:3].T)), 1), [4.5, 1.9, 1.5])
