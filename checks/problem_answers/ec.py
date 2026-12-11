"""ec（電子工学）の問題の正解の再計算。"""
import math

from scipy.stats import norm

KB, Q = 1.380649e-23, 1.602176634e-19


def _ut(t):
    return KB * t / Q


def _routh_kmax():
    # s³ + 5s² + 6s + K の根の実部が負になる K の上限を、根を直接計算して二分法で求める
    import numpy as np
    stable = lambda k: np.all(np.roots([1, 5, 6, k]).real < 0)
    lo, hi = 1.0, 100.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if stable(mid) else (lo, mid)
    return lo


def _nef(v, bw, i, t=300):
    return v * math.sqrt(2 * i / (math.pi * _ut(t) * 4 * KB * t * bw))


NUMERIC = {
    "p.ec.semiconductor.0001": lambda: _ut(310) * 1e3,
    "p.ec.semiconductor.0002": lambda: _ut(300) * math.log(1e17 * 1e16 / 1e10 ** 2),
    "p.ec.semiconductor.0003": lambda: 1 / (1.3 * _ut(310)),
    "p.ec.semiconductor.0004": lambda: math.sqrt(KB * 300 / 5e-12) * 1e6,
    "p.ec.digital.0001": lambda: 0.2 * 200e-12 * 0.8 ** 2 * 50e6 * 1e3,
    "p.ec.digital.0002": lambda: 1e3 / (0.15 + 3.2 + 0.15),
    "p.ec.digital.0003": lambda: 64e6 / (16 * 20e3),
    "p.ec.analog.0001": lambda: 25 / 0.05,
    "p.ec.analog.0002": lambda: 2000 / (1 + 2000 * 0.01),
    "p.ec.analog.0003": lambda: 2e6 / 50 / 1e3,
    "p.ec.analog.0004": lambda: 20 * math.log10((2 + 0.001) / 0.001),
    "p.ec.adc.0001": lambda: 6.02 * 14 + 1.76,
    "p.ec.adc.0002": lambda: (68 - 1.76) / 6.02,
    "p.ec.adc.0003": lambda: 2e-6 / (2 ** 10 * 20e3) * 1e15,
    "p.ec.adc.0004": lambda: math.log2(256 / 64) * (2 * 2 + 1) * 3,
    "p.ec.lna.0001": lambda: _nef(3e-6, 7e3, 4e-6),
    "p.ec.lna.0002": lambda: math.sqrt((20e-9) ** 2 * ((100 - 1) + 500 * math.log(100 / 1))) * 1e6,
    "p.ec.lowpower.0001": lambda: 1 / (1.4 * 0.02585) * 2 / (1 + math.sqrt(1 + 4 * 4)),
    "p.ec.lowpower.0002": lambda: 2.5 ** 2 * math.pi * _ut(300) * 4 * KB * 300 * 5e3 / (2 * (2e-6) ** 2) * 1e6,
    "p.ec.lowpower.0003": lambda: math.hypot(2.5, 1.5),
    "p.ec.lowpower.0004": lambda: 2.5 ** 2 * 0.6,
    "p.ec.wireless.0001": lambda: norm.sf(math.sqrt(2 * 10 ** 0.7)),
    "p.ec.wireless.0002": lambda: 25 / (1 + math.sqrt(26)) ** 2,
    "p.ec.wireless.0003": lambda: 100 / math.log2(1 + 10 ** 1.5),
    "p.ec.wireless.0004": lambda: -174 + 10 * math.log10(2e5),
    "p.ec.control.0001": lambda: 100 * math.exp(-math.pi * 0.4 / math.sqrt(1 - 0.16)),
    "p.ec.control.0002": _routh_kmax,
    "p.ec.control.0003": lambda: abs(complex(-3, 3)) ** 2,
    "p.ec.robotics.0001": lambda: 0.30 * math.cos(math.radians(30)) + 0.25 * math.cos(math.radians(75)),
    "p.ec.robotics.0002": lambda: 0.30 * 0.25 * math.sin(math.radians(45)),
    "p.ec.robotics.0003": lambda: max((30 * t ** 2 - 60 * t ** 3 + 30 * t ** 4) for t in [i / 10000 for i in range(10001)]) * 0.3 / 0.6,
    "p.ec.robotics.0004": lambda: 300 * 2e4 / (300 + 2e4) * 0.02,
}
