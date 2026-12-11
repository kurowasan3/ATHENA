"""cn（神経内科・脳神経外科）の問題の正解の再計算。"""
import math

from scipy.stats import norm


def _post(pre, lr):
    o = pre / (1 - pre) * lr
    return o / (1 + o)


def _decrement(mean, sd, p, n):
    f = lambda k: norm.sf((1 / (1 - p) ** (k - 1) - mean) / sd)
    return (1 - f(n) / f(1)) * 100


def _sample_size(p1, p2):
    za, zb = norm.ppf(0.975), norm.ppf(0.8)
    return (za + zb) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p1 - p2) ** 2


NUMERIC = {
    "p.cn.exam.0001": lambda: _post(0.1, 0.9 / (1 - 0.8)),
    "p.cn.exam.0002": lambda: _post(0.3, (1 - 0.9) / 0.8),
    "p.cn.stroke.0001": lambda: 1 / (0.8 + 0.2 * 0.6 ** -4),
    "p.cn.stroke.0002": lambda: 5 * 4 * 3 / 2,
    "p.cn.stroke.0003": lambda: 85 - 10 * math.exp(0.08 * 15),
    "p.cn.stroke.0004": lambda: 1 / (0.33 - 0.25),
    "p.cn.movement.0001": lambda: 0.5 ** (3 / 2),
    "p.cn.movement.0002": lambda: 9 / math.sqrt(1.5),
    "p.cn.movement.0003": lambda: 1000 / (4 * 25),
    "p.cn.als.0001": lambda: (48 - 40) / 16,
    "p.cn.als.0002": lambda: (0.8 - (1 - 0.8)) * 5,
    "p.cn.als.0003": lambda: _decrement(1.4, 0.3, 0.05, 4),
    "p.cn.epilepsy.0001": lambda: math.exp(-3),
    "p.cn.epilepsy.0002": lambda: 3600 / 2 * (1 - 0.9995),
    "p.cn.epilepsy.0003": lambda: (2 * 200 + 2 * 80) * 2,
    "p.cn.sci.0001": lambda: (5 + 4 + 2) * 2,
    "p.cn.sci.0002": lambda: (50 - 1) * 2 / 2,
    "p.cn.tumor.0001": lambda: math.log2(2 ** 3) * 45,
    "p.cn.tumor.0002": lambda: 30 * 1.8 * (1 + 1.8 / 10),
    "p.cn.tumor.0003": lambda: 10 * 3 * (1 + 3 / 3) / (1 + 2 / 3),
    "p.cn.neurosurgery.0001": lambda: 70 * math.tan(math.radians(2)),
    "p.cn.neurosurgery.0002": lambda: math.sqrt(0.8 ** 2 + 1.2 ** 2 + 0.5 ** 2),
    "p.cn.neurosurgery.0003": lambda: 2.5 ** 2 * 130 * 90e-6 / 1200 * 1e6,
    "p.cn.ethics.0001": lambda: _sample_size(0.2, 0.3),
    "p.cn.ethics.0002": lambda: 1 - 0.95 ** 10,
    "p.cn.ethics.0003": lambda: 0.998 ** 5,
    "p.cn.needs.0001": lambda: 5e7 * 2e-3 * 0.3 * 0.5 * 0.3,
    "p.cn.needs.0002": lambda: 500 / sum(0.15 / 1.03 ** t for t in range(8)),
    "p.cn.needs.0003": lambda: 1 / (2 * 0.1 / (17 * math.tan(math.radians(1)))) / 30,
}
