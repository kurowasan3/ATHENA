"""シミュレーション画面の本文・実験課題に書いた数値を、その実験の条件で計算し直して確かめる。

ブラウザと同じ JavaScript の結果を使う（JavaScript と SciPy の一致は test_sim_crosscheck.py で別に確かめている）。
"""

import os
import math

import pytest

from test_sim_crosscheck import HH_DEFAULTS, LIF_DEFAULTS, NODE, js

# CI では Node が無いときに黙って飛ばさず失敗させる（ATHENA_REQUIRE_NODE=1）
pytestmark = pytest.mark.skipif(NODE is None and not os.environ.get("ATHENA_REQUIRE_NODE"), reason="Node.js が必要")


def hh(**kw):
    return js("hh", {**HH_DEFAULTS, **kw})


def lif(**kw):
    return js("lif", {**LIF_DEFAULTS, **kw})


def thr(**kw):
    return js("hh-threshold", {**HH_DEFAULTS, **kw})


def near(x, y, tol):
    return x is not None and abs(x - y) <= tol


def test_hh_claims():
    # 実験 1：閾値（1 ms・0.5 ms・190 ms の刺激）
    t1 = thr(t_on=10, t_dur=1, t_max=50)["threshold"]
    t05 = thr(t_on=10, t_dur=0.5, t_max=50)["threshold"]
    tlong = thr(t_on=10, t_dur=190, t_max=200)["threshold"]
    assert near(t1, 6.92, 0.02) and near(t05, 13.3, 0.05) and near(tlong, 2.25, 0.02)
    assert near(t1 * 1, 6.9, 0.05) and near(t05 * 0.5, 6.6, 0.05)
    # 積（電荷）は刺激が長いほど大きい：0.1 ms で約 6.5、2 ms で約 7.7 nC/cm²
    q = [d * thr(t_on=10, t_dur=d, t_max=50)["threshold"] for d in (0.1, 0.5, 1, 2)]
    assert q == sorted(q) and near(q[0], 6.5, 0.05) and near(q[-1], 7.7, 0.05)
    # 静止時のコンダクタンス：K 約 0.37、漏れ 0.3 mS/cm²（電荷が逃げる経路）
    import hh_reference as ref
    n_rest = ref.steady(-65.0)["n"][0]
    assert near(36 * n_rest**4, 0.37, 0.005)
    # 長い刺激では閾値を超えても 1 回だけ（反復発火には実験 4 の強さが要る）
    assert all(hh(I_amp=I, t_dur=190, t_max=200)["count"] == 1 for I in (2.3, 3, 5))

    # 実験 2：Na コンダクタンス（10 μA/cm²・40 ms）
    a = hh(t_dur=40, t_max=60)
    b = hh(t_dur=40, t_max=60, g_Na=40)
    assert near(a["max_V"], 40, 0.5) and near(b["max_V"], 11, 0.5)
    assert near(a["spikes"][0]["time"], 11.9, 0.05) and near(b["spikes"][0]["time"], 13.4, 0.05)
    assert a["count"] == 3 and b["count"] == 1
    # 頂点では dV/dt = 0 なので、膜電位はコンダクタンスで重み付けした平均に等しい（実験 2 の考察）
    E_NA, E_K, E_L = 50.0, -77.0, -54.387
    for kw, I_ext in ((dict(t_dur=1, t_max=30), 0.0), (dict(t_dur=40, t_max=60), 10.0), (dict(t_dur=40, t_max=60, g_Na=40), 10.0)):
        pk = hh(**kw)["first_peak"]
        gna = kw.get("g_Na", 120) * pk["m"] ** 3 * pk["h"]
        gk = 36 * pk["n"] ** 4
        v_avg = (gna * E_NA + gk * E_K + 0.3 * E_L + I_ext) / (gna + gk + 0.3)
        assert near(pk["V"], v_avg, 0.2), (kw, pk["V"], v_avg)
    pk = hh(t_dur=1, t_max=30)["first_peak"]
    assert near(120 * pk["m"] ** 3 * pk["h"], 29, 0.5) and near(36 * pk["n"] ** 4, 2.5, 0.1)
    # さらに下げると「ついには発火しなくなる」
    assert hh(t_dur=40, t_max=60, g_Na=30)["count"] == 0

    # 実験 3：K コンダクタンス（1 ms の刺激と 190 ms の刺激）
    k18, k36, k72 = (hh(t_dur=1, t_max=40, g_K=g) for g in (18, 36, 72))
    assert near(k36["width"], 1.1, 0.06) and near(k18["width"], 1.5, 0.06)
    assert near(k36["max_V"], 39, 0.5) and near(k18["max_V"], 43, 0.5)
    assert k72["count"] == 0
    r18, r36 = (hh(t_dur=190, t_max=200, g_K=g)["rate_hz"] for g in (18, 36))
    assert near(r18, 86, 1) and near(r36, 68, 1)
    # ḡ_K 72：閾値は約 13 μA/cm²、静止電位は約 −67.3 mV に下がる（刺激前の 10 ms で到達）
    assert near(thr(t_on=10, t_dur=1, t_max=50, g_K=72)["threshold"], 13, 0.1)
    rest72 = js("hh", {**HH_DEFAULTS, "I_amp": 0, "g_K": 72, "t_max": 300}, 5)["V"]
    assert near(rest72[-1], -67.3, 0.05) and near(rest72[2], -67.3, 0.1)  # 末尾と t = 10 ms

    # 実験 4：f-I（490 ms の刺激）。反復発火の境目は約 6.26 μA/cm²（約 49 Hz）
    long = lambda I: hh(I_amp=I, t_dur=490, t_max=500)
    assert long(6)["count"] == 2 and long(6.2)["count"] == 3 and long(6.2)["rate_hz"] is None
    assert near(long(6.3)["rate_hz"], 52, 1) and near(long(6.5)["rate_hz"], 55, 1)
    lo, hi = 6.2, 6.3
    while hi - lo > 0.002:
        mid = (lo + hi) / 2
        if long(mid)["rate_hz"] is not None:
            hi = mid
        else:
            lo = mid
    assert near(hi, 6.26, 0.01) and near(long(hi)["rate_hz"], 49, 1.5)
    assert near(long(10)["rate_hz"], 68, 1) and near(long(20)["rate_hz"], 86, 1) and near(long(40)["rate_hz"], 109, 1)

    # 実験 5：各電流（1 ms の刺激、計算 30 ms）
    c = hh(t_dur=1, t_max=30)
    assert near(c["I_Na_min"], -790, 5) and near(c["I_K_max"], 820, 5)
    lo, hi = c["I_L_range"]
    assert near(lo, -6, 1) and near(hi, 28, 1.5)
    pk = c["first_peak"]
    assert near(pk["m"], 0.9, 0.01)  # 「m が約 0.9 まで開いていても」
    # Na 電流は立ち上がりで約 −425 → 頂点付近で約 −310 に弱まる → 再分極中に約 −790
    ext = c["I_Na_extrema"]
    assert len(ext) == 3
    assert near(ext[0]["I_Na"], -425, 5) and ext[0]["t"] < pk["t"]
    assert near(ext[1]["I_Na"], -310, 5) and abs(ext[1]["t"] - pk["t"]) < 0.1
    assert ext[2]["I_Na"] == c["I_Na_min"] and near(ext[2]["t"] - pk["t"], 0.8, 0.1) and near(ext[2]["V"], 0, 5)
    assert abs(c["I_K_max_t"] - c["I_Na_min_t"]) < 0.05  # K 電流の最大は「ほぼ同時」

    # 実験 1 の考察：閾値付近の遅れと中間的な応答（二分法で閾値を 1e-12 まで詰める）
    one = lambda I: hh(I_amp=I, t_dur=1, t_max=50)
    lo, hi = 6.90, 6.95
    while hi - lo > 1e-12:
        mid = (lo + hi) / 2
        if one(mid)["max_V"] > 0:
            hi = mid
        else:
            lo = mid
    assert near(one(10)["spikes"][0]["time"] - 10, 2.3, 0.05)
    assert near(one(lo + 1e-3)["spikes"][0]["time"] - 10, 7.4, 0.1)
    assert near(one(lo + 1e-7)["max_V"], 15, 2)  # 頂点が中間的な値
    assert one(lo - 1e-7)["max_V"] < -40
    peaks = [one(lo + d)["max_V"] for d in (1e-9, 1e-7, 1e-5, 1e-3)]
    assert peaks == sorted(peaks)  # 頂点の高さは電流に対して連続的に（単調に）変わる

    # 標準的な実験例
    sub = hh(I_amp=2, t_dur=80, t_max=100)
    assert sub["count"] == 0 and near(sub["max_V"], -60, 1)  # 「少し上がって落ち着く」
    reb = hh(I_amp=-5, t_on=5, t_dur=20, t_max=60)
    assert reb["count"] == 1 and 25 < reb["spikes"][0]["time"] < 35  # 解放の「直後」に 1 回
    # 仕組み（LIF 解説の実験 3）：過分極の間に h が増え n が減る
    g = js("hh", {**HH_DEFAULTS, "I_amp": -5, "t_on": 5, "t_dur": 20, "t_max": 60}, at=[4.99, 24.99])["at"]
    assert g[1]["h"] > g[0]["h"] + 0.1 and g[1]["n"] < g[0]["n"] - 0.03

    # LIF 画面の比較グラフ（1 刻みの f-I）：6 では続かず、7 で約 58 Hz
    assert hh(I_amp=6, t_dur=490, t_max=500)["rate_hz"] is None
    assert near(hh(I_amp=7, t_dur=490, t_max=500)["rate_hz"], 58, 1)


