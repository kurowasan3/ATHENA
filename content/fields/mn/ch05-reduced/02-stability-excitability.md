---
id: mn.reduced.02
title: 固定点の安定性と興奮性
field: mn
level: ua
estimated_minutes: 75
objectives:
  - 固定点のまわりで方程式を線形化し、ヤコビ行列のトレースと行列式から安定性と回転の有無を判定できる
  - FitzHugh–Nagumo モデルで、静止状態が安定でなくなり反復発火が始まる電流を求められる
  - 興奮性と「見かけの閾値」を、相平面の軌道の形で説明できる
prerequisites: [mn.phase-plane, math.linear-algebra]
teaches: [mn.phase-plane]
references:
  - ref: ref.izhikevich-2007
  - ref: ref.ermentrout-terman-2010
resume: |
  - 線形化：$J = \begin{pmatrix} \partial f/\partial v & \partial f/\partial w \\ \partial g/\partial v & \partial g/\partial w \end{pmatrix}$。固有値は $\lambda^2 - (\mathrm{tr}\,J)\lambda + \det J = 0$ の解。
  - $\det J > 0$ かつ $\mathrm{tr}\,J < 0$ なら安定。$(\mathrm{tr}\,J)^2 < 4\det J$ なら回転しながら近づく（焦点）。
  - FitzHugh–Nagumo（$a = 0.7, b = 0.8, \varepsilon = 0.08$）：$I = 0$ の静止状態は安定な焦点。$I \approx 0.331$ で $\mathrm{tr}\,J = 0$ となり、それより大きい電流では反復発火（$I \approx 1.419$ まで）。
  - 興奮性：小さなずれは戻り、ある大きさを超えたずれは大きく遠回りして戻る。境目は狭い範囲だが厳密な閾値ではない。
problems: [p.mn.reduced.0002, p.mn.reduced.0003]
papers: []
simulations: [sim.hh]
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/mn/test_reduced.py::test_trace_determinant_classification
    - checks/mn/test_reduced.py::test_fhn_rest_is_stable_focus
    - checks/mn/test_reduced.py::test_fhn_hopf_currents
    - checks/mn/test_reduced.py::test_fhn_quasi_threshold
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/mn-ch05.md）。
authoring:
  by: ai-assisted
---

## 固定点のまわりの振る舞い

固定点は状態が時間変化しない点だが、少しずれたときに戻ってくる（安定）か、離れていく（不安定）かで、意味がまったく違う。静止膜電位が「静止」として観察されるのは、それが安定な固定点だからである。

:::derivation[線形化]
固定点 $(v^*, w^*)$ からのずれを $(x, y)$ とし、右辺を 1 次までテイラー展開すると

$$
\frac{d}{dt}\begin{pmatrix} x \\ y \end{pmatrix} = J \begin{pmatrix} x \\ y \end{pmatrix}, \qquad
J = \begin{pmatrix} \partial f/\partial v & \partial f/\partial w \\ \partial g/\partial v & \partial g/\partial w \end{pmatrix}_{(v^*, w^*)}
$$

となる。$J$ をヤコビ行列という。解は $e^{\lambda t}$ の重ね合わせで、$\lambda$ は $J$ の固有値、すなわち

$$
\lambda^2 - (\mathrm{tr}\,J)\,\lambda + \det J = 0
$$

の解である。2 つの固有値の和が $\mathrm{tr}\,J$、積が $\det J$ になる。
:::

:::definition[2 次元の固定点の分類]
- $\det J < 0$：固有値は正と負の実数（**鞍点**、不安定）。
- $\det J > 0$、$\mathrm{tr}\,J < 0$：固有値の実部がどちらも負で**安定**。$(\mathrm{tr}\,J)^2 < 4\det J$ なら複素数で、回転しながら近づく（安定な**焦点**）。そうでなければ回転せずに近づく（安定な**結節点**）。
- $\det J > 0$、$\mathrm{tr}\,J > 0$：不安定（焦点または結節点）。
:::

線形化で安定性が決まるのは、固有値の実部が 0 でないとき（双曲型の固定点）に限られる。実部が 0 のときは高次の項で決まり、これが次の「安定性が変わる点」である。

## FitzHugh–Nagumo モデルの静止状態

FitzHugh–Nagumo モデルのヤコビ行列は

$$
J = \begin{pmatrix} 1 - v^{*2} & -1 \\ \varepsilon & -\varepsilon b \end{pmatrix}
$$

で、$\det J = \varepsilon\,(1 - b(1 - v^{*2}))$、$\mathrm{tr}\,J = 1 - v^{*2} - \varepsilon b$ である。

