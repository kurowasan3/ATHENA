---
id: mn.spikestats.03
title: Fano 因子とスパイク数のばらつき
field: mn
level: ua
estimated_minutes: 45
objectives:
  - Fano 因子を定義し、ポアソン過程で窓の長さによらず 1 になることを説明できる
  - 更新過程では、長い窓の Fano 因子が CV² に近づくことを説明できる
  - 試行ごとの発火頻度の揺らぎが Fano 因子を 1 より大きくすることを、式で示せる
prerequisites: [mn.spike-variability]
teaches: [mn.spike-variability]
references:
  - ref: ref.dayan-abbott-2001
  - ref: ref.gerstner-2014
  - ref: ref.softky-koch-1993
resume: |
  - Fano 因子 $F(T) = \mathrm{Var}\,N(T) / \langle N(T) \rangle$。ポアソン過程ではどの窓でも 1。
  - 更新過程では、窓が長いと $F \to \mathrm{CV}^2$。CV = 0.5 のガンマ過程（20 Hz）では 10 ms で 0.80、100 ms で 0.33、1 s で 0.26。
  - 試行ごとに頻度が揺らぐと $F = 1 + \mathrm{Var}(r)\,T/\langle r \rangle$（ポアソン過程の場合）。平均 20 Hz・標準偏差 5 Hz・1 s で 2.25。
  - CV と Fano 因子は別の量で、片方だけではスパイク列のばらつきを決められない。
problems: [p.mn.spikestats.0003, p.mn.spikestats.0004]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_spikestats.py::test_poisson_fano_is_one_any_window
    - checks/mn/test_spikestats.py::test_gamma_fano_window_dependence
    - checks/mn/test_spikestats.py::test_gamma_fano_simulation_crosscheck
    - checks/mn/test_spikestats.py::test_rate_modulation_inflates_fano
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch07.md）。
authoring:
  by: ai-assisted
---

## スパイク数のばらつき

2 項の CV は、1 本のスパイク列の中での「間隔のばらつき」を測った。実験では、もう 1 つの見方もよく使われる。同じ刺激を何度も繰り返し、決まった窓の中のスパイク数が試行ごとにどれだけばらつくかを見るのである。

:::definition[Fano 因子]
長さ $T$ の窓に入るスパイク数 $N(T)$ について

$$
F(T) = \frac{\mathrm{Var}\,N(T)}{\langle N(T) \rangle}
$$

を **Fano 因子**という。
:::

ポアソン過程では、スパイク数がポアソン分布に従い、平均と分散がともに $rT$ に等しい（1 項）。したがって窓の長さによらず $F = 1$ である。$F < 1$ はポアソン過程より規則的、$F > 1$ はより不規則であることを表す。

## 更新過程の Fano 因子

更新過程では、Fano 因子は窓の長さによって変わる。

:::derivation[長い窓の極限]
窓が十分長ければ、$N(T)$ 本のスパイクのあいだには多数の独立な ISI が入っている。ISI の平均を $\mu$、標準偏差を $s$ とすると、$n$ 本目のスパイクの時刻は $n$ 個の ISI の和で、平均 $n\mu$、分散 $n s^2$ である。

時刻 $T$ までの本数 $N$ はおよそ $T/\mu$ で、時刻のばらつき $\sqrt{n}\,s$ を本数に直すと、$\sqrt{n}\,s/\mu$ 本ぶんのばらつきになる。したがって

$$
\mathrm{Var}\,N \approx \frac{T}{\mu} \cdot \frac{s^2}{\mu^2}, \qquad F = \frac{\mathrm{Var}\,N}{T/\mu} \approx \frac{s^2}{\mu^2} = \mathrm{CV}^2
$$

となる（更新過程の中心極限定理）。
:::

短い窓では事情が違う。窓が平均の ISI よりずっと短いと、窓に入るのは 0 本か 1 本がほとんどで、本数はベルヌーイ分布に近くなる。発火確率 $p$ が小さいとき、ベルヌーイ分布の分散 $p(1 - p)$ は平均 $p$ とほぼ等しいので、$F \to 1$ となる。

