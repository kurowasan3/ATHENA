---
id: mn.decoding.03
title: Kalman フィルタによる連続量の復号
field: mn
level: gr
estimated_minutes: 60
objectives:
  - 状態方程式と観測方程式で、時間とともに変わる量の復号を定式化できる
  - Kalman フィルタの予測と更新の手順を、ガウスの組み合わせとして説明できる
  - 定常状態の誤差分散を Riccati 方程式から求め、シミュレーションと比べられる
prerequisites: [mn.bayesian-decoding]
teaches: [mn.kalman-decoding]
references:
  - ref: ref.wu-2006-kalman
  - ref: ref.dayan-abbott-2001
resume: |
  - 状態 $x_t = A x_{t-1} + w_t$（分散 $Q$）、観測 $\mathbf y_t = \mathbf H x_t + \mathbf v_t$（共分散 $R$）。
  - 予測：$m^- = A m$、$P^- = A^2 P + Q$。更新：精度を足す $1/P = 1/P^- + \mathbf H^\top R^{-1} \mathbf H$。
  - $A = 0.95$、$Q = 1$、観測の情報 1 の例：定常の予測分散 1.548、事後分散 0.608。各ステップの観測だけを使うと分散 1。
  - シミュレーション（20000 ステップ）で約 0.60 と約 1.00。
problems: [p.mn.decoding.0002]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_decoding.py::test_gaussian_posterior_combination
    - checks/mn/test_decoding.py::test_kalman_steady_state_closed_form
    - checks/mn/test_decoding.py::test_kalman_simulation_matches_riccati
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch12.md）。
authoring:
  by: ai-assisted
---

## 動いているものを追う

ここまでの復号は、1 回の試行で 1 つの刺激を推定する問題だった。BCI でカーソルや義手を動かすときには、時々刻々と変わる量（手の速度など）を、短い時間ごとの神経活動から連続的に推定し続ける必要がある。

各時刻の活動だけから推定すると、短い時間窓では情報が少なく、推定は大きく揺れる。しかし、手の速度は急には変わらない。直前の推定を「事前の知識」として使えば、推定は安定するはずである。これを最も簡単な形で実現するのが **Kalman フィルタ**である。

## 状態空間モデル

:::definition[線形ガウスの状態空間モデル]
**状態方程式**（状態がどう変わるか）：

$$
x_t = A\, x_{t-1} + w_t, \qquad w_t \sim N(0, Q)
$$

**観測方程式**（状態から神経活動がどう生じるか）：

$$
\mathbf y_t = \mathbf H\, x_t + \mathbf v_t, \qquad \mathbf v_t \sim N(0, R)
$$

$x_t$ は推定したい量（ここでは 1 次元の速度）、$\mathbf y_t$ は $N$ 個の細胞の発火頻度（平均を引いたもの）、$\mathbf H$ は各細胞が速度にどれだけ反応するか（線形のチューニング）である。
:::

観測方程式は、11 章のチューニング曲線を線形で近似し、ばらつきをガウスで近似したものと見ることができる。Wu ら（2006）は、サルの運動野の細胞の発火から手の位置・速度・加速度を復号するのに、この形のモデルを使った。

## Kalman フィルタの 2 つの手順

前の項のガウスどうしの組み合わせを、時間方向に繰り返すだけである。時刻 $t - 1$ までの観測を使った推定が、平均 $m_{t-1}$、分散 $P_{t-1}$ のガウスだとする。

:::derivation[予測と更新]
**予測**：状態方程式を使って、1 ステップ先の事前分布を作る。

$$
m_t^- = A\, m_{t-1}, \qquad P_t^- = A^2 P_{t-1} + Q
$$

**更新**：時刻 $t$ の観測で得られる情報を足す（精度の和）。

$$
\frac{1}{P_t} = \frac{1}{P_t^-} + \mathbf H^\top R^{-1} \mathbf H, \qquad
m_t = P_t \left(\frac{m_t^-}{P_t^-} + \mathbf H^\top R^{-1} \mathbf y_t\right)
$$
:::

