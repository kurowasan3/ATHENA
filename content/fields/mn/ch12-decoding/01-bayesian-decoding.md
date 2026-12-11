---
id: mn.decoding.01
title: ベイズ推定による復号
field: mn
level: gr
estimated_minutes: 50
objectives:
  - ベイズの定理で、応答から刺激の事後分布を求められる
  - 最尤推定・MAP 推定・事後平均の違いを説明できる
  - 事前分布の知識が推定の誤差をどれだけ減らすかを、数値で比べられる
prerequisites: [mn.fisher-information]
teaches: [mn.bayesian-decoding]
references:
  - ref: ref.dayan-abbott-2001
  - ref: ref.gerstner-2014
resume: |
  - 事後分布 $P(\theta \mid \mathbf n) \propto P(\mathbf n \mid \theta)\,P(\theta)$。独立なポアソン細胞では $\log P(\mathbf n\mid\theta) = \sum_i [n_i \log f_i(\theta)T - f_i(\theta)T] + \text{定数}$。
  - ガウス同士なら、事後の精度（分散の逆数）は事前と尤度の精度の和。
  - 刺激が N(0, 10²) から選ばれるとき（18 個、100 ms）：最尤 6.97°、事後平均 5.52°（ベイズの下限 5.42°）。Cramér–Rao の 6.45° を下回る。
  - 事前分布が広いほど差は小さい（σp = 20° で 6.82° と 6.44°）。
problems: [p.mn.decoding.0001, p.mn.decoding.0004]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_decoding.py::test_gaussian_posterior_combination
    - checks/mn/test_decoding.py::test_prior_helps_when_narrow
    - checks/mn/test_coding.py::test_poisson_fisher_formula
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch12.md）。
authoring:
  by: ai-assisted
---

## 符号化を逆向きに読む

11 章では、刺激から応答への確率 $P(\mathbf n \mid \theta)$（符号化のモデル）を考えた。復号は、応答 $\mathbf n$ を見て刺激 $\theta$ を推定することである。確率の言葉では、知りたいのは逆向きの $P(\theta \mid \mathbf n)$ になる。

2 つの向きの確率をつなぐのが、ベイズの定理である。

:::definition[事後分布]
$$
P(\theta \mid \mathbf n) = \frac{P(\mathbf n \mid \theta)\, P(\theta)}{P(\mathbf n)}
$$

- $P(\mathbf n \mid \theta)$：尤度（符号化のモデル）
- $P(\theta)$：事前分布（応答を見る前の、刺激についての知識）
- $P(\theta \mid \mathbf n)$：事後分布（応答を見たあとの知識）

分母 $P(\mathbf n)$ は $\theta$ によらないので、$\theta$ の関数として見るときは無視できる。
:::

### ポアソン細胞の対数尤度

11 章と同じく、細胞 $i$ のスパイク数 $n_i$ が平均 $f_i(\theta)T$ のポアソン分布に独立に従うとすると

$$
\begin{aligned}
\log P(\mathbf n \mid \theta) &= \sum_i n_i \log\big(f_i(\theta)T\big) \\
&\quad - \sum_i f_i(\theta)T + \text{定数}
\end{aligned}
$$

となる。第 1 項は「その刺激なら各細胞がよく発火するはずか」を実際の発火数で重みづけたもの、第 2 項はすべての細胞の発火数の期待値の合計である。好みの向きが一様に並んでいれば第 2 項はほぼ $\theta$ によらず、第 1 項だけで推定が決まる。

## 3 つの推定量

事後分布から 1 つの値を選ぶ方法はいくつかある。

- **最尤推定**（ML）：尤度 $P(\mathbf n \mid \theta)$ が最大の $\theta$。事前分布を使わない。
- **MAP 推定**：事後分布が最大の $\theta$。
- **事後平均**：事後分布の平均 $\int \theta\, P(\theta \mid \mathbf n)\, d\theta$。二乗誤差の期待値を最小にする。

事前分布が一様なら、MAP 推定は最尤推定と一致する。

### ガウスの場合

事前分布が $N(\mu_0, \sigma_0^2)$、尤度が（$\theta$ の関数として）$N(\mu_1, \sigma_1^2)$ の形なら、事後分布もガウスになる。

:::derivation[ガウスどうしの組み合わせ]
対数をとると、$\theta$ の 2 次式

