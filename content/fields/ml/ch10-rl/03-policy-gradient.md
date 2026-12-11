---
id: ml.rl.03
title: 方策勾配法
field: ml
level: gr
estimated_minutes: 45
objectives:
  - 方策をパラメータで表し、期待報酬の勾配を対数尤度の勾配の期待値として書ける（方策勾配定理の最も簡単な場合）
  - REINFORCE の更新式を書き、基準（ベースライン）を引いても勾配が偏らないことを示せる
  - 基準が勾配の推定の分散を減らすことを、厳密な計算とシミュレーションで確かめられる
prerequisites: [ml.mdp, ml.optimizers]
teaches: [ml.policy-gradient]
references:
  - ref: ref.sutton-barto
  - ref: ref.williams-1992
resume: |
  - $\nabla_\theta J = \mathbb E_{a\sim\pi_\theta}[r\,\nabla_\theta\log\pi_\theta(a)]$。報酬を微分しなくてよい。
  - 基準 b を引いた $(r - b)\nabla\log\pi$ も偏りのない推定量（$\mathbb E[\nabla\log\pi] = 0$）。
  - 3 本腕のバンディット（当たり確率 0.2・0.5・0.8）、一様な方策：真の勾配 (−0.1, 0, 0.1)。推定量の分散は b = 0 で 0.313、b = 0.5 で 0.147（厳密）。
  - 500 回の学習で最良の腕の確率が 0.9 を超えた割合：基準なし 94.5 %、基準あり 100 %。
problems: [p.ml.rl.0004]
papers:
  - doi: "10.1007/BF00992696"
    citation: "Williams RJ. Simple statistical gradient-following algorithms for connectionist reinforcement learning. Machine Learning 8: 229–256 (1992)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ml/test_rl.py::test_policy_gradient_variance_with_baseline
    - checks/ml/test_rl.py::test_reinforce_training
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ml-ch10.md）。
authoring:
  by: ai-assisted
---

## 方策を直接学ぶ

2 項の方法は、価値関数を学んでから、それを最大にする行動を選んだ。**方策勾配法**は、方策そのものをパラメータ $\theta$ で表し（たとえばニューラルネットワークの出力をソフトマックスに通す）、期待報酬 $J(\theta)$ を勾配上昇法で直接大きくする。

行動が連続的なとき（カーソルの速度、ロボットアームの関節のトルク）、2 項の $\max_a$ を計算するのは難しいが、方策勾配法なら「平均がネットワークの出力で決まる正規分布から行動を選ぶ」ように自然に扱える。

## 勾配の計算

報酬は環境が返すもので、$\theta$ で微分することはできない。それでも勾配は求まる。

:::derivation[対数尤度の勾配の形（1 ステップの場合）]
行動 $a$ を確率 $\pi_\theta(a)$ で選び、報酬 $r(a)$ を受け取るとする。

$$
\nabla_\theta J = \nabla_\theta \sum_a \pi_\theta(a)\, \bar r(a) = \sum_a \pi_\theta(a)\, \nabla_\theta \log \pi_\theta(a)\, \bar r(a)
$$

（$\bar r(a)$ は報酬の期待値。$\nabla \pi = \pi\,\nabla\log\pi$ を使った）。つまり

$$
\nabla_\theta J = \mathbb E_{a \sim \pi_\theta}\big[r\, \nabla_\theta \log \pi_\theta(a)\big]
$$
:::

右辺は期待値なので、実際に行動して得た 1 つの $(a, r)$ で偏りなく推定できる。これが **REINFORCE**（Williams、1992）である。

$$
\theta \leftarrow \theta + \eta\, r\, \nabla_\theta \log \pi_\theta(a)
$$

よい報酬を得た行動の確率を上げ、悪い報酬の行動の確率を下げる、という直観どおりの更新になっている。複数ステップの問題では、$r$ をその時刻以降の収益 $G_t$ に置き換える（方策勾配定理）。

## 基準を引く

この推定量は偏りはないが、**分散が大きい**。報酬がいつも正なら、どの行動をとってもその確率を上げようとし、その差でしか正しい方向に進まないからである。

そこで、行動によらない**基準** $b$ を引く。

$$
\theta \leftarrow \theta + \eta\, (r - b)\, \nabla_\theta \log \pi_\theta(a)
$$

$\mathbb E_a[\nabla\log\pi_\theta(a)] = \nabla\sum_a \pi_\theta(a) = \nabla 1 = 0$ なので、$b$ を引いても勾配の期待値は変わらない。一方、$b$ を平均的な報酬に近く選ぶと、「平均よりよかった行動の確率を上げ、悪かった行動の確率を下げる」ことになり、分散が減る。

:::example[3 本腕のバンディット]
当たり（報酬 1）の確率がそれぞれ 0.2、0.5、0.8 の 3 つの行動。方策はソフトマックス $\pi_k = e^{\theta_k}/\sum_j e^{\theta_j}$ で、$\theta = 0$（一様）のとき、期待報酬は $J = 0.5$、真の勾配は $\pi_k(p_k - J) = (-0.1,\ 0,\ 0.1)$ である。

推定量 $(r - b)\nabla\log\pi$ の分散（3 成分の和）を厳密に計算すると

| 基準 | 分散 |
| --- | --- |
| $b = 0$ | 47/150 ≈ 0.313 |
| $b = J = 0.5$ | 22/150 ≈ 0.147 |
:::

基準を引くだけで分散は半分以下になった。実際の学習でも違いが出る。

:::example[学習の比較]
学習率 0.1 で 500 回更新する学習を、乱数を変えて 200 回行った。基準には報酬の移動平均を使った。

| | 最良の腕を選ぶ確率の平均 | その確率が 0.9 を超えた割合 |
| --- | --- | --- |
| 基準なし | 0.953 | 94.5 % |
| 基準あり | 0.954 | 100 % |
:::

平均ではほぼ同じだが、基準なしでは 200 回中 11 回、500 回の更新の後でも最良の腕を確信できていなかった。分散の大きい推定量では、運の悪い系列で学習が遅れたり、別の腕に向かったりすることがある。

基準として、状態ごとの価値の推定 $V(s)$ を使い、それも同時に学習する方法を **actor-critic**（行為者－批評者）という。方策（行為者）を方策勾配で、価値（批評者）を 2 項の TD 誤差で学ぶ。

## 強化学習と BCI

強化学習は、報酬さえ定義できれば、正解のラベルがない問題に使える。BCI では、

- 使用者に「どう動かしたかったか」を毎回尋ねることはできないが、課題の成功・失敗は観測できる
- 誤りに関連して現れる脳の反応（誤り関連電位）を、報酬（の代わり）として使える可能性がある

という理由から、デコーダの適応に強化学習を使う研究がある（11 章）。一方、強化学習は一般に多くの試行を必要とし、報酬の雑音にも弱い。少ない試行で安全に学習することが、実用上の課題になっている。
