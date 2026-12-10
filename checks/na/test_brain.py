"""神経解剖・生理 4 章「脳の構造」の講義の主張の検算。"""
import math

import numpy as np
from scipy.optimize import linprog


# ---------------- 1 項：大脳皮質 ----------------


def test_neuron_counts_fractions():
    """神経細胞の数を全体 861 億、大脳皮質 163 億、小脳 690 億とすると（Azevedo ら 2009 の値として引用、未照合）、
    大脳皮質は 18.9 %、小脳は 80.1 %、残り（脳幹・間脳など）は 0.8 億（0.9 %）。"""
    tot, ctx, cb = 86.1, 16.3, 69.0
    assert (round(ctx / tot * 100, 1), round(cb / tot * 100, 1)) == (18.9, 80.1)
    assert (round(tot - ctx - cb, 1), round((tot - ctx - cb) / tot * 100, 1)) == (0.8, 0.9)


# ---------------- 2 項：基底核と視床 ----------------


def test_basal_ganglia_pathway_signs():
    """興奮を +1、抑制を −1 として経路の符号を掛ける。直接路：皮質(+)→線条体(−)→淡蒼球内節(−)→視床(+)→皮質 で +1（皮質の活動を促す）。
    間接路：皮質(+)→線条体(−)→淡蒼球外節(−)→視床下核(+)→淡蒼球内節(−)→視床(+) で −1（抑える）。"""
    direct = [+1, -1, -1, +1]
    indirect = [+1, -1, -1, +1, -1, +1]
    assert math.prod(direct) == 1 and math.prod(indirect) == -1


def test_dopamine_effects_on_pathways():
    """ドーパミンが D1（直接路）を興奮（+）、D2（間接路）を抑制（−）させるとき、ドーパミンが増えた効果は
    直接路の促進（+）× (+) = +、間接路の抑制の弱まり（−1 の経路を −）で + となり、どちらも運動を促す方向。"""
    assert (+1) * (+1) == 1 and (-1) * (-1) == 1


# ---------------- 3 項：小脳と脳幹 ----------------


def _cover(P, N):
    return 2 * sum(math.comb(P - 1, k) for k in range(N)) / 2**P


def test_cover_capacity():
    """N 次元の一般の位置にある P 点のランダムな 2 分類が、原点を通る超平面で分けられる確率（コーバーの定理）。
    N = 20 で P = 20・30・40・50・60 なら 1.000・0.969・0.500・0.076・0.004。P = 2N で 1/2（記憶容量 2N）。"""
    assert [round(_cover(P, 20), 3) for P in (20, 30, 40, 50, 60)] == [1.0, 0.969, 0.5, 0.076, 0.004]
    assert all(_cover(2 * n, n) == 0.5 for n in (5, 10, 50))


def test_perceptron_capacity_simulation():
    """N = 20、ランダムなパターンとラベル各 100 回で、線形計画で分けられるか調べると、P = 20・40・60 で 1.00・0.48・0.00。"""
    rng = np.random.default_rng(0)
    N = 20
    got = []
    for P in (20, 40, 60):
        ok = 0
        for _ in range(100):
            X = rng.normal(size=(P, N))
            y = rng.choice([-1, 1], P)
            r = linprog(np.zeros(N), A_ub=-(y[:, None] * X), b_ub=-np.ones(P), bounds=[(None, None)] * N, method='highs')
            ok += r.status == 0
        got.append(ok / 100)
    assert got == [1.0, 0.48, 0.0]


def test_purkinje_capacity_estimate():
    """プルキンエ細胞が 20 万本の平行線維の入力をもつとすると（目安）、コーバーの容量 2N は 40 万パターン。"""
    assert 2 * 200_000 == 400_000