$$
-\frac{(\theta - \mu_0)^2}{2\sigma_0^2} - \frac{(\theta - \mu_1)^2}{2\sigma_1^2}
$$

になる。平方完成すると、事後分布の分散と平均は

$$
\frac{1}{\sigma_\mathrm{post}^2} = \frac{1}{\sigma_0^2} + \frac{1}{\sigma_1^2}, \qquad
\mu_\mathrm{post} = \sigma_\mathrm{post}^2 \left(\frac{\mu_0}{\sigma_0^2} + \frac{\mu_1}{\sigma_1^2}\right)
$$

である。
:::

**精度**（分散の逆数）は足し算になり、平均は精度で重みづけた平均になる。事前の知識が確かなほど（$\sigma_0$ が小さいほど）、推定は事前分布の平均に引き寄せられる。この形は、3 項の Kalman フィルタの基礎になる。

## 事前分布は役に立つか

11 章の 18 個の細胞の集団（100 ms）で、刺激の向き $\theta$ が毎回ガウス分布 $N(0, \sigma_p^2)$ から選ばれる状況を考える。各試行で、最尤推定と事後平均（同じ事前分布を使う）の誤差を比べた（4000 試行）。

:::example[事前分布の幅と誤差（二乗平均平方根）]
| 事前分布の幅 $\sigma_p$ | 最尤推定 | 事後平均 | ベイズの下限 |
| --- | --- | --- | --- |
| 10° | 6.97° | 5.52° | 5.42° |
| 20° | 6.82° | 6.44° | 6.14° |

ベイズの下限は $1/\sqrt{I_F + 1/\sigma_p^2}$（$I_F = 0.0240$ /deg² は 11 章の集団の Fisher 情報）。値は乱数による試行で求めたもので、±2 % 程度の誤差がある。
:::

事前分布が狭い（刺激がほぼ 0° 付近に限られる）ときほど、事前分布を使う効果が大きい。$\sigma_p = 10°$ では、事後平均の誤差 5.52° は、11 章の Cramér–Rao の下限 6.45° を下回っている。

これは矛盾ではない。Cramér–Rao の下限は「偏りのない」推定量についての限界だった。事後平均は、推定を事前分布の中心へ引き寄せるので、個々の $\theta$ については偏りがある。その代わりにばらつきが減り、刺激の分布全体で平均した誤差は小さくなる。

## 脳はベイズ推定をしているか

ヒトの知覚や運動では、感覚の不確かさが大きいときほど、事前の経験に引き寄せられた判断をすることが、多くの心理物理実験で示されている。このことから、脳がベイズ推定に近い計算をしているという考え方（ベイズ脳仮説）がある。

:::hypothesis[神経回路はどのように事後分布を表すか]
脳がベイズ推定をしているなら、神経活動は事後分布をどう表しているのか。ポアソン型のばらつきをもつ集団の活動が、そのまま尤度関数を表すという「確率的集団符号」の考え方や、活動のばらつきそのものが事後分布からの標本を表すという考え方などが提案されている。どれが正しいか、あるいは脳が本当に事後分布を表しているのかは、まだ決着していない。
:::

:::implementation[事後平均で復号する]
```python
import numpy as np

rmax, r0, w, T, prior_sd = 50.0, 2.0, 20.0, 0.1, 10.0
prefs = np.arange(18) * 20.0
def f(th, p):
    d = (np.asarray(th) - p + 180) % 360 - 180
    return r0 + (rmax - r0) * np.exp(-d**2 / (2 * w**2))

grid = np.linspace(-90, 90, 1801)
F = np.array([f(grid, p) for p in prefs]) * T
log_prior = -grid**2 / (2 * prior_sd**2)
rng = np.random.default_rng(0)
err_ml, err_pm = [], []
for _ in range(1000):
    th = rng.normal(0, prior_sd)
    n = rng.poisson(f(th, prefs) * T)
    loglik = n @ np.log(F) - F.sum(axis=0)
    post = np.exp(loglik + log_prior - (loglik + log_prior).max())
    post /= post.sum()
    err_ml.append(grid[np.argmax(loglik)] - th)
    err_pm.append(np.sum(grid * post) - th)
print("最尤:", np.sqrt(np.mean(np.square(err_ml))).round(2),
      "事後平均:", np.sqrt(np.mean(np.square(err_pm))).round(2))
```
:::