$\mathbf H^\top R^{-1} \mathbf H = \sum_i H_i^2/R_i$（細胞が独立なとき）は、1 ステップの観測がもつ情報で、11 章の Fisher 情報と同じ役割をする。これを $I_\mathrm{obs}$ と書く。

更新の式は、教科書では「Kalman ゲイン」$K_t$ を使って $m_t = m_t^- + K_t(\mathbf y_t - \mathbf H m_t^-)$ と書かれることが多い。予測と実際の観測のずれ（イノベーション）で推定を修正する形である。上の精度の形と数学的に同じものである。

## 定常状態の精度

$A$、$Q$、$I_\mathrm{obs}$ が一定なら、分散 $P_t$ は時間とともにある値に収束する。

:::derivation[定常状態の Riccati 方程式]
予測分散の定常値 $P^-$ は

$$
P^- = A^2 \left(\frac{1}{P^-} + I_\mathrm{obs}\right)^{-1} + Q
$$

を満たす。$I_\mathrm{obs} = 1$ なら、整理して

$$
(P^-)^2 - (A^2 + Q - 1)\, P^- - Q = 0
$$

となる。
:::

:::example[A = 0.95、Q = 1、I_obs = 1]
- 状態そのものの定常分散：$Q/(1 - A^2) \approx 10.26$
- 各ステップの観測だけを使う推定（最小二乗）の分散：$1/I_\mathrm{obs} = 1$
- Kalman フィルタ：予測分散 $P^- \approx 1.548$、更新後の分散 $P^-/(1 + P^-) \approx 0.608$

20 個の細胞（$H_i = \pm\sqrt{0.2}$、$R_i = 4$、合計の情報 1）で 20000 ステップをシミュレーションすると、平均二乗誤差は Kalman フィルタで約 0.60、各ステップの最小二乗推定で約 1.00 となり、理論値とよく合う。
:::

過去の観測を状態方程式でつないで使うことで、誤差の分散は 4 割ほど減っている。$A$ が 1 に近い（状態がゆっくり変わる）ほど過去の情報が役に立ち、改善は大きくなる。

## 実際の BCI での注意

Kalman フィルタは BCI の復号器として広く使われてきたが、上のモデルの仮定は実際には近似にすぎない。

- **線形のチューニング**：実際のチューニングは余弦型や非線形で、運動の状態によって変わる。
- **ガウスのばらつき**：スパイク数はポアソン分布に近く、短い窓では特にガウスからずれる。
- **定常性**：記録される細胞やそのチューニングは、日ごと、あるいは同じ日の中でも変わる。

こうした仮定のずれに対して、点過程の尤度を使うフィルタ、非線形のフィルタ、復号器を定期的に較正し直す方法などが提案されている。13 章では、実際の BCI の論文を読み、どの仮定をどう扱っているかを確かめる。

:::implementation[Kalman フィルタで速度を追う]
```python
import numpy as np

A, Q, N = 0.95, 1.0, 20
H = np.sqrt(0.2) * np.where(np.arange(N) % 2 == 0, 1.0, -1.0)
R = np.full(N, 4.0)
I_obs = np.sum(H**2 / R)                     # = 1

rng = np.random.default_rng(0)
x, m, P = 0.0, 0.0, Q / (1 - A**2)
err_kf, err_ls = [], []
for t in range(5000):
    x = A * x + rng.normal(0, np.sqrt(Q))     # 真の状態
    y = H * x + rng.normal(0, np.sqrt(R))     # 神経活動
    mp, Pp = A * m, A * A * P + Q             # 予測
    P = 1 / (1 / Pp + I_obs)                  # 更新（精度の和）
    m = P * (mp / Pp + (H / R) @ y)
    err_kf.append(m - x)
    err_ls.append((H / R) @ y / I_obs - x)
print("Kalman:", np.mean(np.square(err_kf)).round(3),
      " 各ステップの最小二乗:", np.mean(np.square(err_ls)).round(3))
```
:::