:::example[I = 0 の静止状態]
$v^* \approx -1.199$ では $\mathrm{tr}\,J \approx -0.503$、$\det J \approx 0.108$ で、$(\mathrm{tr}\,J)^2 \approx 0.253 < 4\det J \approx 0.432$。固有値は $\approx -0.251 \pm 0.212i$ で、静止状態は安定な焦点である。少しずらすと、減衰振動しながら静止状態に戻る。HH モデルの静止状態の固有値にも複素数の組があった（4 章）。
:::

## 電流を増やすと何が変わるか

$I$ を増やすと $v$ ヌルクラインが上に移動し、固定点は N 字の左の枝を右へ（$v^*$ が大きくなる方へ）移動する。$\det J = \varepsilon(1 - b + b v^{*2})$ は $b < 1$ なのでつねに正で、安定性はトレースの符号で決まる。

:::derivation[安定性が変わる電流]
$\mathrm{tr}\,J = 1 - v^{*2} - \varepsilon b = 0$ となるのは

$$
v^* = \pm\sqrt{1 - \varepsilon b} \approx \pm 0.9675
$$

のときで、これは N 字の極小・極大（$v = \pm 1$）の少し内側、傾きが正の中央部分の端に当たる。固定点がそこにくる電流は、固定点の条件 $I = -(v^* - v^{*3}/3) + (v^* + a)/b$ から

$$
I_1 \approx 0.331, \qquad I_2 \approx 1.419
$$

$I_1 < I < I_2$ では固定点は不安定で、軌道は固定点のまわりの閉じた軌道（**リミットサイクル**）に近づく。これが反復発火で、$v$ の振れ幅は約 3.8 になる。$\det J > 0$ のまま $\mathrm{tr}\,J$ が符号を変えるので、固有値は純虚数の組を通って複素平面の右半分へ移る。このような安定性の変わり方を **Hopf 分岐**といい、9 章で詳しく扱う。
:::

この反復発火は、振れ幅が 0 から連続的に大きくなるのではなく、$I_1$ を少し超えるとすぐに約 3.8 の大きな振動になる。HH モデルで反復発火が有限の頻度から突然始まったこと（3 章）と同じ種類の振る舞いである。

## 興奮性と見かけの閾値

$I = 0$ の静止状態から、$v$ だけを急に $\Delta v$ 上げる（短い電流パルスに当たる）。

:::experiment[ずれの大きさと応答（数値実験）]
- $\Delta v = 0.55$：軌道は $v$ ヌルクラインの左の枝の近くを通って静止状態に戻る。$v$ の最大値は約 −0.46 にとどまる。
- $\Delta v = 0.56$：軌道は N 字の中央部分を越えて右の枝へ速く跳び、大きく遠回りして戻る。$v$ の最大値は約 1.64（活動電位）。

応答は $\Delta v \approx 0.556$ のごく狭い範囲で急に切り替わる。
:::

相平面で見ると、この境目は N 字の中央部分（傾きが正で、$v$ を増やす向きに流れが強まる部分）の付近にある。ずれがそこを越えるかどうかで、軌道は近道して戻るか、右の枝まで遠回りするかに分かれる。

:::established
FitzHugh–Nagumo モデルにも厳密な閾値はない。上の境目をさらに細かく調べると、境目から $10^{-4}$〜$10^{-8}$ ずらした範囲で、最大値が −0.2〜1.5 の中間の値をとる応答が現れ、応答は $\Delta v$ に対して連続的に変わる。$\varepsilon$ が小さいため、その変化がきわめて急で、実際上は全か無かに見える。HH モデルで「厳密な閾値はないが、実用上は全か無かに見える」（3 章）のと同じ構造で、相平面ではそれが軌道の形として見える。
:::

## 実装

:::implementation[固定点の安定性と、ずれへの応答]
```python
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

a, b, eps = 0.7, 0.8, 0.08
rhs = lambda t, y, I: [y[0] - y[0]**3 / 3 - y[1] + I, eps * (y[0] + a - b * y[1])]

def fixed_point(I):
    v = brentq(lambda v: v - v**3 / 3 - (v + a) / b + I, -3, 3)
    return v, (v + a) / b

for I in (0.0, 0.5):
    v, w = fixed_point(I)
    J = np.array([[1 - v * v, -1], [eps, -eps * b]])
    print(f"I = {I}: 固定点 v* = {v:.3f}, tr = {np.trace(J):+.3f}, 固有値 {np.round(np.linalg.eigvals(J), 3)}")

v0, w0 = fixed_point(0.0)
for dv in (0.55, 0.56):
    sol = solve_ivp(rhs, [0, 100], [v0 + dv, w0], args=(0.0,), max_step=0.05, rtol=1e-10, atol=1e-12)
    print(f"Δv = {dv}: v の最大値 {sol.y[0].max():+.2f}")
```
:::
