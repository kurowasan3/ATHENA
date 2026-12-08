"""シミュレーションの独立検算：ブラウザと同じ JavaScript の結果を、別の方法で計算した Python の結果と照合する。

- HH：SciPy の solve_ivp（LSODA、rtol 1e-9）で、刺激の不連続点で区間を分けて積分した結果と比べる
- LIF：solve_ivp のイベント検出でスパイクを見つける別実装、および発火頻度の解析解と比べる
"""

import os
import json
import math
import shutil
import subprocess

import numpy as np
import pytest
from scipy.integrate import solve_ivp

import hh_reference as hh
from conftest import ROOT

NODE = shutil.which("node")
# CI では Node が無いときに黙って飛ばさず失敗させる（ATHENA_REQUIRE_NODE=1）
pytestmark = pytest.mark.skipif(NODE is None and not os.environ.get("ATHENA_REQUIRE_NODE"), reason="Node.js が必要")

HH_DEFAULTS = dict(I_amp=10, t_on=10, t_dur=40, C_m=1, V0=-65, g_Na=120, g_K=36, g_L=0.3, t_max=100, dt=0.01)
LIF_DEFAULTS = dict(I_amp=2, t_on=20, t_dur=160, tau_m=10, R_m=10, E_L=-65, V_th=-50, V_reset=-65, t_ref=2, t_max=200, dt=0.1)


def js(model, params, sample_ms=0.5):
    out = subprocess.run(
        [NODE, str(ROOT / "scripts" / "sim-dump.mjs"), json.dumps({"model": model, "params": params, "sample_ms": sample_ms})],
        capture_output=True, text=True, check=True, cwd=ROOT,
    )
    return json.loads(out.stdout)


# ---------------- HH ----------------

def py_hh(p, sample_ms=0.5):
    """Python 側の HH：刺激の不連続点で区間を分け、LSODA で高精度に積分する。"""
    def rhs(t, y, I):
        v, m, h, n = y
        r = hh.rates(v)
        i_ion = p["g_Na"] * m**3 * h * (v - hh.E_NA) + p["g_K"] * n**4 * (v - hh.E_K) + p["g_L"] * (v - hh.E_L)
        return [(I - i_ion) / p["C_m"], r["a_m"] * (1 - m) - r["b_m"] * m, r["a_h"] * (1 - h) - r["b_h"] * h, r["a_n"] * (1 - n) - r["b_n"] * n]

    s = hh.steady(p["V0"])
    y = [p["V0"], s["m"][0], s["h"][0], s["n"][0]]
    edges = sorted({0.0, min(p["t_on"], p["t_max"]), min(p["t_on"] + p["t_dur"], p["t_max"]), p["t_max"]})
    ts, vs = [], []
    grid = np.arange(0, p["t_max"] + 1e-9, sample_ms)
    for a, b in zip(edges[:-1], edges[1:]):
        if b <= a:
            continue
        I = p["I_amp"] if p["t_on"] <= a < p["t_on"] + p["t_dur"] else 0.0
        g = grid[(grid >= a) & (grid <= b)]
        sol = solve_ivp(rhs, [a, b], y, args=(I,), method="LSODA", rtol=1e-9, atol=1e-11, max_step=0.01, dense_output=True)
        y = sol.y[:, -1]
        ts.append(sol.t)
        vs.append(sol.y[0])
        if len(g):
            pass
    t = np.concatenate(ts)
    v = np.concatenate(vs)
    # 0 mV を上向きに横切る時刻（線形補間）
    idx = np.where((v[:-1] < 0) & (v[1:] >= 0))[0]
    spikes = [t[i] + (t[i + 1] - t[i]) * (0 - v[i]) / (v[i + 1] - v[i]) for i in idx]
    peaks = []
    for k, i in enumerate(idx):
        j = idx[k + 1] if k + 1 < len(idx) else len(v)
        peaks.append(float(np.max(v[i:j])))
    vg = np.interp(grid, t, v)
    return grid, vg, spikes, peaks


HH_SCENARIOS = {
    "標準（10 μA/cm²・40 ms）": {},
    "閾値下（2 μA/cm²）": dict(I_amp=2),
    "反復発火の始まり（6.5 μA/cm²・長い刺激）": dict(I_amp=6.5, t_dur=290, t_max=300),
    "パラメータ変更（ḡ_Na 80・ḡ_K 50・C_m 1.5・V0 −70・15 μA/cm²）": dict(g_Na=80, g_K=50, C_m=1.5, V0=-70, I_amp=15),
    "過分極からの解放（−5 μA/cm²）": dict(I_amp=-5, t_on=5, t_dur=20, t_max=60),
}