def test_lif_claims():
    assert lif()["rheobase"] == pytest.approx(1.5)
    full = lambda **kw: lif(t_on=0, t_dur=2000, t_max=2000, dt=1, **kw)["rate_hz"]
    # 実験 1
    assert near(full(I_amp=1.6), 33.6, 0.05) and near(full(I_amp=2), 63.0, 0.05)
    assert lif(I_amp=1.49)["count"] == 0
    # 実験 2
    assert near(full(I_amp=2, tau_m=20), 33.6, 0.05)
    assert lif(tau_m=20)["rheobase"] == pytest.approx(1.5)
    # 実験 3
    assert lif(V_th=-45)["rheobase"] == pytest.approx(2.0)
    assert near(full(I_amp=3), 112.0, 0.05) and near(full(I_amp=3, V_th=-45), 77.0, 0.05)
    # 実験 4
    assert near(full(I_amp=5), 179.6, 0.05) and near(full(I_amp=5, t_ref=5), 116.7, 0.05)
    assert full(I_amp=20, t_ref=5) < 200
    # HH 解説の実験 4：LIF の f-I 曲線は始まりで傾きが無限大（差分の傾きが ε → 0 で増え続ける）
    slopes = [full(I_amp=1.5 + 2 * e) / e - full(I_amp=1.5 + e) / e for e in (1e-2, 1e-3, 1e-4)]
    assert slopes[0] < slopes[1] < slopes[2]
    # 実験 3 の考察：LIF でも閾値電流は刺激の長さで変わる（1 ms で約 15.8、20 ms で約 1.7 nA）。解析解とも一致
    def lif_threshold(d):
        lo, hi = 0.0, 20.0
        while hi - lo > 1e-3:
            mid = (lo + hi) / 2
            if lif(I_amp=mid, t_on=10, t_dur=d, t_max=60)["count"] > 0:
                hi = mid
            else:
                lo = mid
        return hi
    for d, expect in ((1, 15.8), (20, 1.7)):
        analytic = 15 / (10 * (1 - math.exp(-d / 10)))
        assert near(lif_threshold(d), analytic, 2e-3) and near(analytic, expect, 0.05)
    # 過分極からの解放では LIF は発火しない
    assert lif(I_amp=-5, t_on=5, t_dur=20, t_max=60)["count"] == 0
    # 強い入力と長い不応期の例：10 nA・5 ms で約 151 Hz
    assert near(full(I_amp=10, t_ref=5), 151, 0.5)
    # 既定値は細胞全体の膜容量 1 nF に当たる（τ_m / R_in = 10 ms / 10 MΩ）
    assert LIF_DEFAULTS["tau_m"] / LIF_DEFAULTS["R_m"] == 1.0
    # 既定（約 63 Hz）
    assert near(lif()["rate_hz"], 63, 1)
    # 不応期 0 なら、強い入力で 1/t_ref の上限はない
    assert full(I_amp=20, t_ref=0) > 200
