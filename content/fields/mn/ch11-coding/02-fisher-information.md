---
id: mn.coding.02
title: Fisher 情報と推定の限界
field: mn
level: gr
estimated_minutes: 55
objectives:
  - ポアソン細胞の Fisher 情報が T f'(θ)²/f(θ) になることを導ける
  - Cramér–Rao の不等式を使って、刺激の推定精度の下限を求められる
  - 1 個の細胞では情報がチューニング曲線の斜面に集まる理由と、集団での足し合わせを説明できる
prerequisites: [mn.tuning-curve]
teaches: [mn.fisher-information]
references:
  - ref: ref.dayan-abbott-2001
  - ref: ref.gerstner-2014
resume: |
  - Fisher 情報 $I_F(\theta) = -E[\partial_\theta^2 \log P(\mathbf n \mid \theta)]$。独立なポアソン細胞では $I_F = T\sum_i f_i'(\theta)^2/f_i(\theta)$。
  - Cramér–Rao：偏りのない推定量の分散は $1/I_F$ 以上。
  - 1 個の細胞の情報は好みの向きで 0、斜面（±27°）で最大 0.0080 /deg²（100 ms）。
  - 18 個（20° おき）で 0.0240 /deg²、下限の標準偏差 6.45°。36 個で 4.56°。最尤推定は 6.88°（100 ms）、2.04°（1 s、下限 2.04°）。
problems: [p.mn.coding.0002]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_coding.py::test_poisson_fisher_formula
    - checks/mn/test_coding.py::test_single_neuron_fisher_peaks_on_flank
    - checks/mn/test_coding.py::test_population_fisher_and_cramer_rao
    - checks/mn/test_coding.py::test_ml_decoder_approaches_bound
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch11.md）。
authoring:
  by: ai-assisted
---

## 推定の精度に限界はあるか

前の項で、多数の細胞の応答から刺激を推定するという考え方を見た。応答にばらつきがある以上、どんな方法で推定しても誤差は残る。では、**どんなに賢い推定方法を使っても、これ以上は精度を上げられない**という限界はあるのか。

統計学の Cramér–Rao の不等式が、その限界を与える。鍵になるのが **Fisher 情報**である。

## Fisher 情報

:::definition[Fisher 情報]
刺激 $\theta$ が与えられたときの応答 $\mathbf n$ の確率を $P(\mathbf n \mid \theta)$ とする。

$$
I_F(\theta) = -\,E\!\left[\frac{\partial^2}{\partial\theta^2} \log P(\mathbf n \mid \theta)\right]
$$

を **Fisher 情報**という。期待値は、刺激 $\theta$ のもとでの応答の分布でとる。
:::

$\log P$ を $\theta$ の関数（対数尤度）として見たとき、その山がどれだけ鋭いかを表している。山が鋭ければ、応答から $\theta$ を正確に絞り込める。

:::derivation[ポアソン細胞の Fisher 情報]
1 個の細胞のスパイク数 $n$ が平均 $\lambda = f(\theta)T$ のポアソン分布に従うとき

$$
\log P(n \mid \theta) = n \log\big(f(\theta)T\big) - f(\theta)T - \log n!
$$

を $\theta$ で 2 回微分して、$E[n] = f(\theta)T$ を使うと

