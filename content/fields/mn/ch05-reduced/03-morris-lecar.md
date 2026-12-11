---
id: mn.reduced.03
title: Morris–Lecar モデルと HH からの簡約
field: mn
level: ua
estimated_minutes: 75
objectives:
  - HH モデルを、速い変数の消去とゲート変数の関係を使って 2 変数に簡約する考え方を説明でき、その近似の限界を述べられる
  - Morris–Lecar モデルの式を書き、各項の意味を説明できる
  - Morris–Lecar モデルの 2 つのパラメータの組で、反復発火の始まり方（有限の頻度から／0 から）が違うことを、固定点の変わり方と結びつけて説明できる
prerequisites: [mn.phase-plane, mn.hh-model]
teaches: [mn.phase-plane]
references:
  - ref: ref.rinzel-ermentrout-1998
  - ref: ref.ermentrout-terman-2010
  - ref: ref.izhikevich-2007
resume: |
  - HH の簡約：$m$ は速いので $m = m_\infty(V)$、$h + n$ は活動電位の間 0.78〜0.91 とあまり変わらないので $h = 0.8 - n$。2 変数 $(V, n)$ で反復発火を再現するが、数値（発火間隔・頂点）は元のモデルと違う。
  - Morris–Lecar：Ca²⁺ 電流（瞬時に活性化）と K⁺ 電流（遅い変数 $w$）の 2 変数モデル。
  - Hopf の組：反復発火は $I \approx 91.3$ μA/cm² から約 10 Hz の有限の頻度で現れる。静止状態は $I \approx 93.9$ μA/cm²（Hopf 分岐）まで安定なまま共存する。
  - SNIC の組：$I \approx 39.96$ μA/cm² で安定な固定点が鞍点とぶつかって消え、頻度は 0 から $\sqrt{I - I_{\mathrm{SN}}}$ に比例して始まる。
problems: [p.mn.reduced.0004, p.mn.reduced.0005]
papers: []
simulations: [sim.hh, sim.lif]
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/mn/test_reduced.py::test_hh_reduction_h_plus_n
    - checks/mn/test_reduced.py::test_ml_rest_points
    - checks/mn/test_reduced.py::test_ml_hopf_onset_finite_frequency
    - checks/mn/test_reduced.py::test_ml_snic_onset_zero_frequency
    - checks/mn/test_reduced.py::test_hh_hopf_and_bistability
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/mn-ch05.md）。
authoring:
  by: ai-assisted
---

## HH モデルを 2 変数にする

前の 2 項の相平面の方法を HH モデルに使うには、4 つの変数を 2 つに減らす必要がある。3 章で見た時間スケールの差を使う。

:::derivation[2 つの近似]
1. **$m$ を瞬時に平衡させる**：$m$ の時定数（約 0.06〜0.5 ms）は $h$・$n$（数 ms）より 1 桁以上短いので、$m$ はつねにその電位での定常値に達しているとみなし、$m = m_\infty(V)$ とおく。
2. **$h$ と $n$ の関係**：$h$ と $n$ は似た時間スケールで、逆向きに動く（脱分極で $h$ は減り $n$ は増える）。そこで $h + n$ をほぼ一定とみなし、$h = h_0 - n$ とおく。

残る変数は $(V, n)$ の 2 つになる。

$$
\begin{aligned}
C_m\frac{dV}{dt} = &-\bar g_\mathrm{Na}\, m_\infty(V)^3 (h_0 - n)(V - E_\mathrm{Na}) \\
&- \bar g_\mathrm{K}\, n^4 (V - E_\mathrm{K}) - g_L(V - E_L) + I_{\mathrm{ext}} \\
\frac{dn}{dt} = &\ \alpha_n(V)(1 - n) - \beta_n(V)\,n
\end{aligned}
$$
:::

:::experiment[近似はどれだけ正しいか（数値実験）]
元の HH モデルで 10 μA/cm² を入れ続けると、反復発火の間 $h + n$ は 0.78〜0.91 の範囲で動き、平均は約 0.85 である（静止時は 0.914）。一定ではないが、変動は平均の 1 割以内に収まる。

