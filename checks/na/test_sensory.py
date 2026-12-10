"""神経解剖・生理 6 章「感覚系」の講義の主張の検算。"""
import math

from scipy.optimize import minimize_scalar


# ---------------- 1 項：感覚の符号化と体性感覚 ----------------


def test_weber_steps():
    """ウェーバー比 2 % なら、強さ 1 から 1000 までに区別できる段階は ln 1000 / ln 1.02 = 348.8、比 10 % なら 72.5。"""
    assert round(math.log(1000) / math.log(1.02), 1) == 348.8
    assert round(math.log(1000) / math.log(1.1), 1) == 72.5


def test_stevens_power_law():
    """スティーブンスのべき法則 ψ ∝ φ^n で、刺激を 2 倍にすると感覚は 2^n 倍：n = 0.33 で 1.26 倍、n = 3.5 で 11.3 倍。"""
    assert round(2 ** 0.33, 2) == 1.26 and round(2 ** 3.5, 1) == 11.3


# ---------------- 2 項：視覚 ----------------


def dog_spot(r, sc=1.0, ss=3.0):
    """中心と周辺の重みが等しい DoG 受容野に、半径 r の円形の光を当てたときの応答。"""
    return math.exp(-r * r / (2 * ss * ss)) - math.exp(-r * r / (2 * sc * sc))


def test_dog_optimal_spot():
    """σc = 1、σs = 3 の DoG で、応答を最大にする光の半径は r² = 2 ln(σs²/σc²)/(1/σc² − 1/σs²) から 2.22、応答は 0.675。
    半径 1 で 0.339、半径 5 で 0.249、一様な光（半径 → ∞）で 0。数値の最大化とも一致。"""
    r = math.sqrt(2 * math.log(9) / (1 - 1 / 9))
    assert round(r, 2) == 2.22 and round(dog_spot(r), 3) == 0.675
    assert round(dog_spot(1), 3) == 0.339 and round(dog_spot(5), 3) == 0.249
    assert dog_spot(100) < 1e-200
    opt = minimize_scalar(lambda x: -dog_spot(x), bounds=(0, 10), method="bounded").x
    assert abs(opt - r) < 1e-4


def test_foveal_sampling_limit():
    """節点から網膜まで 17 mm なら視角 1° は網膜上 0.297 mm。錐体の間隔 2.5 µm で標本化の限界は 200 本/mm、すなわち 59.3 サイクル/度。"""
    mm_per_deg = 17 * math.tan(math.radians(1))
    assert round(mm_per_deg, 3) == 0.297
    assert round(1 / (2 * 2.5e-3) * mm_per_deg, 1) == 59.3


# ---------------- 3 項：聴覚 ----------------


def greenwood(x):
    """ヒトのグリーンウッド関数（x は蝸牛頂からの相対位置）。"""
    return 165.4 * (10 ** (2.1 * x) - 0.88)


def test_greenwood_map():
    """f(0) = 19.8 Hz、f(1) = 20.7 kHz、f(0.5) = 1.71 kHz。1 kHz の位置は頂から 40 %（長さ 35 mm なら 14.0 mm）。"""
    assert round(greenwood(0), 1) == 19.8
    assert round(greenwood(1) / 1e3, 1) == 20.7
    assert round(greenwood(0.5) / 1e3, 2) == 1.71
    x = math.log10(1000 / 165.4 + 0.88) / 2.1
    assert round(x, 2) == 0.40 and round(35 * x, 1) == 14.0


def test_itd_woodworth():
    """頭の半径 8.75 cm、音速 343 m/s の球形の頭（ウッドワースの式）で、真横（90°）の両耳時間差は 656 µs、10° で 88.8 µs。"""
    itd = lambda deg: 0.0875 / 343 * (math.radians(deg) + math.sin(math.radians(deg)))
    assert round(itd(90) * 1e6) == 656 and round(itd(10) * 1e6, 1) == 88.8


def test_spl_range():
    """0 dB SPL = 20 µPa、120 dB SPL は 20 Pa（音圧で 10⁶ 倍）。"""
    assert math.isclose(20e-6 * 10 ** (120 / 20), 20.0)
