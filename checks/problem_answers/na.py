"""na（神経解剖・生理）の問題の正解の再計算。"""
import math
from math import comb

import numpy as np

RTF37 = 8.314462618 * 310.15 / 96485.33212 * 1e3


def _ghk(pk, pna, pcl):
    ko, ki, nao, nai, clo, cli = 5, 140, 145, 12, 110, 10
    return RTF37 * math.log((pk * ko + pna * nao + pcl * cli) / (pk * ki + pna * nai + pcl * clo))


def _cover(n, p):
    return 2 ** (1 - p) * sum(comb(p - 1, k) for k in range(n))


def _ei_freq(wee, wei, wie, wii, te, ti):
    j = np.array([[(wee - 1) / te, -wei / te], [wie / ti, -(1 + wii) / ti]])
    ev = np.linalg.eigvals(j)
    assert np.all(ev.real < 0)
    return abs(ev[0].imag) / (2 * math.pi)


def _csd_mid():
    phi = np.array([0, -0.2, -0.5, -0.2, 0]) * 1e-3
    h = 50e-6
    csd = -0.3 * (phi[2:] - 2 * phi[1:-1] + phi[:-2]) / h ** 2
    return csd[1] * 1e-9 * 1e6


NUMERIC = {
    "p.na.cells.0001": lambda: math.pi * 2 * 4000,
    "p.na.cells.0002": lambda: 30e3 / (3e4 * 1e-8) / 1e6,
    "p.na.cells.0003": lambda: 600 / 200,
    "p.na.excitability.0001": lambda: RTF37 * math.log(4 / 150),
    "p.na.excitability.0002": lambda: _ghk(1, 0.04, 0.45),
    "p.na.excitability.0003": lambda: math.sqrt(2e4 * 4e-4 / (4 * 100)) * 1e4,
    "p.na.excitability.0004": lambda: 1.5e-3 / 25e-6,
    "p.na.synapse.0001": lambda: (1 - 0.2) ** 8,
    "p.na.synapse.0002": lambda: 0.4 * math.sqrt(8 * 0.2 * 0.8),
    "p.na.synapse.0003": lambda: 0.7 ** 4,
    "p.na.synapse.0004": lambda: 200 / (200 + 800),
    "p.na.brain.0001": lambda: _cover(10, 15),
    "p.na.spinal.0001": lambda: (0.9 / 75 + 0.9 / 55) * 1e3 + 2,
    "p.na.spinal.0002": lambda: 0.30 / 5.5e-3,
    "p.na.spinal.0003": lambda: math.pi / (2 * 0.040),
    "p.na.sensory.0001": lambda: math.log(100) / math.log(1.05),
    "p.na.sensory.0002": lambda: 165.4 * (10 ** (2.1 * 0.75) - 0.88),
    "p.na.sensory.0003": lambda: 0.0875 / 343 * (math.pi / 6 + math.sin(math.pi / 6)) * 1e6,
    "p.na.motor.0001": lambda: 22 - (30 + 4 - 1) / 2,
    "p.na.motor.0002": lambda: (1 - 0.15) ** 10,
    "p.na.plasticity.0001": lambda: 1 / (1 + 1 / 3.57 * math.exp(-0.062 * -30)),
    "p.na.plasticity.0002": lambda: 5 * 20 * (0.01 * 0.020 - 0.011 * 0.020),
    "p.na.plasticity.0003": lambda: float(np.linalg.eigvalsh(np.array([[1, 0.3], [0.3, 1]]))[0]),
    "p.na.circuits.0001": _csd_mid,
    "p.na.circuits.0002": lambda: _ei_freq(1.5, 2, 2, 1, 0.010, 0.005),
    "p.na.circuits.0003": lambda: 2e-7 / (4 * math.pi * 0.33 * 0.04 ** 2) * 1e6,
}