$h_0 = 0.8$ とした 2 変数のモデルも同じ電流で反復発火するが、発火間隔は約 12 ms（元のモデルは約 14.7 ms）、頂点は約 47 mV（元は約 40 mV）で、数値は一致しない。
:::

簡約したモデルは、活動電位が生じる仕組み（速い正帰還と遅い回復）と、相平面での軌道の形を保つが、元のモデルの数値を再現するものではない。簡約は「何が本質か」を理解するための道具で、定量的な予測には元のモデルを使う。

## Morris–Lecar モデル

:::definition[Morris–Lecar モデル]
$$
\begin{aligned}
C\frac{dV}{dt} = &\ I - g_\mathrm{Ca}\,m_\infty(V)(V - V_\mathrm{Ca}) \\
&- g_\mathrm{K}\,w\,(V - V_\mathrm{K}) - g_L(V - V_L) \\
\frac{dw}{dt} = &\ \phi\,\frac{w_\infty(V) - w}{\tau_w(V)}
\end{aligned}
$$

$$
\begin{aligned}
m_\infty(V) &= \tfrac{1}{2}\left[1 + \tanh\frac{V - V_1}{V_2}\right] \\
w_\infty(V) &= \tfrac{1}{2}\left[1 + \tanh\frac{V - V_3}{V_4}\right] \\
\tau_w(V) &= 1\Big/\cosh\frac{V - V_3}{2V_4}
\end{aligned}
$$

$V$ は膜電位 [mV]、$w$ は K⁺ チャネルの開いている割合、時間は ms、電流は μA/cm²。Ca²⁺ 電流は瞬時に活性化し（$m = m_\infty(V)$）、不活性化しない。
:::

:::established
Morris と Lecar（1981）はフジツボの巨大筋線維の電位の振動を説明するためにこのモデルを作った。Na⁺ の代わりに Ca²⁺ が脱分極を担い、不活性化がないので、HH モデルを 2 変数にした場合より簡単な形で、2 変数のまま現実のチャネルに対応づけられる。Rinzel と Ermentrout（1998）は、パラメータの選び方によって反復発火の始まり方が変わることをこのモデルで示した。
:::

共通のパラメータは $C = 20$ μF/cm²、$g_\mathrm{K} = 8$、$g_L = 2$ mS/cm²、$V_\mathrm{Ca} = 120$、$V_\mathrm{K} = -84$、$V_L = -60$、$V_1 = -1.2$、$V_2 = 18$ mV。違うのは次の 4 つである。

| 組 | $g_\mathrm{Ca}$ | $V_3$ | $V_4$ | $\phi$ |
| --- | --- | --- | --- | --- |
| Hopf の組 | 4.4 | 2 | 30 | 0.04 |
| SNIC の組 | 4 | 12 | 17.4 | 1/15 |

## 2 つの始まり方

:::example[Hopf の組]
$I = 0$ の固定点は 1 つ（約 −60.9 mV）で安定である。$I$ を増やすと固定点は右へ移り、$I \approx 93.9$ μA/cm²（固定点 約 −25.3 mV）でヤコビ行列のトレースが 0 になって安定でなくなる。2 項の FitzHugh–Nagumo モデルと同じ Hopf 分岐である。$I = 95$ μA/cm² では、膜電位が約 84 mV の振れ幅で振動し、頻度は約 11 Hz。

ただし、反復発火はこの電流より少し手前から存在する。$I = 92$ μA/cm² では、静止状態の近くから始めると静止状態に戻るが、大きく脱分極させてから始めると約 10.3 Hz の反復発火が続く。安定な静止状態と安定なリミットサイクルが共存しているのである（**双安定**）。反復発火が現れるのは $I \approx 91.3$ μA/cm² からで、そのときすでに約 10 Hz の有限の頻度をもつ。
:::

