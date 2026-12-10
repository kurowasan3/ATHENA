"""神経内科学 2 章「脳卒中」の講義の主張の検算（数値はすべて説明のための例）。"""
import math


# ---------------- 1 項：脳梗塞 ----------------


def flow_fraction(stenosis_diameter, segment_share=0.1):
    """直列の抵抗のうち segment_share を占める区間の直径が (1 − stenosis) 倍になったときの流量の比（灌流圧一定、ポアズイユ則 R ∝ r⁻⁴）。"""
    r_seg = segment_share * (1 - stenosis_diameter) ** -4
    return 1 / ((1 - segment_share) + r_seg)


def test_poiseuille_stenosis():
    """直径 50 % の狭窄で区間の抵抗は 16 倍。その区間がもとの抵抗の 10 % なら全体の流量は 40 %、直径 30 % の狭窄なら 76 %。"""
    assert math.isclose(0.5 ** -4, 16)
    assert round(flow_fraction(0.5), 2) == 0.40
    assert round(flow_fraction(0.3), 2) == 0.76


def test_arr_nnt():
    """良好な転帰の割合が 30 % から 40 % に上がるなら、絶対リスク差 0.10、NNT = 10。相対的には 1.33 倍。"""
    arr = 0.40 - 0.30
    assert round(arr, 2) == 0.10 and round(1 / arr) == 10
    assert round(0.40 / 0.30, 2) == 1.33


# ---------------- 2 項：脳出血 ----------------


def test_abc2_volume():
    """血腫の 3 方向の径 A = 4、B = 3、C = 3 cm：ABC/2 = 18 mL、楕円体の体積 πABC/6 = 18.85 mL。ABC/2 は 4.5 % 小さい（π/6 = 0.5236 を 0.5 で近似）。"""
    a, b, c = 4, 3, 3
    approx, exact = a * b * c / 2, math.pi * a * b * c / 6
    assert approx == 18 and round(exact, 2) == 18.85
    assert round((1 - approx / exact) * 100, 1) == 4.5


def test_icp_pressure_volume():
    """頭蓋内圧 P = P₀e^{kΔV}（P₀ = 10 mmHg、k = 0.1 /mL）：+10 mL で 27.2、+20 mL で 73.9 mmHg。
    傾き dP/dV = kP は 1.0 → 2.7 → 7.4 mmHg/mL と増える。平均動脈圧 90 mmHg なら脳灌流圧は 80 → 62.8 → 16.1 mmHg。"""
    p = lambda dv: 10 * math.exp(0.1 * dv)
    assert (round(p(10), 1), round(p(20), 1)) == (27.2, 73.9)
    assert [round(0.1 * p(v), 1) for v in (0, 10, 20)] == [1.0, 2.7, 7.4]
    assert [round(90 - p(v), 1) for v in (0, 10, 20)] == [80.0, 62.8, 16.1]


# ---------------- 3 項：リハビリテーション ----------------


def test_proportional_recovery():
    """比例回復の規則（失われた分の 70 % が戻る）を上肢 Fugl-Meyer（最大 66）に当てはめると、初期 20 点の人は 32.2 点戻って 52.2 点、初期 50 点の人は 11.2 点戻って 61.2 点。"""
    pred = lambda fm0: (round(0.7 * (66 - fm0), 1), round(fm0 + 0.7 * (66 - fm0), 1))
    assert pred(20) == (32.2, 52.2) and pred(50) == (11.2, 61.2)
