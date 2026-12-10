"""神経解剖・生理 9 章「皮質回路と神経振動」の講義の主張の検算。"""
import math

import numpy as np


# ---------------- 1 項：皮質の層構造 ----------------


def test_csd_second_difference():
    """深さ 100 µm 間隔の電位 [0, −0.1, −0.3, −0.1, 0] mV、σ = 0.3 S/m で CSD = −σ ∂²φ/∂z² は、内側の 3 点で
    +3000、−12000、+3000 A/m³（= +3、−12、+3 µA/mm³）。中央が吸い込み、上下が湧き出し。"""
    phi = np.array([0, -0.1, -0.3, -0.1, 0]) * 1e-3
    h, sigma = 100e-6, 0.3
    csd = -sigma * (phi[2:] - 2 * phi[1:-1] + phi[:-2]) / h ** 2
    assert np.allclose(csd, [3000, -12000, 3000])
    assert np.allclose(csd * 1e-9 * 1e6, [3, -12, 3])


# ---------------- 2 項：興奮・抑制バランス ----------------

WEE, WEI, WIE, WII = 2.0, 2.5, 2.0, 1.0
TE, TI = 0.010, 0.005


def jacobian():
    return np.array([[(-1 + WEE) / TE, -WEI / TE], [WIE / TI, (-1 - WII) / TI]])


def test_ei_linear_stability_and_oscillation():
    """w_EE = 2、w_EI = 2.5、w_IE = 2、w_II = 1、τE = 10 ms、τI = 5 ms の線形のレートモデル。
    興奮だけでは成長率 (w_EE − 1)/τE = 100 s⁻¹ で不安定。抑制を入れたヤコビ行列 [[100, −250], [400, −400]] は
    トレース −300、行列式 60000 で安定。固有値 −150 ± 193.6i で、30.8 Hz の減衰振動。"""
    assert (WEE - 1) / TE == 100
    j = jacobian()
    assert np.allclose(j, [[100, -250], [400, -400]])
    assert math.isclose(np.trace(j), -300) and math.isclose(np.linalg.det(j), 60000)
    ev = np.linalg.eigvals(j)
    assert np.allclose(sorted(ev.real), [-150, -150])
    assert round(abs(ev[0].imag), 1) == 193.6
    assert round(abs(ev[0].imag) / (2 * math.pi), 1) == 30.8


def test_ei_steady_state_paradox():
    """定常状態：I_E = 5、I_I = 2 で r_E = 1.67、r_I = 2.67。I_I を 3 に上げると r_E = 0.83、r_I = 2.33 で、抑制性の集団の発火がかえって下がる。"""
    m = np.array([[1 - WEE, WEI], [-WIE, 1 + WII]])
    r1 = np.linalg.solve(m, [5, 2])
    r2 = np.linalg.solve(m, [5, 3])
    assert np.allclose(r1, [5 / 3, 8 / 3]) and np.allclose(r2, [5 / 6, 7 / 3])


def test_ei_simulation_frequency():
    """同じ系を 0.01 ms 刻みで厳密に時間発展させ（行列指数関数）、ずれから戻るときの零点の間隔（線形補間）から周波数を求めると 30.8 Hz。"""
    from scipy.linalg import expm

    dt = 1e-5
    step = expm(jacobian() * dt)
    x = np.array([1.0, 0.0])
    xs = []
    for _ in range(int(0.2 / dt)):
        x = step @ x
        xs.append(x[0])
    xs = np.array(xs)
    i = np.where(np.diff(np.sign(xs)) != 0)[0]
    zc = (i + xs[i] / (xs[i] - xs[i + 1])) * dt
    freq = 1 / (2 * np.mean(np.diff(zc[:5])))
    assert round(freq, 1) == 30.8


# ---------------- 3 項：脳波の起源 ----------------


def test_patch_dipole_potential():
    """双極子モーメント密度 0.5 nA·m/mm² の 6 cm² の領域が同期すると p = 300 nA·m。
    一様な無限媒質（σ = 0.33 S/m）で軸上 3 cm の電位は p/(4πσr²) = 80 µV。"""
    p = 0.5e-9 * 600
    assert math.isclose(p, 3e-7)
    assert round(p / (4 * math.pi * 0.33 * 0.03 ** 2) * 1e6) == 80


def test_synchrony_vs_random_sum():
    """100 万個の双極子のうち 1 % が同期すると和は 10⁴、ランダムな位相の 100 万個の和の大きさは √10⁶ = 10³ で、同期した 1 % が 10 倍上回る。
    数値でも、ランダムな位相の単位複素数 10⁶ 個の和の大きさの 2 乗平均は 10⁶ に近い（seed 0、200 回の平均で 0.95）。"""
    assert 1e4 / math.sqrt(1e6) == 10
    rng = np.random.default_rng(0)
    s = [abs(np.exp(1j * rng.uniform(0, 2 * np.pi, 10 ** 6)).sum()) ** 2 for _ in range(200)]
    assert round(np.mean(s) / 1e6, 2) == 0.95