:::example[SNIC の組]
$I = 0$ では固定点が 3 つある（約 −59.5、−9.5、0.2 mV）。最も低いものが安定な静止状態、真ん中が鞍点である。$I$ を増やすとヌルクラインの交わり方が変わり、静止状態と鞍点が近づいて、$I_{\mathrm{SN}} \approx 39.96$ μA/cm² でぶつかって消える。

消えた直後、軌道は固定点のあった場所の近くをゆっくり通り抜けるので、1 周にかかる時間が長い。$I$ が $I_{\mathrm{SN}}$ に近いほど通り抜けは遅く、頻度はいくらでも小さくなる。数値実験では、$I - I_{\mathrm{SN}} = 0.1$ で約 1.7 Hz、0.4 で約 3.3 Hz と、電流の差が 4 倍で頻度が約 2 倍になる（頻度 $\propto \sqrt{I - I_{\mathrm{SN}}}$）。固定点が閉じた軌道の上で消えるこの分岐を **SNIC 分岐**（saddle-node on invariant circle）という。
:::

:::established
反復発火の始まり方は、静止状態がどう失われるかで決まる。

- 静止状態の固定点が残ったまま安定性を失う（Hopf 分岐）→ 反復発火は有限の頻度から始まる（**クラス II**）。上の Hopf の組のように、静止状態が安定性を失うより手前から、有限の頻度の反復発火が静止状態と共存して現れることが多い。HH モデルもこの型で、静止状態は約 9.78 μA/cm² の Hopf 分岐まで安定だが、約 6.26 μA/cm² から約 49 Hz の反復発火が共存する（3 章で 6.26 を「反復発火の始まり」としたのは、静止状態から一定電流を入れ始めたときに発火が続く最小の電流である）。
- 固定点そのものが消える（SNIC 分岐）→ 0 Hz から連続的に始まる（**クラス I**）。

同じ形の方程式でも、パラメータで型が変わる。9 章で分岐の一般論として扱う。LIF モデルは 0 Hz から始まるのでクラス I に分類されるが、始まりの傾きが無限大になる点で、平方根の形で始まる SNIC 型とは細部が違う（6 章）。
:::

## 実装

:::implementation[Morris–Lecar モデルの 2 つの始まり方]
```python
import numpy as np
from scipy.integrate import solve_ivp

base = dict(C=20.0, gK=8.0, gL=2.0, VCa=120.0, VK=-84.0, VL=-60.0, V1=-1.2, V2=18.0)
sets = {"Hopf": dict(gCa=4.4, V3=2.0, V4=30.0, phi=0.04), "SNIC": dict(gCa=4.0, V3=12.0, V4=17.4, phi=1 / 15)}

def rate(p, I, t_max=4000.0):
    minf = lambda V: 0.5 * (1 + np.tanh((V - p["V1"]) / p["V2"]))
    winf = lambda V: 0.5 * (1 + np.tanh((V - p["V3"]) / p["V4"]))
    tauw = lambda V: 1 / np.cosh((V - p["V3"]) / (2 * p["V4"]))
    def rhs(t, y):
        V, w = y
        dV = (I - p["gCa"] * minf(V) * (V - p["VCa"]) - p["gK"] * w * (V - p["VK"]) - p["gL"] * (V - p["VL"])) / p["C"]
        return [dV, p["phi"] * (winf(V) - w) / tauw(V)]
    sol = solve_ivp(rhs, [0, t_max], [-20.0, winf(-20.0)], max_step=1.0, rtol=1e-8)
    V, t = sol.y[0], sol.t
    up = t[1:][(V[:-1] < 0) & (V[1:] >= 0)]
    up = up[up > t_max / 4]
    return 0.0 if len(up) < 3 else (len(up) - 1) / (up[-1] - up[0]) * 1000

for name, I_list in [("Hopf", [92.0, 95.0, 100.0]), ("SNIC", [39.5, 40.5, 45.0])]:
    p = {**base, **sets[name]}
    print(name, [f"I={I}: {rate(p, I):.1f} Hz" for I in I_list])
```
:::
