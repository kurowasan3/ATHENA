"""ne（神経工学）の問題の正解の再計算。"""
import math

KB = 1.380649e-23


def _disk_ratio(a, d):
    return (2 / a ** 2) * (math.sqrt(a * a + d * d) - d) * d


def _activation_zero(h):
    # 活性化関数 (2x² − h²)/(x² + h²)^{5/2} の零点を二分法で求める
    f = lambda x: 2 * x * x - h * h
    lo, hi = 0.0, h
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return lo


def _imbalance_steady(dq_nc, c_nf, rate, tau_s):
    v, step, dec = 0.0, dq_nc / c_nf, math.exp(-1 / rate / tau_s)
    for _ in range(10000):
        v = v * dec + step
    return v


def _wolpaw(n, p):
    return math.log2(n) + p * math.log2(p) + (1 - p) * math.log2((1 - p) / (n - 1))


NUMERIC = {
    "p.ne.recording.0001": lambda: 5e-9 / (4 * math.pi * 0.3 * 40e-6) * 1e6,
    "p.ne.recording.0002": lambda: (50 / 150) ** 2,
    "p.ne.recording.0003": lambda: 256 * 20e3 * 12 / 1e6,
    "p.ne.recording.0004": lambda: 1.533 * 10,
    "p.ne.interface.0001": lambda: 1 / (4 * 0.3 * 5e-6) / 1e3,
    "p.ne.interface.0002": lambda: math.degrees(-math.atan2(math.sin(0.8 * math.pi / 2), math.cos(0.8 * math.pi / 2))),
    "p.ne.interface.0003": lambda: math.sqrt(4 * KB * 310 * 1e6 * (5000 - 300)) * 1e6,
    "p.ne.interface.0004": lambda: (1 / 5e-12) / (1 / 5e-12 + 1 / 50e-12),
    "p.ne.electrode-design.0001": lambda: _disk_ratio(15, 20),
    "p.ne.electrode-design.0002": lambda: 2 * 384 * 0.5,
    "p.ne.electrode-design.0003": lambda: (170 * 20 ** 3) / (2.5 * 8 ** 3),
    "p.ne.frontend.0001": lambda: 20e-3 / 10 ** (90 / 20) * 1e6,
    "p.ne.frontend.0002": lambda: 15e-9 * math.sqrt(6000 - 300) * 1e6,
    "p.ne.frontend.0003": lambda: 8e-3 / 2 ** 12 / math.sqrt(12) * 1e6,
    "p.ne.frontend.0004": lambda: 1 / (2 * math.pi * 0.5 * 20e-12) / 1e9,
    "p.ne.frontend.0005": lambda: 128 * 25e3 / 1e6,
    "p.ne.stimulation.0001": lambda: 50 * (1 + 200 / 100) * 100 / 1000,
    "p.ne.stimulation.0002": lambda: _activation_zero(100),
    "p.ne.stimulation.0003": lambda: 10 ** ((1.85 + math.log10(0.01)) / 2),
    "p.ne.stimulation.0004": lambda: _imbalance_steady(0.05, 0.5, 50, 0.050),
    "p.ne.implant.0001": lambda: -(0.05 / 1e-11) * math.log(1 - 0.005 / 0.062) / 3.156e7,
    "p.ne.implant.0002": lambda: (lambda x: x / (1 + math.sqrt(1 + x)) ** 2)(0.1 ** 2 * 30 * 30),
    "p.ne.implant.0003": lambda: 0.020 / (4 * math.pi * 0.5 * 0.004),
    "p.ne.implant.0004": lambda: 10e6 * 50e-12 * 1e3,
    "p.ne.bci.0001": lambda: math.pi / (2 * 5) * 1000,
    "p.ne.bci.0002": lambda: _wolpaw(8, 0.85) * 60 / 3,
    "p.ne.bci.0003": lambda: 50 + 2 + 8 + 16.7,
}
