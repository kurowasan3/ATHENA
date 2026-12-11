---
id: mn.synapse.03
title: 興奮・抑制回路
field: mn
level: gr
estimated_minutes: 60
objectives:
  - 興奮性・抑制性の 2 集団の発火率モデルを書き、固定点のまわりで線形化できる
  - ヤコビ行列の跡と行列式から、安定性と減衰振動の有無を判定できる
  - 抑制で安定化された回路（ISN）で、抑制性細胞への入力が逆説的な応答を生む理由を説明できる
prerequisites: [mn.rate-model, mn.synapse-model]
teaches: [mn.ei-circuit]
references:
  - ref: ref.wilson-cowan-1972
  - ref: ref.tsodyks-1997-paradoxical
  - ref: ref.dayan-abbott-2001
resume: |
  - 線形化した E-I 回路：$\tau_E\dot E = -E + w_{EE}E - w_{EI}I + h_E$、$\tau_I \dot I = -I + w_{IE}E - w_{II}I + h_I$。
  - 安定の条件：ヤコビ行列の跡が負かつ行列式が正。行列式は $D/(\tau_E\tau_I)$、$D = (1 - w_{EE})(1 + w_{II}) + w_{EI}w_{IE}$。
  - $w_{EE} = 2$、$w_{EI} = 2.5$、$w_{IE} = 3$、$w_{II} = 1$、$\tau_E = 10$ ms、$\tau_I = 5$ ms：固有値 $-0.15 \pm 0.296i$ /ms、約 47 Hz の減衰振動。
  - $w_{EE} > 1$ で E だけでは不安定なのに全体が安定な回路（ISN）では、I への入力を増やすと I の定常値が下がる（$dI/dh_I = (1 - w_{EE})/D = -0.18$）。
problems: [p.mn.synapse.0004]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_synapse.py::test_ei_linear_stability_and_oscillation
    - checks/mn/test_synapse.py::test_inhibition_stabilized_paradox
    - checks/mn/test_synapse.py::test_ei_instability_boundaries
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch08.md）。
authoring:
  by: ai-assisted
---

## 2 つの集団

大脳皮質の局所回路は、おおまかに 2 種類の細胞からなる。

- **興奮性細胞**（錐体細胞など、全体の約 8 割）：互いに、そして抑制性細胞に、興奮性の入力を送る。
- **抑制性細胞**（介在細胞）：興奮性細胞と、ほかの抑制性細胞に、抑制性の入力を送る。

6 章 3 項では、自己興奮だけをもつ 1 集団の発火率モデルを調べた。ここでは抑制性の集団を加え、2 集団の回路にする。このような 2 集団のモデルは、Wilson と Cowan（1972）にさかのぼる。

## 線形化したモデル

非線形の 2 集団のモデルは、固定点のまわりで線形化すると扱いやすい。固定点からのずれを改めて $E$、$I$ と書き、f-I 曲線の傾きを結合の強さに含めてしまうと、次の形になる。

:::definition[線形の E-I 回路]
$$
\begin{aligned}
\tau_E \frac{dE}{dt} &= -E + w_{EE}\,E - w_{EI}\,I + h_E \\
\tau_I \frac{dI}{dt} &= -I + w_{IE}\,E - w_{II}\,I + h_I
\end{aligned}
$$

$w_{XY} \ge 0$ は集団 $Y$ から集団 $X$ への結合の強さ（符号は式に書き込んだ）、$h_E$、$h_I$ は外からの入力である。
:::

$w_{EE}$ は興奮性細胞どうしの再帰的な結合、$w_{EI}$ は抑制性から興奮性への結合、と読む。

### 安定性

入力 $h$ を除いた右辺の係数をヤコビ行列にまとめる。

$$
J = \begin{pmatrix} \dfrac{w_{EE} - 1}{\tau_E} & -\dfrac{w_{EI}}{\tau_E} \\[2mm] \dfrac{w_{IE}}{\tau_I} & -\dfrac{1 + w_{II}}{\tau_I} \end{pmatrix}
$$

5 章で学んだように、2 次元の線形系が安定であるための条件は、跡が負で行列式が正であることだった。

$$
\begin{aligned}
\operatorname{tr} J &= \frac{w_{EE} - 1}{\tau_E} - \frac{1 + w_{II}}{\tau_I} < 0 \\
\det J &= \frac{D}{\tau_E \tau_I} > 0
\end{aligned}
$$

ここで

$$
D = (1 - w_{EE})(1 + w_{II}) + w_{EI}\, w_{IE}
$$

である。$w_{EI}w_{IE}$ の項が、興奮 → 抑制 → 興奮という負のフィードバックの強さを表している。

:::example[w_EE = 2、w_EI = 2.5、w_IE = 3、w_II = 1、τ_E = 10 ms、τ_I = 5 ms]
- 跡 $= 0.1 - 0.4 = -0.3$ /ms、$D = -2 + 7.5 = 5.5$、行列式 $= 0.11$ /ms²。どちらの条件も満たすので安定。
- 固有値は $-0.15 \pm 0.296i$ /ms。複素数なので、ずれは振動しながら減衰する。
- 減衰の時定数は約 6.7 ms、振動の周波数は約 47 Hz。
:::

