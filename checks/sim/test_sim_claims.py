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

    # 実験 2：Na コンダクタンス（10 μA/cm²・40 ms）
    a = hh(t_dur=40, t_max=60)
    b = hh(t_dur=40, t_max=60, g_Na=40)
    assert near(a["max_V"], 40, 0.5) and near(b["max_V"], 11, 0.5)
    assert near(a["spikes"][0]["time"], 11.9, 0.05) and near(b["spikes"][0]["time"], 13.4, 0.05)
    assert a["count"] == 3 and b["count"] == 1

    # 実験 3：K コンダクタンス（1 ms の刺激と 190 ms の刺激）
    k18, k36, k72 = (hh(t_dur=1, t_max=40, g_K=g) for g in (18, 36, 72))
    assert near(k36["width"], 1.1, 0.06) and near(k18["width"], 1.5, 0.06)
    assert near(k36["max_V"], 39, 0.5) and near(k18["max_V"], 43, 0.5)
    assert k72["count"] == 0
    r18, r36 = (hh(t_dur=190, t_max=200, g_K=g)["rate_hz"] for g in (18, 36))
    assert near(r18, 86, 1) and near(r36, 68, 1)

    # 実験 4：f-I（490 ms の刺激）
    long = lambda I: hh(I_amp=I, t_dur=490, t_max=500)
    assert long(6)["count"] <= 2
    assert near(long(6.5)["rate_hz"], 55, 1)
    assert near(long(10)["rate_hz"], 68, 1) and near(long(20)["rate_hz"], 86, 1) and near(long(40)["rate_hz"], 109, 1)

    # 実験 5：各電流（1 ms の刺激、計算 30 ms）
    c = hh(t_dur=1, t_max=30)
    assert near(c["I_Na_min"], -790, 20) and near(c["I_K_max"], 840, 20)
    lo, hi = c["I_L_range"]
    assert near(lo, -6, 1) and near(hi, 28, 1.5)

    # 標準的な実験例
    assert hh(I_amp=2, t_dur=80, t_max=100)["count"] == 0
    assert hh(I_amp=-5, t_on=5, t_dur=20, t_max=60)["count"] >= 1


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
    # 既定（約 63 Hz）
    assert near(lif()["rate_hz"], 63, 1)
    # 不応期 0 なら、強い入力で 1/t_ref の上限はない
    assert full(I_amp=20, t_ref=0) > 200
