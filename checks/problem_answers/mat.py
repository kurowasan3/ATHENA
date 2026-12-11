"""mat（材料）の問題の正解の再計算。"""
import math

R, F, KB_EV = 8.314462618, 96485.33212, 8.617333262e-5
RTF37 = R * 310.15 / F


def _shell_ratio(a, thick, s_shell, s0):
    b = a + thick
    with_layer = (1 / s_shell) * (1 / a - 1 / b) + (1 / s0) * (1 / b)
    return with_layer / ((1 / s0) * (1 / a))


def _inflammation(t, tau=5.0, ct=0.3, i0=1.0, dt=1e-4):
    # 解析解ではなく数値積分でも確かめる
    i = i0
    for _ in range(int(round(t / dt))):
        i += dt * (-i / tau + ct / tau)
    assert abs(i - (ct + (i0 - ct) * math.exp(-t / tau))) < 1e-4
    return ct + (i0 - ct) * math.exp(-t / tau)


NUMERIC = {
    "p.mat.electrochem.0001": lambda: RTF37 / 2 * math.log(100) * 1e3,
    "p.mat.electrochem.0002": lambda: 50e-9 / F * 1e12,
    "p.mat.electrochem.0003": lambda: 0.80 * math.sqrt(0.15 / 0.01),
    "p.mat.electrochem.0004": lambda: math.exp(0.5 * 0.030 / RTF37) - math.exp(-0.5 * 0.030 / RTF37),
    "p.mat.electrochem.0005": lambda: RTF37 / 0.5e-6 / 1e3,
    "p.mat.electrodes.0001": lambda: 25 * (0.4 - (-0.6)) + 150,
    "p.mat.electrodes.0002": lambda: 40 * math.pi * (7.5e-4) ** 2 * 0.5e-4 * 1e9,
    "p.mat.electrodes.0003": lambda: 0.3e-9 * 300 * 1e9,
    "p.mat.biocompat.0001": lambda: 3 * 2.5e9 * (100e-6 * (10e-6) ** 3 / 12) * 10e-6 / (2e-3) ** 3 * 1e6,
    "p.mat.biocompat.0002": lambda: math.log10(170e9 / 1e3),
    "p.mat.corrosion.0001": lambda: 0.2e-6 * 195.08 / (2 * F * 21.45) * 3.156e7 * 1e4,
    "p.mat.corrosion.0002": lambda: (20e-4) ** 2 / (6 * 5e-10),
    "p.mat.corrosion.0003": lambda: math.exp(0.8 / KB_EV * (1 / 310.15 - 1 / 350.15)),
    "p.mat.corrosion.0004": lambda: 200 * (-math.log(0.9)) ** (1 / 1.5),
    "p.mat.tissue.0001": lambda: 6e4 * 4 / 3 * math.pi * 0.05 ** 3,
    "p.mat.tissue.0002": lambda: _shell_ratio(10, 30, 0.06, 0.3),
    "p.mat.tissue.0003": lambda: 20 / 50,
    "p.mat.tissue.0004": lambda: _inflammation(10),
    "p.mat.surface.0001": lambda: math.sqrt(50e-9 * 1.5 / (2 * 2 * math.pi * 400 * 0.2)) * 1e6,
    "p.mat.surface.0002": lambda: (20e-6) ** 2 / 1e-16 / 86400,
    "p.mat.surface.0003": lambda: 20 * 30 / 1000,
    "p.mat.chronic.0001": lambda: 0.8 * math.exp(-24 / 36),
    "p.mat.chronic.0002": lambda: 30 * math.log(2),
    "p.mat.chronic.0003": lambda: 12 * 20 / 60,
}