@pytest.mark.parametrize("name", list(HH_SCENARIOS))
def test_hh_matches_scipy(name):
    p = {**HH_DEFAULTS, **HH_SCENARIOS[name]}
    j = js("hh", p, 0.5)
    assert j["ok"], j
    grid, v_py, spikes_py, peaks_py = py_hh(p, 0.5)
    spikes_js = [s["time"] for s in j["spikes"]]
    # 1. スパイクの数・時刻・頂点
    assert len(spikes_js) == len(spikes_py), f"スパイク数 JS {len(spikes_js)} / Python {len(spikes_py)}"
    for a, b in zip(spikes_js, spikes_py):
        assert abs(a - b) < 0.02, f"スパイク時刻 JS {a:.4f} / Python {b:.4f} ms"
    for s, b in zip(j["spikes"], peaks_py):
        assert abs(s["peak"] - b) < 0.3, f"頂点 JS {s['peak']:.3f} / Python {b:.3f} mV"
    # 2. 膜電位の時間経過（スパイクの前後 1 ms を除いた全点）
    v_js = np.array(j["V"][: len(grid)])
    t = grid[: len(v_js)]
    mask = np.ones_like(t, dtype=bool)
    for s in spikes_py:
        mask &= np.abs(t - s) > 1.0
    err = np.max(np.abs(v_js[mask] - v_py[: len(v_js)][mask]))
    assert err < 0.05, f"膜電位の最大差 {err:.4f} mV"


def test_hh_stability_guard_matches_scipy():
    """Δt を大きく指定しても自動で下げられ、結果は高精度の解と一致する。"""
    p = {**HH_DEFAULTS, "g_Na": 300, "dt": 0.05, "t_max": 40}
    j = js("hh", p)
    assert j["ok"] and j["dt_used"] < 0.05
    _, _, spikes_py, _ = py_hh(p)
    assert len(j["spikes"]) == len(spikes_py)
    for s, b in zip(j["spikes"], spikes_py):
        assert abs(s["time"] - b) < 0.02


# ---------------- LIF ----------------

def py_lif(p):
    """Python 側の LIF：solve_ivp のイベント検出で閾値到達を見つける（JS の解析解とは別の方法）。"""
    def current(t):
        return p["I_amp"] if p["t_on"] <= t < p["t_on"] + p["t_dur"] else 0.0

    edges = sorted({p["t_on"], p["t_on"] + p["t_dur"], p["t_max"]})
    t, v, spikes = 0.0, p["E_L"], []
    while t < p["t_max"] - 1e-9:
        nxt = min([e for e in edges if e > t + 1e-12] + [p["t_max"]])
        I = current(t)

        def rhs(_t, y):
            return [(-(y[0] - p["E_L"]) + p["R_m"] * I) / p["tau_m"]]

        def hit(_t, y):
            return y[0] - p["V_th"]

        hit.terminal, hit.direction = True, 1
        sol = solve_ivp(rhs, [t, nxt], [v], events=hit, rtol=1e-12, atol=1e-12)
        if sol.t_events[0].size:
            ts = float(sol.t_events[0][0])
            spikes.append(ts)
            t = min(ts + p["t_ref"], p["t_max"])
            v = p["V_reset"]
            # 不応期が刺激の境目をまたぐ場合も、V_reset のまま進める
        else:
            t, v = nxt, float(sol.y[0, -1])
    return spikes


LIF_SCENARIOS = {
    "標準（2 nA）": {},
    "強い入力（8 nA・不応期 5 ms）": dict(I_amp=8, t_ref=5),
    "膜時定数 30 ms": dict(tau_m=30, I_amp=2.5),
    "閾値 −45 mV・リセット −70 mV": dict(V_th=-45, V_reset=-70, I_amp=3),
    "レオベース直下（1.49 nA）": dict(I_amp=1.49),
}


@pytest.mark.parametrize("name", list(LIF_SCENARIOS))
def test_lif_matches_event_detection(name):
    p = {**LIF_DEFAULTS, **LIF_SCENARIOS[name]}
    j = js("lif", p)
    assert j["ok"], j
    py = py_lif(p)
    assert len(j["spikes"]) == len(py), f"スパイク数 JS {len(j['spikes'])} / Python {len(py)}"
    for a, b in zip(j["spikes"], py):
        assert abs(a - b) < 1e-6, f"スパイク時刻 JS {a} / Python {b}"


@pytest.mark.parametrize("I", [1.6, 2.0, 4.0, 10.0])
def test_lif_rate_matches_analytic(I):
    p = {**LIF_DEFAULTS, "I_amp": I, "t_on": 0, "t_dur": 2000, "t_max": 2000, "dt": 1}
    j = js("lif", p)
    v_inf = p["E_L"] + p["R_m"] * I
    expected = 1000 / (p["t_ref"] + p["tau_m"] * math.log((v_inf - p["V_reset"]) / (v_inf - p["V_th"])))
    assert abs(j["rate_hz"] - expected) < 1e-6 * expected
