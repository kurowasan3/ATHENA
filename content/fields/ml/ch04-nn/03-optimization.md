---
id: ml.nn.03
title: 最適化手法と初期化
field: ml
level: ua
estimated_minutes: 50
objectives:
  - 条件数の悪い問題で勾配降下法が遅くなる理由と、学習率の上限を説明できる
  - 確率的勾配降下法、モーメンタム、Adam の更新式を書ける
  - 重みの初期化の尺度が、深いネットワークの信号の大きさを決めることを説明できる
prerequisites: [ml.backprop]
teaches: [ml.optimizers]
references:
  - ref: ref.goodfellow-dl
  - ref: ref.kingma-ba-2015
  - ref: ref.he-2015-init
resume: |
  - 2 次関数 (x² + 100y²)/2（条件数 100）：勾配降下は学習率 2/100 を超えると発散、最適な学習率でも 444 回。重球法（モーメンタム）は 69 回、Adam は 82 回。
  - SGD：ミニバッチの勾配で更新。モーメンタム：勾配の指数移動平均。Adam：さらに勾配の 2 乗の移動平均で成分ごとに尺度をそろえる。
  - moons の MLP：200 エポック後の学習損失 SGD 0.078、モーメンタム 0.034、Adam 0.040。テスト正答率はどれも約 0.96。
  - ReLU 20 層：重みの標準偏差 √(1/n) では信号が 1 層ごとに 1/√2 倍（20 層で 0.001）。He 初期化 √(2/n) なら大きさが保たれる。
problems: [p.ml.nn.0003, p.ml.nn.0004]
papers:
  - doi: "10.48550/arXiv.1412.6980"
    citation: "Kingma DP, Ba J. Adam: A method for stochastic optimization. ICLR (2015). arXiv:1412.6980."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ml/test_nn.py::test_optimizers_on_ill_conditioned_quadratic
    - checks/ml/test_nn.py::test_optimizers_on_mlp
    - checks/ml/test_nn.py::test_initialization_scale_through_depth
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ml-ch04.md）。
authoring:
  by: ai-assisted
---

## 勾配降下法の難しさ

2 項で勾配が求まるようになった。あとは $\boldsymbol\theta \leftarrow \boldsymbol\theta - \eta \nabla L$ を繰り返せばよいが、学習率 $\eta$ の選び方と収束の速さが問題になる。

最小点のまわりでは、損失はほぼ 2 次関数 $\tfrac12 \boldsymbol\theta^\top H \boldsymbol\theta$（$H$ はヘッセ行列）で近似できる。ヘッセ行列の最大・最小の固有値を $\lambda_{\max}, \lambda_{\min}$、その比を**条件数** $\kappa$ とすると、

- 曲率の大きい方向で発散しないためには $\eta < 2/\lambda_{\max}$
- そのとき、曲率の小さい方向へは 1 回に $\eta\lambda_{\min} < 2/\kappa$ の割合しか進まない

ので、条件数が大きいと収束が非常に遅くなる。

:::example[条件数 100 の 2 次関数]
$f = (x^2 + 100y^2)/2$ を $(1, 1)$ から、$f < 10^{-6}$ になるまで最小化する。

| 方法 | 反復回数 |
| --- | --- |
| 勾配降下（学習率 0.021） | 発散 |
| 勾配降下（最適な一定の学習率 2/101） | 444 |
| 重球法（最適なモーメンタム） | 69 |
| Adam（学習率 0.1） | 82 |
:::

勾配降下で 1 回あたりに誤差が縮む割合は、最適な学習率でも $(\kappa - 1)/(\kappa + 1) = 99/101 \approx 0.980$ にとどまる。

## モーメンタム

谷の底に沿ってゆっくり進み、谷を横切る方向には振動する、というのが勾配降下の遅さの正体である。そこで、過去の勾配を積み上げた「速度」で進む。

:::definition[モーメンタム（重球法）]
$$
\mathbf v \leftarrow \beta \mathbf v - \eta \nabla L, \qquad \boldsymbol\theta \leftarrow \boldsymbol\theta + \mathbf v
$$
:::

谷を横切る方向の勾配は符号が交互に変わって打ち消し合い、底に沿った方向の勾配は積み重なって加速する。2 次関数で $\eta = 4/(\sqrt{\lambda_{\max}} + \sqrt{\lambda_{\min}})^2$、$\beta = \big((\sqrt\kappa - 1)/(\sqrt\kappa + 1)\big)^2$ と選ぶと、1 回に縮む割合は $(\sqrt\kappa - 1)/(\sqrt\kappa + 1) = 9/11 \approx 0.818$ に改善する。上の例では 444 回が 69 回になった。

