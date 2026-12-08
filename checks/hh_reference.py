"""HH モデルの参照実装（SciPy の solve_ivp を高精度で使う）。講義中の数値はこれと照合する。"""

import numpy as np
from scipy.integrate import solve_ivp

C_M, G_NA, G_K, G_L = 1.0, 120.0, 36.0, 0.3
E_NA, E_K, E_L = 50.0, -77.0, -54.387


def vtrap(x, y):
    u = x / y
    return y * (1 + u / 2) if abs(u) < 1e-6 else x / (1 - np.exp(-u))


def rates(v):
    return {
        "a_n": 0.01 * vtrap(v + 55, 10),
        "b_n": 0.125 * np.exp(-(v + 65) / 80),
        "a_m": 0.1 * vtrap(v + 40, 10),
        "b_m": 4 * np.exp(-(v + 65) / 18),
        "a_h": 0.07 * np.exp(-(v + 65) / 20),
        "b_h": 1 / (1 + np.exp(-(v + 35) / 10)),
    }


def steady(v):
    r = rates(v)
    return {
        x: (r[f"a_{x}"] / (r[f"a_{x}"] + r[f"b_{x}"]), 1 / (r[f"a_{x}"] + r[f"b_{x}"]))
        for x in "mhn"
    }


def ionic_current(v, m, h, n):
    return G_NA * m**3 * h * (v - E_NA) + G_K * n**4 * (v - E_K) + G_L * (v - E_L)


def rhs(t, y, current):
    v, m, h, n = y
    r = rates(v)
    return [
        (current(t) - ionic_current(v, m, h, n)) / C_M,
        r["a_m"] * (1 - m) - r["b_m"] * m,
        r["a_h"] * (1 - h) - r["b_h"] * h,
        r["a_n"] * (1 - n) - r["b_n"] * n,
    ]


def simulate(i_amp, t_max=500.0, t_on=10.0):
    s = steady(-65.0)
    y0 = [-65.0, s["m"][0], s["h"][0], s["n"][0]]
    sol = solve_ivp(
        rhs, [0, t_max], y0, args=(lambda t: i_amp if t >= t_on else 0.0,),
        max_step=0.02, rtol=1e-8, atol=1e-10,
    )
    return sol.t, sol.y[0]


def spike_times(t, v):
    idx = np.where((v[:-1] < 0) & (v[1:] >= 0))[0]
    return t[idx]
