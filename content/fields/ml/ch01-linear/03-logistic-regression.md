---
id: ml.linear.03
title: ロジスティック回帰と最尤推定
field: ml
level: ub
estimated_minutes: 50
objectives:
  - 2 値分類をロジスティック回帰で表し、尤度と交差エントロピー損失の関係を説明できる
  - 損失の勾配とヘッセ行列を導き、Newton 法と勾配降下法で最尤推定を求められる
  - 完全に分離できるデータで最尤推定が存在しないことを説明し、正則化の必要性を述べられる
prerequisites: [ml.least-squares]
teaches: [ml.logistic-regression]
references:
  - ref: ref.islp-2023
  - ref: ref.bishop-prml
resume: |
  - $P(y = 1 \mid \mathbf x) = \sigma(\mathbf w^\top \mathbf x)$、$\sigma(z) = 1/(1 + e^{-z})$。
  - 負の対数尤度 $\sum[\log(1 + e^{z_i}) - y_i z_i]$（交差エントロピー）。勾配 $\sum(\sigma_i - y_i)\mathbf x_i$、ヘッセ行列 $\sum \sigma_i(1-\sigma_i)\mathbf x_i\mathbf x_i^\top$（正定値で凸）。
  - 2 つのガウス分布（各 100 点）：Newton 法は 5 回で収束（w = (−0.048, 2.117, 0.332)、正答率 85.5 %、ベイズ最適 84.9 %）。勾配降下は 64 回。
  - 完全に分離できるデータでは重みが際限なく増える（10・100・1000・10000 回で 2.73・4.69・6.92・9.21）。
problems: [p.ml.linear.0003, p.ml.linear.0004]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ml/test_linear.py::test_logistic_gradient_formula
    - checks/ml/test_linear.py::test_newton_converges_fast
    - checks/ml/test_linear.py::test_separable_data_diverges
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ml-ch01.md）。
authoring:
  by: ai-assisted
---

## 分類のためのモデル

BCI では、「右手の想像か左手の想像か」のように、神経信号から 2 つのクラスのどちらかを当てる問題がよく出てくる。線形回帰で $y \in \{0, 1\}$ を直接予測すると、予測が 0〜1 の範囲を外れ、確率として解釈できない。そこで、線形な量をシグモイド関数で 0〜1 に押し込む。

:::definition[ロジスティック回帰]
$$
P(y = 1 \mid \mathbf x) = \sigma(\mathbf w^\top \mathbf x)
$$

$$
\sigma(z) = \frac{1}{1 + e^{-z}}
$$
:::

$\mathbf w^\top \mathbf x = 0$ が 2 つのクラスの境界（確率 0.5）になる。境界は直線（平面）なので、ロジスティック回帰は**線形分類器**である。$\mathbf w^\top \mathbf x$ はクラス 1 の対数オッズ $\log[P/(1-P)]$ に等しい。

## 最尤推定

$\mathbf w$ は、観測されたラベルの確率（**尤度**）を最大にするように選ぶ。各データが独立なら、尤度は $\prod_i P(y_i \mid \mathbf x_i)$ である。対数をとって符号を反転させ、最小化する問題に直す。

:::derivation[負の対数尤度とその勾配]
$z_i = \mathbf w^\top \mathbf x_i$、$\sigma_i = \sigma(z_i)$ とすると、負の対数尤度は

$$
L(\mathbf w) = \sum_i \Big[\log(1 + e^{z_i}) - y_i z_i\Big]
$$

これを微分すると

$$
\nabla L = \sum_i (\sigma_i - y_i)\, \mathbf x_i
$$

$$
\nabla^2 L = \sum_i \sigma_i(1 - \sigma_i)\, \mathbf x_i \mathbf x_i^\top
$$

となる。
:::

$L$ は**交差エントロピー損失**とも呼ばれ、深層学習の分類でも同じものを使う（4 章）。ヘッセ行列は半正定値なので $L$ は凸関数で、局所的な最小が全体の最小になる。ただし線形回帰と違い、$\nabla L = 0$ を解く式は閉じた形にならないので、反復法で解く。

### Newton 法と勾配降下法

- **勾配降下法**：$\mathbf w \leftarrow \mathbf w - \eta \nabla L$。1 回の計算は軽いが、学習率 $\eta$ の選び方に依存し、収束が遅いことがある。
- **Newton 法**：$\mathbf w \leftarrow \mathbf w - (\nabla^2 L)^{-1}\nabla L$。2 次の情報を使うので収束が速いが、ヘッセ行列の逆行列（$p \times p$）が必要。

:::example[2 つのガウス分布の分類]
平均 $(-1, 0)$ と $(1, 0.5)$、分散 1 の 2 次元ガウス分布から 100 点ずつ。

- Newton 法：5 回で収束。負の対数尤度 68.393、$\mathbf w = (-0.048, 2.117, 0.332)$（切片と 2 つの係数）、学習データの正答率 85.5 %。
- 勾配降下法（$\eta = 0.01$）：同じ値に $10^{-6}$ まで近づくのに 64 回。
:::

この 2 つの分布は重なっているので、どんな分類器でも 100 % にはならない。同じ共分散のガウス分布どうしなら、最適な境界は直線で、その正答率（ベイズ最適）は $\Phi(d/2)$（$d$ は平均の間の距離 $\sqrt{4.25}$）$= 0.849$ である。ロジスティック回帰の 85.5 % は、この限界とほぼ同じである（学習データでの値なので、わずかに楽観的）。

## 完全に分離できるとき

逆に、2 つのクラスを直線で完全に分けられる場合には、困ったことが起きる。

:::example[分離できるデータ]
$x = -2, -1$ がクラス 0、$x = 1, 2$ がクラス 1 の 4 点。勾配降下（学習率 0.5）で傾きを推定すると

| 反復回数 | 10 | 100 | 1000 | 10000 |
| --- | --- | --- | --- | --- |
| 傾き | 2.73 | 4.69 | 6.92 | 9.21 |

と、際限なく大きくなる。負の対数尤度は 0 に向かって減り続ける。
:::

傾きを大きくするほど、すべての点の予測確率が 0 か 1 に近づき、尤度は 1 に近づく。最大値は傾き無限大の極限でしか達成されないので、**最尤推定は存在しない**。勾配降下を止めた反復回数によって、結果が変わってしまう。

特徴量の数が試行数に比べて多いとき（チャネル数の多い神経信号ではよくある）、学習データはたいてい完全に分離できてしまう。このとき、2 項の正則化（係数の大きさへの罰則）を加えると、損失が有限の点で最小になり、推定が安定する。実際のソフトウェアのロジスティック回帰の多くが、既定で正則化を入れているのはこのためである。