## 確率的勾配降下法と Adam

データ全体の損失の勾配を毎回計算するのは重いので、ランダムに選んだ数十〜数百個（**ミニバッチ**）の勾配で代用する。これが**確率的勾配降下法**（SGD）である。勾配に雑音が入るが、1 回の更新が軽く、データ全体を何周も（何**エポック**も）回せる。

**Adam** は、モーメンタムに加えて、勾配の 2 乗の移動平均で成分ごとに学習率を割る。

:::definition[Adam]
$$
\mathbf m \leftarrow \beta_1 \mathbf m + (1 - \beta_1)\mathbf g
$$

$$
\mathbf s \leftarrow \beta_2 \mathbf s + (1 - \beta_2)\mathbf g^2
$$

$$
\boldsymbol\theta \leftarrow \boldsymbol\theta - \eta\, \frac{\hat{\mathbf m}}{\sqrt{\hat{\mathbf s}} + \epsilon}
$$

$\hat{\mathbf m} = \mathbf m/(1 - \beta_1^t)$、$\hat{\mathbf s} = \mathbf s/(1 - \beta_2^t)$ は初期値 0 による偏りの補正（$t$ は更新の回数）。標準的な値は $\beta_1 = 0.9$、$\beta_2 = 0.999$、$\epsilon = 10^{-8}$。
:::

勾配の大きい成分は小さく、小さい成分は大きく進むので、パラメータごとの尺度の違いに強い。学習率の調整があまり要らないことから、深層学習で最もよく使われる方法の 1 つになっている。

:::example[moons の MLP を 3 つの方法で学習]
1 項の MLP（隠れ層 16・16）を、ミニバッチ 20 で 200 エポック学習した。学習データの損失は

| 方法 | 10 エポック | 50 エポック | 200 エポック | テスト正答率 |
| --- | --- | --- | --- | --- |
| SGD（学習率 0.1） | 0.320 | 0.238 | 0.078 | 0.962 |
| モーメンタム（0.1、β = 0.9） | 0.204 | 0.078 | 0.034 | 0.961 |
| Adam（0.01） | 0.299 | 0.090 | 0.040 | 0.958 |
:::

モーメンタムと Adam は SGD より速く損失を下げた。ただし、テスト正答率はどれもほぼ同じである。**学習の速さと汎化性能は別の問題**で、損失を速く下げる方法がよいモデルを与えるとは限らない。どの方法が速いかも、学習率や問題によって入れ替わる。

## 初期化

深いネットワークでは、重みの初期値の大きさも重要になる。各層で信号が少しずつ縮んだり膨らんだりすると、層を重ねるうちに 0 や無限大になってしまい、逆伝播の勾配も同じように消えたり爆発したりする。

入力が $n$ 個の ReLU 層で、重みを分散 $s^2$ の正規分布で初期化すると、出力の 2 乗平均は入力の $n s^2/2$ 倍になる（ReLU が半分を 0 にするため）。これを 1 に保つには $s = \sqrt{2/n}$ とすればよい。これを **He 初期化**という。

:::example[ReLU を 20 層重ねる]
幅 256 の ReLU 層を 20 段重ね、標準正規の入力を通したときの出力の二乗平均平方根は

| 重みの標準偏差 | 1 層 | 5 層 | 10 層 | 20 層 |
| --- | --- | --- | --- | --- |
| 0.01 | 0.11 | 1.9×10⁻⁵ | 3.7×10⁻¹⁰ | 1.2×10⁻¹⁹ |
| $\sqrt{1/n}$ | 0.71 | 0.21 | 0.037 | 0.001 |
| $\sqrt{2/n}$（He） | 1.0 | 1.0 | 1.1 | 0.83 |
:::

$\sqrt{1/n}$ では 1 層ごとに $1/\sqrt 2$ 倍になり、20 層で $2^{-10} \approx 0.001$ まで縮む。He 初期化では大きさがほぼ保たれる（20 層で 0.83 なのは、有限の幅による揺らぎ）。tanh のように 0 のまわりで傾き 1 の活性化関数では、$\sqrt{1/n}$ 程度（Xavier 初期化）が使われる。
