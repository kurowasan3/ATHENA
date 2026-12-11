---
id: ml.rnn.02
title: 勾配消失と勾配爆発
field: ml
level: gr
estimated_minutes: 45
objectives:
  - BPTT の勾配がヤコビ行列の積になることを導き、勾配消失・爆発の原因を説明できる
  - 重みの尺度（スペクトル半径）と勾配の大きさの関係を数値で確かめられる
  - 勾配クリッピングの仕組みと限界を説明できる
prerequisites: [ml.rnn-basics]
teaches: [ml.vanishing-gradient]
references:
  - ref: ref.bengio-1994
  - ref: ref.pascanu-2013
  - ref: ref.goodfellow-dl
resume: |
  - $\partial\mathbf h_T/\partial\mathbf h_0 = \prod_t \mathrm{diag}(1 - \mathbf h_t^2)\,W$。各因子のノルムが 1 より小さいと指数関数的に消え、大きいと爆発する。
  - 線形 RNN では $W^T$。スペクトル半径 0.9 で 100 ステップ後 6.9×10⁻⁵、1.1 で 3.6×10⁴。
  - tanh RNN（隠れ 64）：重みの尺度 g = 0.5・1・1.5・3 で、100 ステップ後のヤコビ行列のノルムは 2×10⁻⁴²・10⁻¹⁶・1.7×10⁻⁴・10¹²。
  - 勾配クリッピング（ノルムが上限を超えたら縮める）で爆発は抑えられるが、消失は直らない。
problems: [p.ml.rnn.0002, p.ml.rnn.0004]
papers:
  - doi: "10.1109/72.279181"
    citation: "Bengio Y, Simard P, Frasconi P. Learning long-term dependencies with gradient descent is difficult. IEEE Transactions on Neural Networks 5: 157–166 (1994)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ml/test_rnn.py::test_bptt_jacobian_product
    - checks/ml/test_rnn.py::test_linear_rnn_spectral_radius
    - checks/ml/test_rnn.py::test_gradient_clipping_preserves_direction
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ml-ch06.md）。
authoring:
  by: ai-assisted
---

## 勾配は積になる

時刻 $T$ の損失が時刻 0 の状態にどう依存するかは、連鎖律で

:::derivation[時間方向のヤコビ行列の積]
$\mathbf h_t = \tanh(W\mathbf h_{t-1} + U\mathbf x_t + \mathbf b)$ から

$$
\frac{\partial \mathbf h_t}{\partial \mathbf h_{t-1}} = \mathrm{diag}\big(1 - \mathbf h_t^2\big)\, W
$$

なので

$$
\frac{\partial \mathbf h_T}{\partial \mathbf h_0} = \prod_{t=T}^{1} \mathrm{diag}\big(1 - \mathbf h_t^2\big)\, W
$$
:::

となる。$T$ 個の行列の積なので、各因子が平均して「1 より縮める」なら積は指数関数的に 0 に近づき（**勾配消失**）、「1 より伸ばす」なら指数関数的に大きくなる（**勾配爆発**）。4 章 3 項の深いネットワークの初期化と同じ問題だが、RNN では**同じ $W$ を何度もかける**ので、ずっと深刻になる。

### 線形の場合

tanh を除くと $\partial\mathbf h_T/\partial\mathbf h_0 = W^T$ で、その大きさは $W$ のスペクトル半径（固有値の絶対値の最大）$\rho$ でほぼ決まり、$\rho^T$ に比例して変わる。

:::example[スペクトル半径と W のべき]
64 × 64 のランダムな行列を、スペクトル半径が 0.9 と 1.1 になるように尺度を変えて、$\|W^t\|$（最大特異値）を計算した。

| $\rho$ | $t = 10$ | $t = 50$ | $t = 100$ |
| --- | --- | --- | --- |
| 0.9 | 0.91 | 0.014 | 6.9×10⁻⁵ |
| 1.1 | 6.8 | 310 | 3.6×10⁴ |
:::

スペクトル半径がわずか 0.2 違うだけで、100 ステップ後の大きさは 9 桁違う。$\rho = 0.9$ で $t = 10$ のノルムが 0.91 と $0.9^{10} = 0.35$ より大きいのは、非対称な行列では、固有値だけでは途中のふるまいが決まらないためである。

### tanh の場合

:::example[tanh RNN のヤコビ行列]
隠れ 64 個の tanh RNN（重みの標準偏差 $g/\sqrt{64}$、入力は標準正規）で、$\partial\mathbf h_t/\partial\mathbf h_0$ のノルムを計算した（5 回の幾何平均）。

| $g$ | 1 ステップ | 10 | 50 | 100 |
| --- | --- | --- | --- | --- |
| 0.5 | 0.84 | 2.1×10⁻⁴ | 3×10⁻²¹ | 2.1×10⁻⁴² |
| 1 | 1.7 | 0.14 | 3.9×10⁻⁸ | 9.6×10⁻¹⁷ |
| 1.5 | 2.5 | 3.7 | 0.055 | 1.7×10⁻⁴ |
| 3 | 5.1 | 250 | 7×10⁶ | 1.1×10¹² |
:::

tanh の傾き $1 - h^2$ は 1 以下なので、$g = 1$ でも勾配は消える。$g$ を大きくすると、tanh が飽和して傾きが小さくなる効果と、$W$ が伸ばす効果が競合し、$g = 3$ では爆発する。**ちょうどよい尺度の範囲は狭く、しかもその範囲でも 100 ステップの依存関係の勾配は小さい**。

勾配が消えると何が困るのか。損失の勾配は「各時刻からの寄与の和」なので、短い依存関係からの寄与だけが残り、長い依存関係（50 ステップ前の入力が今の出力に効く、など）は事実上学習されなくなる。Bengio ら（1994）は、情報を長く安定に保持することと、勾配が長い時間を伝わることが、素朴な RNN では両立しにくいことを論じた。

## 勾配クリッピング

勾配爆発には、簡単な対処法がある。勾配のノルムが上限 $c$ を超えたら、方向はそのままで大きさを $c$ に縮める。

$$
\mathbf g \leftarrow \mathbf g \cdot \min\!\left(1,\ \frac{c}{\|\mathbf g\|}\right)
$$

たとえば $\mathbf g = (300, -400)$、$c = 5$ なら $(3, -4)$ になる。ときどき現れる巨大な勾配で、それまでの学習が台無しになるのを防げる。

しかし、クリッピングは**勾配消失には効かない**。小さすぎる勾配を大きくしても、その中に長い依存関係の情報がほとんど含まれていないからである。消失への対処には、ネットワークの構造自体を変える必要がある。それが次の項の LSTM と GRU である。
