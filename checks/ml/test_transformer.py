"""機械学習 7 章「Transformer」の講義の主張の検算（numpy で実装）。"""
import math

import numpy as np
import sympy as sp


def _softmax(z):
    z = z - z.max(-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(-1, keepdims=True)


def _attention(Q, K, V, mask=None):
    s = Q @ K.T / math.sqrt(Q.shape[-1])
    if mask is not None:
        s = np.where(mask, s, -np.inf)
    return _softmax(s) @ V


def _pe(T, d):
    t = np.arange(T)[:, None]
    w = 1 / 10000 ** (np.arange(0, d, 2) / d)
    P = np.zeros((T, d))
    P[:, 0::2] = np.sin(t * w)
    P[:, 1::2] = np.cos(t * w)
    return P


# ---------------- 1 項：注意機構 ----------------


def test_scaling_keeps_softmax_soft():
    """成分が標準正規の q, k の内積の分散は d（d = 4・64・512 で 4.0・63.3・511.5）。16 個のキーへの注意の重みのエントロピー（最大 ln 16 = 2.773）は
    √d で割らないと 1.746・0.418・0.139（最大の重みの平均 0.434・0.840・0.943）、割ると 2.375・2.360・2.358（0.238・0.246・0.246）。"""
    rng = np.random.default_rng(0)
    res = []
    for d in (4, 64, 512):
        q = rng.normal(size=(2000, d))
        k = rng.normal(size=(2000, 16, d))
        s = np.einsum('nd,nkd->nk', q, k)
        row = [round(float(s.var()), 1)]
        for sc in (1, math.sqrt(d)):
            p = _softmax(s / sc)
            row += [round(float(-(p * np.log(p + 1e-300)).sum(-1).mean()), 3), round(float(p.max(-1).mean()), 3)]
        res.append(row)
    assert res == [[4.0, 1.746, 0.434, 2.375, 0.238], [63.3, 0.418, 0.84, 2.36, 0.246], [511.5, 0.139, 0.943, 2.358, 0.246]]
    assert round(math.log(16), 3) == 2.773


def test_self_attention_permutation_equivariant():
    """位置符号化のない自己注意は、入力の並べ替えに対して同変（出力も同じように並べ替わる）。平均をとると並べ替えに不変。"""
    rng = np.random.default_rng(1)
    X = rng.normal(size=(10, 8))
    Wq, Wk, Wv = (rng.normal(size=(8, 8)) for _ in range(3))
    f = lambda X: _attention(X @ Wq, X @ Wk, X @ Wv)
    perm = rng.permutation(10)
    assert np.allclose(f(X[perm]), f(X)[perm])
    assert np.allclose(f(X[::-1]).mean(0), f(X).mean(0))


def test_transformer_block_parameters():
    """d = 512、MLP の中間 2048 の Transformer ブロックのパラメータ：注意 4(d² + d) = 1050624、MLP 2099712、層正規化 2048、計 3152384。"""
    d, h = 512, 2048
    attn = 4 * (d * d + d)
    mlp = d * h + h + h * d + d
    ln = 2 * 2 * d
    assert (attn, mlp, ln, attn + mlp + ln) == (1050624, 2099712, 2048, 3152384)


# ---------------- 2 項：位置符号化 ----------------


def test_sinusoidal_pe_relative_shift_is_rotation():
    """正弦波の位置符号化で、(sin ω(t+k), cos ω(t+k)) は (sin ωt, cos ωt) を角度 ωk 回転したもの（記号計算）。
    したがって PE(t)·PE(t+k) = Σ cos(ω_i k) は t によらない（d = 64 で確認）。"""
    w, t, k = sp.symbols('w t k', real=True)
    R = sp.Matrix([[sp.cos(w * k), sp.sin(w * k)], [-sp.sin(w * k), sp.cos(w * k)]])
    v = sp.Matrix([sp.sin(w * t), sp.cos(w * t)])
    shifted = sp.Matrix([sp.sin(w * (t + k)), sp.cos(w * (t + k))])
    assert sp.simplify(R * v - shifted) == sp.zeros(2, 1)
    P = _pe(200, 64)
    for kk in (1, 5, 30):
        dots = [P[tt] @ P[tt + kk] for tt in range(0, 150, 7)]
        wv = 1 / 10000 ** (np.arange(0, 64, 2) / 64)
        assert np.allclose(dots, np.cos(wv * kk).sum())


def test_pe_similarity_decreases_with_offset():
    """d = 64 の位置符号化の内積（自分自身で 32）は、ずれ 1・5・30・100 で 30.9・23.5・17.1・17.9。近いうちは単調に下がるが、遠くでは単調でない。"""
    wv = 1 / 10000 ** (np.arange(0, 64, 2) / 64)
    got = [round(float(np.cos(wv * k).sum()), 1) for k in (0, 1, 5, 30, 100)]
    assert got == [32.0, 30.9, 23.5, 17.1, 17.9]


# ---------------- 3 項：系列モデリング ----------------


def test_causal_mask_blocks_future():
    """因果マスクをかけた自己注意では、時刻 t の出力は t より後の入力を変えても変わらない。"""
    rng = np.random.default_rng(2)
    X = rng.normal(size=(12, 8))
    mask = np.tril(np.ones((12, 12), bool))
    out = _attention(X, X, X, mask)
    X2 = X.copy()
    X2[7:] = rng.normal(size=(5, 8))
    out2 = _attention(X2, X2, X2, mask)
    assert np.allclose(out[:7], out2[:7]) and not np.allclose(out[7:], out2[7:])


def test_retrieval_does_not_fade_with_distance():
    """系列の中の印のついた位置の値を、最後の位置から注意で取り出す。印のついた位置への重みは、内積の差 a に対して e^a/(e^a + T − 1)。
    a = 10 で T = 10・100・1000 のとき 1.000・0.996・0.957、a = 20 で T = 1000 でも 1.000。距離にはよらない。"""
    w = lambda a, T: math.exp(a) / (math.exp(a) + T - 1)
    assert [round(w(10, T), 3) for T in (10, 100, 1000)] == [1.0, 0.996, 0.957]
    assert round(w(20, 1000), 3) == 1.0
    rng = np.random.default_rng(3)
    for T, s in ((1000, 3), (1000, 990)):
        v = rng.choice([-1.0, 1.0], T)
        flag = np.zeros(T)
        flag[s] = 1
        K = np.c_[flag * 10 * math.sqrt(2), np.zeros(T)]
        q = np.array([[math.sqrt(2), 0.0]])   # √d = √2 で割ると内積の差がちょうど 10
        out = _attention(q, K, v[:, None])[0, 0]
        assert np.sign(out) == v[s] and abs(out) > 0.9


def test_complexity_counts():
    """長さ T = 1000（1 kHz で 1 秒）の注意行列は 1 ヘッドで 10⁶ 要素。T を 10 倍にすると 100 倍。"""
    assert 1000**2 == 10**6 and (10000**2) // (1000**2) == 100


def test_pe_slowest_period():
    """最も遅い成分の周期は 2π·10000^((d−2)/d)。d = 64 で約 47000（2π × 7499）。"""
    assert round(2 * math.pi * 10000 ** (62 / 64), -3) == 47000