:::example[ガンマ過程（k = 4、CV = 0.5、20 Hz）]
更新密度（あるスパイクから $u$ 後にスパイクがある確率密度）を使った積分表示から、定常な過程での Fano 因子を数値的に計算すると、次のようになる。

| 窓 | 10 ms | 50 ms | 100 ms | 500 ms | 1 s |
| --- | --- | --- | --- | --- | --- |
| Fano 因子 | 0.80 | 0.41 | 0.33 | 0.27 | 0.26 |

窓が短いと 1 に近く、長くなると $\mathrm{CV}^2 = 0.25$ に近づく。4000 本のスパイク列を乱数で作って数えても、同じ値になる。
:::

窓の長さを書かずに「Fano 因子は 0.3」とだけ言っても、意味がはっきりしないことがわかる。実験の報告では、どの長さの窓で測ったかを必ず確かめる必要がある。

## 試行ごとの頻度の揺らぎ

実際の記録では、長い窓で測った Fano 因子が 1 より大きくなることも多い。更新過程の $\mathrm{CV}^2$ だけでは、これは説明できない（不応期は CV を下げる向きに働く）。

よくある原因の 1 つは、**発火頻度そのものが試行ごとに変わる**ことである。注意の度合いや、覚醒の状態、細胞の興奮性などが試行ごとに違えば、同じ刺激でも $r$ が変わる。

:::derivation[頻度が揺らぐポアソン過程]
各試行で頻度 $r$ がランダムに選ばれ、その試行の中ではポアソン過程で発火するとする。全分散の公式から

$$
\mathrm{Var}\,N = \big\langle \mathrm{Var}(N \mid r) \big\rangle + \mathrm{Var}\big(\langle N \mid r \rangle\big) = \langle r \rangle T + \mathrm{Var}(r)\, T^2
$$

となるので

$$
F = 1 + \frac{\mathrm{Var}(r)\, T}{\langle r \rangle}
$$

である。
:::

頻度の揺らぎによる項は窓の長さ $T$ に比例して大きくなる。平均 20 Hz、標準偏差 5 Hz で揺らぐ場合、1 秒の窓では $F = 1 + 25/20 = 2.25$ となる。100 ms の窓なら $1.125$ で、揺らぎの影響はずっと小さい。

## CV と Fano 因子の違い

2 つの量は、似ているが別のものを測っている。

| | CV | Fano 因子 |
| --- | --- | --- |
| 何のばらつきか | 1 本のスパイク列の中の ISI | 試行ごとのスパイク数 |
| ポアソン過程 | 1 | 1（どの窓でも） |
| 更新過程 | ISI 分布で決まる | 長い窓で $\mathrm{CV}^2$ |
| 試行ごとの頻度の揺らぎ | ほとんど影響しない | 大きくする |

更新過程なら、長い窓の Fano 因子と CV は $F = \mathrm{CV}^2$ で結びつく。実測でこの関係が崩れていれば、更新過程では説明できない要素（適応、頻度の揺らぎ、細胞どうしの相関など）があることの手がかりになる。

Softky と Koch（1993）は、サルの V1・MT の細胞について、スパイク数の分散と平均の比、および発火頻度で補正した CV の両方を調べ、いずれもポアソン過程に近い大きさであることを報告した。この 2 つを並べて見ることで、「間隔が不規則なのか」「試行ごとに頻度が変わっているのか」を区別する手がかりが得られる。

:::implementation[ガンマ過程の Fano 因子を数える]
```python
import numpy as np

rng = np.random.default_rng(1)
k, r, n_trials = 4, 20.0, 4000            # CV = 1/√k = 0.5

isi = rng.gamma(k, 1 / (k * r), size=(n_trials, 200))
t = np.cumsum(isi, axis=1)                 # 各試行のスパイク時刻（約 10 秒）

for W in [0.01, 0.1, 1.0]:
    # 始まりの影響を避けるため、2 秒以降の窓で数える
    c = ((t >= 2.0) & (t < 2.0 + W)).sum(axis=1)
    print(f"窓 {W*1000:6.0f} ms: Fano = {c.var() / c.mean():.2f}")
```
:::

最初のスパイクの時刻は、定常な過程とは少し違う分布になる。始まりから十分離れた窓で数えるのはそのためである。