興奮が抑制を呼び、抑制が興奮を下げ、それで抑制も下がり……という遅れのあるやりとりが、減衰振動を生む。皮質で見られるガンマ帯域（30〜80 Hz 程度）の振動の一部は、このような E-I の相互作用で生じると考えられている。ただし周波数は、時定数（シナプスの時定数を含む）と結合の強さで大きく変わる。上の 47 Hz は、このパラメータでの値にすぎない。

### 不安定になる境目

$w_{EE}$ を大きくしていくと、どこかで安定性が失われる。上の例で他のパラメータを固定すると

- 行列式が 0 になるのは $w_{EE} = 1 + \dfrac{w_{EI} w_{IE}}{1 + w_{II}} = 4.75$
- 跡が 0 になるのは $w_{EE} = 1 + \dfrac{\tau_E (1 + w_{II})}{\tau_I} = 5$

で、先に行列式の条件が破れる。このとき固有値の 1 つが正の実数になり、活動は振動せずに暴走する（非線形のモデルでは別の固定点に移る）。$\tau_I$ が長い場合には跡の条件が先に破れ、持続的な振動（Hopf 分岐、9 章）が生じる。

## 抑制で安定化された回路

上の例では $w_{EE} = 2 > 1$ なので、抑制がなければ（$w_{EI} = 0$）、興奮性の集団は

$$
\tau_E \frac{dE}{dt} = (w_{EE} - 1)\,E
$$

となり、時定数 10 ms で指数関数的に暴走する。それでも回路全体が安定なのは、抑制が素早く追いかけて引き戻しているからである。

このように、興奮性の集団だけでは不安定で、抑制によって安定化されている回路を **ISN**（inhibition-stabilized network、抑制で安定化された回路）という。

### 逆説的な効果

ISN には、直観に反する性質がある。抑制性の集団に外から興奮性の入力を加える（$h_I$ を増やす）と、何が起きるか。

:::derivation[定常状態の変化]
定常状態では $dE/dt = dI/dt = 0$ なので

$$
\begin{pmatrix} 1 - w_{EE} & w_{EI} \\ -w_{IE} & 1 + w_{II} \end{pmatrix}
\begin{pmatrix} E \\ I \end{pmatrix}
= \begin{pmatrix} h_E \\ h_I \end{pmatrix}
$$

を解いて

$$
\frac{\partial I}{\partial h_I} = \frac{1 - w_{EE}}{D}, \qquad \frac{\partial E}{\partial h_I} = -\frac{w_{EI}}{D}
$$

となる。回路が安定なら $D > 0$ である。
:::

$w_{EE} > 1$（ISN）なら $\partial I / \partial h_I < 0$。抑制性細胞を直接興奮させたのに、新しい定常状態では抑制性細胞の発火が**下がる**。上の例では

- $\partial I/\partial h_I = -1/5.5 \approx -0.18$
- $\partial E/\partial h_I = -2.5/5.5 \approx -0.45$

である。比べのために $w_{EE} = 0.5$（ISN でない）とすると、$\partial I/\partial h_I \approx +0.059$ と、ふつうの向きに増える。

仕組みは次のように説明できる。$h_I$ を増やすと、まず $I$ が上がり、$E$ が下がる。ISN では興奮性の集団が強い自己興奮で増幅しているので、$E$ が下がると興奮性の入力が大きく減り、$I$ への興奮性の入力も大きく減る。この減り方が、外から加えた $h_I$ を上回るのである。最終的に、$E$ も $I$ も下がった状態に落ち着く。

Tsodyks ら（1997）は、この逆説的な応答が、興奮性の結合が強く興奮性の集団だけでは不安定になっていることの目印になると指摘した。抑制性細胞を光遺伝学で刺激する実験で、この効果を探して皮質が ISN の状態にあるかを調べる研究も行われている。

:::open-problem[皮質はいつ ISN なのか]
マウスの視覚野などで、抑制性細胞を光遺伝学的に刺激したときの逆説的な応答が報告されている。ただし、実際の皮質には複数の種類の抑制性細胞（PV、SST、VIP など）があり、1 つの抑制性の集団にまとめた上のモデルとは事情が違う。どの種類の細胞を刺激するか、どの状態（覚醒、麻酔、感覚刺激の有無）で調べるかによって、結果の解釈が変わりうる。
:::

:::implementation[ISN の逆説的な効果を確かめる]
```python
import numpy as np

wEE, wEI, wIE, wII = 2.0, 2.5, 3.0, 1.0
A = np.array([[1 - wEE, wEI], [-wIE, 1 + wII]])

base = np.linalg.solve(A, [1.0, 0.0])      # h_E = 1, h_I = 0
more = np.linalg.solve(A, [1.0, 0.1])      # 抑制性の集団に入力を追加
print("E:", base[0].round(3), "->", more[0].round(3))
print("I:", base[1].round(3), "->", more[1].round(3))

tauE, tauI = 10.0, 5.0
J = np.array([[(wEE - 1) / tauE, -wEI / tauE], [wIE / tauI, -(1 + wII) / tauI]])
print("固有値 [1/ms]:", np.linalg.eigvals(J).round(3))
```
:::

線形のモデルでは、$h_E$ を小さくしすぎると $E$ や $I$ が負になりうる。発火頻度は負にならないので、実際には非線形のモデル（しきい値つきの f-I 曲線など）で確かめる必要がある。上の結論は、両方の集団が発火している固定点のまわりでの性質である。