$$
I_F(\theta) = T\, \frac{f'(\theta)^2}{f(\theta)}
$$

となる。細胞どうしが独立なら、対数尤度は足し算になるので、Fisher 情報も足し算になる。

$$
I_F(\theta) = T \sum_i \frac{f_i'(\theta)^2}{f_i(\theta)}
$$
:::

## Cramér–Rao の不等式

:::established[Cramér–Rao の不等式]
偏りのない（平均すると真の値に一致する）推定量 $\hat\theta$ の分散は

$$
\mathrm{Var}(\hat\theta) \ge \frac{1}{I_F(\theta)}
$$

を満たす。
:::

Fisher 情報が大きいほど、推定の誤差の下限は小さくなる。標準偏差でいえば $1/\sqrt{I_F}$ が下限である。

## 1 個の細胞：情報は斜面にある

前の項のガウス型の細胞（最大 50 Hz、基線 2 Hz、幅 20°）で、100 ms の窓の Fisher 情報を計算する。

- **好みの向き**（0°）：$f'(0) = 0$ なので Fisher 情報は 0。
- **最大**：好みの向きから約 ±27° ずれた斜面で、約 0.0080 /deg²。

直観に反するかもしれないが、細胞が最も強く発火する向きでは、その細胞は向きの**わずかな違い**について何も教えてくれない。頂上では、向きを少し変えても発火頻度がほとんど変わらないからである。向きの変化に敏感なのは、発火頻度が急に変わる斜面である。

この結果は、細かい向きの弁別に最も役立つのは、その向きを好む細胞ではなく、少しずれた向きを好む細胞だということを意味する。

## 集団：情報は足し算

好みの向きが 20° おきに円周上に並んだ 18 個の細胞の集団を考える。

:::example[集団の Fisher 情報と Cramér–Rao の下限（100 ms）]
- Fisher 情報は向きによらずほぼ一定（変動 0.3 % 未満）で、約 0.0240 /deg²。
- 下限の標準偏差は $1/\sqrt{0.0240} \approx 6.45°$。
- 細胞を 2 倍の 36 個（10° おき）にすると、情報は 0.0481 /deg² と 2 倍になり、下限は 4.56°（$1/\sqrt 2$ 倍）になる。
- 窓を 1 s に延ばすと、18 個で下限は 2.04° になる。
:::

独立な細胞を増やすほど、また観測時間を延ばすほど、情報は比例して増える。

### 最尤推定は下限に届くか

実際の推定方法として、**最尤推定**（対数尤度が最大になる $\theta$ を選ぶ）を試す。真の向きを 0° として 4000 回の試行で推定すると

- 100 ms：標準偏差 6.88°（下限 6.45° より約 7 % 大きい）
- 1 s：標準偏差 2.04°（下限 2.04° とほぼ一致）

となった。100 ms では、18 個の細胞から出るスパイクは合計で平均約 15.6 本しかない。スパイクが少ないと最尤推定は下限に届かないが、スパイクが増えると下限に近づく。これは、最尤推定がデータが多い極限で Cramér–Rao の下限を達成する（漸近的に有効である）という統計学の一般的な結果の例になっている。

:::implementation[最尤推定を試す]
```python
import numpy as np

rmax, r0, w, T = 50.0, 2.0, 20.0, 0.1
prefs = np.arange(18) * 20.0

def f(th, pref):
    d = (np.asarray(th) - pref + 180) % 360 - 180
    return r0 + (rmax - r0) * np.exp(-d**2 / (2 * w**2))

grid = np.linspace(-30, 30, 3001)
F = np.array([f(grid, p) for p in prefs]) * T     # 細胞 × 候補の向き
rng = np.random.default_rng(0)
est = []
for _ in range(1000):
    n = rng.poisson(f(0.0, prefs) * T)            # 真の向き 0°
    loglik = n @ np.log(F) - F.sum(axis=0)
    est.append(grid[np.argmax(loglik)])
print("推定の標準偏差:", round(np.std(est), 2), "度")
```
:::

## Fisher 情報の限界

Fisher 情報は便利だが、いくつか注意がある。

- **局所的な量**：$\theta$ のごく近くでの弁別の精度だけを表す。応答があいまいで、離れた 2 つの刺激を取り違えるような誤り（前の項の左右の斜面）は、Fisher 情報には現れない。スパイクが少ないときに最尤推定が下限より悪くなる一因である。
- **独立性の仮定**：細胞どうしのばらつきに相関があると、情報は単純な足し算にならない。相関の構造によっては、細胞を増やしても情報が頭打ちになることが知られている。
- **偏りのない推定量に限る**：事前の知識を使って偏りを許す推定（ベイズ推定、12 章）は、条件によっては下限より小さい誤差を出しうる。
