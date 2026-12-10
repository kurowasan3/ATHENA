"""神経解剖・生理 1 章「神経細胞とグリア」の講義の主張の検算。"""
import math


F = 96485.33212


def _areas():
    soma = math.pi * 20**2             # 直径 20 µm の球（µm²）
    dend = math.pi * 1.5 * 5000        # 直径 1.5 µm、総延長 5 mm の円柱
    return soma, dend


# ---------------- 1 項：ニューロンの形態 ----------------


def test_membrane_area_and_capacitance():
    """細胞体（直径 20 µm の球）の膜面積 1257 µm²、樹状突起（直径 1.5 µm、総延長 5 mm）は 23562 µm²。細胞体は全体の 5.1 %。
    比膜容量 1 µF/cm² で全体の容量 248 pF。比膜抵抗 20 kΩ·cm² なら（全体が等電位として）入力抵抗 80.6 MΩ、時定数 20 ms。"""
    soma, dend = _areas()
    A = soma + dend
    assert (round(soma), round(dend), round(soma / A * 100, 1)) == (1257, 23562, 5.1)
    assert round(A * 0.01) == 248
    assert round(20e3 / (A * 1e-8) / 1e6, 1) == 80.6 and round(20e3 * 1e-6 * 1e3) == 20


# ---------------- 2 項：グリア細胞 ----------------


def test_potassium_accumulation():
    """活動電位 1 回で膜容量を 100 mV 充電するのに要る最小の電荷 C ΔV = 10⁻⁷ C/cm²（1.04×10⁻¹² mol/cm² の K⁺）。
    上の細胞（2.48×10⁻⁴ cm²）で 2.57×10⁻¹⁶ mol。細胞 1 個あたりの細胞外の空間（密度 5×10⁴ 個/mm³、体積比 0.2）は 4×10⁻¹² L で、
    1 回で細胞外の K⁺ は 0.064 mM 上がる。10 回で 0.64 mM（基準 3 mM 程度に対して 2 割）。"""
    soma, dend = _areas()
    q = 1e-6 * 0.1 / F
    n = q * (soma + dend) * 1e-8
    vol = 1 / 5e4 * 1e-3 * 0.2 * 1e-3
    assert round(q * 1e12, 2) == 1.04 and round(n * 1e16, 2) == 2.57
    assert math.isclose(vol, 4e-12) and round(n / vol * 1e3, 3) == 0.064
    assert round(10 * n / vol * 1e3, 2) == 0.64


def test_myelin_reduces_capacitance():
    """髄鞘で膜が N 重に重なると、直列の容量は 1/N。50 重で 1 µF/cm² が 0.02 µF/cm²。"""
    assert math.isclose(1 / 50, 0.02)


# ---------------- 3 項：軸索輸送 ----------------


def test_transport_times():
    """長さ 1 m の軸索（脊髄から足の筋へ）を、速い輸送 400 mm/日なら 2.5 日、遅い輸送 1 mm/日なら 1000 日（2.7 年）。
    拡散だけ（D = 10⁻¹¹ m²/s、t ≈ L²/(2D)）なら 1584 年。"""
    assert 1000 / 400 == 2.5 and round(1000 / 365.25, 1) == 2.7
    assert round(1 / (2 * 1e-11) / 3.156e7) == 1584


def test_kinesin_speed():
    """キネシンが 8 nm の歩幅で毎秒 100 歩進むと 0.8 µm/s、1 日 69 mm。"""
    assert math.isclose(8e-3 * 100, 0.8) and round(8e-9 * 100 * 86400 * 1e3, 1) == 69.1
