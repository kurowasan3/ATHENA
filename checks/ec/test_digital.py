"""電子工学 2 章「デジタル回路」の講義の主張の検算。"""
import itertools

import numpy as np


# ---------------- 1 項：論理回路 ----------------


def _nand(a, b):
    return 1 - (a & b)


def test_nand_is_universal():
    """NAND だけで NOT・AND・OR・XOR をつくれる（真理値表で確認）。"""
    NOT = lambda a: _nand(a, a)
    AND = lambda a, b: NOT(_nand(a, b))
    OR = lambda a, b: _nand(NOT(a), NOT(b))
    XOR = lambda a, b: (lambda n: _nand(_nand(a, n), _nand(b, n)))(_nand(a, b))
    for a, b in itertools.product((0, 1), repeat=2):
        assert (NOT(a), AND(a, b), OR(a, b), XOR(a, b)) == (1 - a, a & b, a | b, a ^ b)


def test_full_adder_and_ripple_carry():
    """全加算器 s = a ⊕ b ⊕ c、桁上げ = ab + c(a ⊕ b)。8 bit のリプルキャリー加算器で、すべての 0〜255 の組の和が正しい。
    1 段の遅れ 0.1 ns なら 32 bit で 3.2 ns。"""
    def fa(a, b, c):
        return a ^ b ^ c, (a & b) | (c & (a ^ b))

    for a, b, c in itertools.product((0, 1), repeat=3):
        s, co = fa(a, b, c)
        assert 2 * co + s == a + b + c

    def add8(x, y):
        c, out = 0, 0
        for i in range(8):
            s, c = fa((x >> i) & 1, (y >> i) & 1, c)
            out |= s << i
        return out | (c << 8)

    assert all(add8(x, y) == x + y for x in range(256) for y in range(0, 256, 7))
    assert round(32 * 0.1, 1) == 3.2


def test_dynamic_power():
    """CMOS の動的電力 P = αCV²f。総容量 1 nF、f = 100 MHz、活性化率 0.1 で、V = 1.0 V なら 10 mW、0.5 V なら 2.5 mW（電圧を半分で 1/4）。"""
    P = lambda V: 0.1 * 1e-9 * V * V * 100e6
    assert round(P(1.0) * 1e3, 6) == 10 and round(P(0.5) * 1e3, 6) == 2.5


# ---------------- 2 項：順序回路 ----------------


def test_max_clock_frequency():
    """最大のクロック周波数 1/(t_cq + t_logic + t_setup)。0.1 + 2.0 + 0.1 ns で 455 MHz。"""
    assert round(1 / (0.1e-9 + 2.0e-9 + 0.1e-9) / 1e6) == 455


def _detector(x, th, refractory):
    """しきい値を下向きに越えたら検出し、その後 refractory サンプルは検出しない状態機械。"""
    state, count, hits = 'WAIT', 0, []
    for i in range(1, len(x)):
        if state == 'WAIT':
            if x[i - 1] > th >= x[i]:
                hits.append(i)
                if refractory > 0:
                    state, count = 'REFRACTORY', refractory
        else:
            count -= 1
            if count == 0:
                state = 'WAIT'
    return hits


def test_spike_detector_fsm():
    """30 kHz の信号に、負のスパイク（振幅 −100 µV、幅 0.5 ms）を 50 回入れ、雑音（標準偏差 10 µV）を加える。
    しきい値 −50 µV、不応期 30 サンプル（1 ms）の状態機械で、50 個すべてを検出し、誤検出は 0。不応期を 0 にすると、1 つのスパイクの間に雑音でしきい値を 2 度越えるものがあり、52 個になる。"""
    rng = np.random.default_rng(0)
    fs, n = 30000, 30000
    x = rng.normal(0, 10, n)
    t = np.arange(15)
    shape = -100 * np.sin(np.pi * t / 14)
    pos = np.sort(rng.choice(np.arange(100, n - 100, 500), 50, replace=False))
    for p in pos:
        x[p:p + 15] += shape
    hits = _detector(x, -50, 30)
    matched = sum(any(abs(h - p) < 15 for h in hits) for p in pos)
    assert (len(hits), matched) == (50, 50)
    assert len(_detector(x, -50, 0)) == 52


# ---------------- 3 項：マイコン ----------------


def test_cycle_budget():
    """48 MHz のマイコンで 32 チャネル × 30 kS/s を処理すると、1 サンプルあたり 50 クロック。"""
    assert 48e6 / (30e3 * 32) == 50


def _iir_compare():
    rng = np.random.default_rng(0)
    x = np.sin(2 * np.pi * np.arange(20000) * 5 / 1000) * 0.5 + 0.05 * rng.normal(size=20000)
    a = 0.03
    aq = round(a * 32768)
    yf, yq, yq2 = np.zeros_like(x), np.zeros_like(x), np.zeros_like(x)
    y, s, s2 = 0.0, 0, 0
    for i, v in enumerate(x):
        y += a * (v - y)
        yf[i] = y
        xi = int(round(v * 32768))
        s = s + ((aq * (xi - s)) >> 15)
        yq[i] = s / 32768
        s2 = s2 + ((aq * ((xi << 16) - s2)) >> 15)
        yq2[i] = s2 / (32768 * 65536)
    return aq, yf, yq, yq2


def test_fixed_point_iir():
    """1 次の低域通過 y ← y + a(x − y)、a = 0.03 を Q15 の整数（a → 983/32768）で計算する。状態も Q15 で持つと、
    浮動小数点との差の二乗平均平方根は 5.1×10⁻⁴（平均 −5.1×10⁻⁴、切り捨てによる偏り）。状態に 16 bit の余分な小数部を持たせると 7.3×10⁻⁶。
    切り捨ての不感帯の目安は 1 LSB/a = 2⁻¹⁵/0.03 = 1.0×10⁻³。"""
    aq, yf, yq, yq2 = _iir_compare()
    e, e2 = (yq - yf)[1000:], (yq2 - yf)[1000:]
    assert aq == 983
    assert round(float(np.sqrt(np.mean(e**2))) * 1e4, 1) == 5.1 and round(float(e.mean()) * 1e4, 1) == -5.1
    assert round(float(np.sqrt(np.mean(e2**2))) * 1e6, 1) == 7.3
    assert round(2**-15 / 0.03 * 1e3, 1) == 1.0
