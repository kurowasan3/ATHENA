---
id: ml.svm.02
title: 双対問題とサポートベクター
field: ml
level: ua
estimated_minutes: 50
objectives:
  - Lagrange の未定乗数法で SVM の双対問題を導ける
  - KKT 条件から、解がサポートベクターだけで決まることを説明できる
  - 双対問題で、データが内積だけを通して現れることを確かめられる
prerequisites: [ml.max-margin]
teaches: [ml.svm-dual]
references:
  - ref: ref.esl-2009
  - ref: ref.bishop-prml
resume: |
  - 双対問題：$\max_{\boldsymbol\alpha} \sum_i \alpha_i - \tfrac12\sum_{i,j}\alpha_i\alpha_j y_i y_j \mathbf x_i^\top\mathbf x_j$、条件 $0 \le \alpha_i \le C$、$\sum_i \alpha_i y_i = 0$。
  - 解から $\mathbf w = \sum_i \alpha_i y_i \mathbf x_i$。$\alpha_i > 0$ の点がサポートベクター。
  - 3 点の例：α = (1/2, 1/2, 1)、w = (1, 1)、双対の最大値 1 = ‖w‖²/2。
  - KKT：α = 0 なら y f ≥ 1、0 < α < C なら y f = 1、α = C なら y f ≤ 1。ガウスの例（C = 1）では 64 個のサポートベクターのうち 3 個が端、61 個が内側。
problems: [p.ml.svm.0004]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ml/test_svm.py::test_dual_three_points_exact
    - checks/ml/test_svm.py::test_kkt_soft_margin
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ml-ch02.md）。
authoring:
  by: ai-assisted
---

## なぜ双対問題を考えるか

1 項の SVM は、そのまま 2 次計画問題として解ける。それでも双対問題に書き直すのは、

1. 解が一部のデータ（サポートベクター）だけで決まることがはっきりする
2. データが**内積 $\mathbf x_i^\top \mathbf x_j$ だけ**を通して現れ、3 項のカーネル法につながる

からである。

## 双対問題の導出

:::derivation[ソフトマージン SVM の双対問題]
1 項の条件 $y_i f(\mathbf x_i) \ge 1 - \xi_i$ と $\xi_i \ge 0$ に乗数 $\alpha_i \ge 0$、$\mu_i \ge 0$ を割り当てて、Lagrange 関数をつくる。

$$
\begin{aligned}
\mathcal L ={}& \frac12\|\mathbf w\|^2 + C\sum_i \xi_i - \sum_i \mu_i \xi_i \\
&- \sum_i \alpha_i \big[y_i(\mathbf w^\top \mathbf x_i + b) - 1 + \xi_i\big]
\end{aligned}
$$

$\mathbf w$、$b$、$\xi_i$ で微分して 0 とおくと

$$
\mathbf w = \sum_i \alpha_i y_i \mathbf x_i
$$

$$
\sum_i \alpha_i y_i = 0, \qquad \alpha_i + \mu_i = C
$$

これを $\mathcal L$ に代入すると、$\mathbf w, b, \boldsymbol\xi$ が消えて

$$
\max_{\boldsymbol\alpha}\ \sum_i \alpha_i - \frac12 \sum_{i,j} \alpha_i \alpha_j y_i y_j\, \mathbf x_i^\top \mathbf x_j
$$

条件は $\sum_i \alpha_i y_i = 0$ と、$\mu_i \ge 0$ から $0 \le \alpha_i \le C$。
:::

ハードマージンは $C \to \infty$ の場合で、上限 $\alpha_i \le C$ がなくなる。この問題は凸なので、双対問題の最大値は元の問題の最小値に一致する（**強双対性**）。

:::example[3 点の例を双対で解く]
1 項の 3 点（$(2,0)$、$(0,2)$ が $+1$、原点が $-1$）では、原点との内積がすべて 0 なので、双対の目的関数は

$$
\alpha_1 + \alpha_2 + \alpha_3 - 2\alpha_1^2 - 2\alpha_2^2
$$

条件 $\alpha_1 + \alpha_2 = \alpha_3$ を代入して最大化すると $\boldsymbol\alpha = (1/2,\ 1/2,\ 1)$。

- $\mathbf w = \sum_i \alpha_i y_i \mathbf x_i$ を計算すると $(1, 1)$ で、1 項の解と一致する。
- 双対の最大値は 1 で、元の問題の最小値 $\tfrac12\|\mathbf w\|^2 = 1$ と等しい。
:::

## KKT 条件とサポートベクター

最適解では、乗数と条件の間に**相補性**が成り立つ：$\alpha_i[y_i f(\mathbf x_i) - 1 + \xi_i] = 0$、$\mu_i \xi_i = 0$。これを場合分けすると

| $\alpha_i$ | 点の位置 |
| --- | --- |
| $0$ | マージンの外側（$y_i f \ge 1$）。解に寄与しない |
| $0 < \alpha_i < C$ | マージンのちょうど端（$y_i f = 1$） |
| $C$ | マージンの内側か、誤分類（$y_i f \le 1$） |

$\mathbf w = \sum_i \alpha_i y_i \mathbf x_i$ に寄与するのは $\alpha_i > 0$ の点、つまり**サポートベクター**だけである。

:::example[ガウスの例で確かめる]
1 項の重なる 2 つのガウス分布（$C = 1$）で解くと、200 点のうちサポートベクターは 64 個。

- $0 < \alpha_i < C$：3 個。いずれも $y_i f(\mathbf x_i) = 1$（数値誤差の範囲で）
- $\alpha_i = C$：61 個。いずれも $y_i f \le 1$
- $\alpha_i = 0$：残りの 136 個。いずれも $y_i f \ge 1$
- $\sum_i \alpha_i y_i = 0$
:::

クラスが重なっているので、サポートベクターの大部分はマージンの内側の点（$\alpha = C$）である。切片 $b$ は、マージンの端の点（$0 < \alpha < C$）で $y_i f(\mathbf x_i) = 1$ となるように決める。

## 内積だけで書ける

双対問題にも、分類の式

$$
f(\mathbf x) = \sum_i \alpha_i y_i\, \mathbf x_i^\top \mathbf x + b
$$

にも、データは**内積の形でしか現れない**。座標そのものは要らず、どの 2 点の間の内積さえ計算できればよい。この観察が、次の項のカーネル法の出発点になる。
