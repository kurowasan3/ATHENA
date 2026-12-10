"""神経工学 4 章「神経信号取得回路」の講義の主張の検算。"""
import math

K, T, Q = 1.380649e-23, 310, 1.602176634e-19
UT = K * T / Q


# ---------------- 1 項：前置増幅 ----------------


def test_offset_saturates_high_gain():
    """電極の直流のずれ 50 mV に、そのまま利得 1000 をかけると 50 V で、電源（数 V）を超えて飽和する。利得 1000 は 100 µV を 100 mV にする。"""
    assert 50e-3 * 1000 == 50 and math.isclose(100e-6 * 1000, 0.1)


def test_common_mode_rejection():
    """同相の 50 Hz 雑音 10 mV は、同相除去比 80 dB で 1 µV になる。電極インピーダンスの差 100 kΩ と同相入力インピーダンス 1 GΩ の分圧の差でも、約 1 µV の差動信号に変わる。"""
    assert math.isclose(10e-3 * 10 ** (-80 / 20), 1e-6)
    assert math.isclose(10e-3 * 100e3 / 1e9, 1e-6)


def test_amplifier_noise_integration():
    """入力換算の白色雑音 20 nV/√Hz を 300〜5000 Hz で積分すると 1.37 µV rms。"""
    assert round(20e-9 * math.sqrt(4700) * 1e6, 2) == 1.37


def test_noise_current_tradeoff():
    """弱反転のトランジスタ 1 個の入力換算の熱雑音 v² = 2qI(nU_T/I)² × 帯域 から、必要な電流 I = 2q n² U_T² B / v²。
    n = 1.5、37 ℃（U_T = 26.7 mV）、帯域 10 kHz で、4・2・1 µV rms に 0.32・1.29・5.15 µA。雑音を半分にするには電流が 4 倍要る。"""
    assert round(UT * 1e3, 1) == 26.7
    I = lambda v: 2 * Q * 1.5**2 * UT**2 * 10e3 / v**2
    assert [round(I(v) * 1e6, 2) for v in (4e-6, 2e-6, 1e-6)] == [0.32, 1.29, 5.15]
    assert math.isclose(I(1e-6) / I(2e-6), 4)


def test_quantization_noise():
    """入力換算の範囲 10 mV（±5 mV）を 10・12・16 bit で量子化すると、1 LSB は 9.77・2.44・0.153 µV、量子化雑音（LSB/√12）は 2.82・0.70・0.044 µV rms。"""
    lsb = [10e-3 / 2**b for b in (10, 12, 16)]
    assert [round(x * 1e6, 3) for x in lsb] == [9.766, 2.441, 0.153]
    assert [round(x / math.sqrt(12) * 1e6, 3) for x in lsb] == [2.819, 0.705, 0.044]


# ---------------- 2 項：帯域設計 ----------------


def test_ac_coupling_time_constant():
    """遮断周波数 0.1 Hz の 1 次の高域通過には RC = 1/(2π × 0.1) = 1.59 s が要る。容量 10 pF なら抵抗 159 GΩ。"""
    rc = 1 / (2 * math.pi * 0.1)
    assert round(rc, 2) == 1.59 and round(rc / 10e-12 / 1e9) == 159


def test_antialias_attenuation():
    """遮断周波数 7.5 kHz のバターワース低域通過の、ナイキスト周波数 15 kHz（サンプリング 30 kHz）での減衰は、
    1・2・4・8 次で −7.0・−12.3・−24.1・−48.2 dB。"""
    att = [round(-10 * math.log10(1 + (15e3 / 7.5e3) ** (2 * n)), 1) for n in (1, 2, 4, 8)]
    assert att == [-7.0, -12.3, -24.1, -48.2]


# ---------------- 3 項：多チャネル化 ----------------


def test_multiplexing_settling():
    """64 チャネルを 30 kHz ずつ時分割で読むと 1.92 MS/s。1 サンプルの半分の時間（260 ns）で 1/2 LSB（10 bit）まで落ち着くには、
    時定数 260/ln(2¹¹) = 34 ns、帯域 1/(2πτ) = 4.7 MHz が要る。"""
    rate = 64 * 30e3
    t = 1 / rate / 2
    tau = t / math.log(2**11)
    assert rate == 1.92e6 and round(t * 1e9) == 260 and round(tau * 1e9) == 34
    assert round(1 / (2 * math.pi * tau) / 1e6, 1) == 4.7


def test_power_budget():
    """1 チャネル 5 µW の増幅器を 1024 チャネル並べると 5.12 mW。"""
    assert math.isclose(1024 * 5e-6, 5.12e-3)
