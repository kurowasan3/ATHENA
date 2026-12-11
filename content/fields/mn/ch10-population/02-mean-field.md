---
id: mn.population.02
title: スパイクネットワークの平均場近似
field: mn
level: gr
estimated_minutes: 60
objectives:
  - 多数の LIF からなるネットワークで、1 個の細胞が受ける入力の平均とゆらぎを、発火頻度から計算できる
  - 発火頻度の自己無撞着の式を立て、数値的に解ける
  - 平均場近似が前提とする条件と、シミュレーションとのずれの原因を説明できる
prerequisites: [mn.spike-variability, mn.synapse-model]
teaches: [mn.mean-field]
references:
  - ref: ref.brunel-2000
  - ref: ref.gerstner-2014
resume: |
  - 各細胞は $C_E$ 個の興奮性（重み $J$）と $C_I = \gamma C_E$ 個の抑制性（重み $-gJ$）の入力、外部から頻度 $C_E\nu_\mathrm{ext}$ の入力を受ける。
  - 平均 $\mu = C_E J\tau(\nu_\mathrm{ext} + \nu(1 - g\gamma))$、ゆらぎ $\sigma^2 = C_E J^2\tau(\nu_\mathrm{ext} + \nu(1 + g^2\gamma))$。
  - 自己無撞着の式 $\nu = \phi(\mu(\nu), \sigma(\nu))$（$\phi$ は 7 章の Siegert の式）。
  - $C_E = 400$、$J = 0.2$ mV、$\nu_\mathrm{ext} = 2\nu_\mathrm{thr}$：g = 5、6、8 で 46.5、29.4、17.4 Hz。g = 6 の平均入力 16.5 mV は閾値 20 mV より下。
  - 5000 個のネットワークのシミュレーションでは g = 6 で 28.2 Hz（約 4 % 低い）、CV 約 0.69。
problems: [p.mn.population.0002, p.mn.population.0003]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_population.py::test_mean_field_rates_vs_g
    - checks/mn/test_population.py::test_network_simulation_matches_mean_field
    - checks/mn/test_population.py::test_network_simulation_smaller_step
    - checks/mn/test_spikestats.py::test_noisy_lif_regimes
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch10.md）。
authoring:
  by: ai-assisted
---

## 発火率モデルの中身を作る

6 章の発火率モデルや前の項の Wilson–Cowan モデルでは、集団の入力から発火頻度への関数 $S$ を、シグモイドなどで「与えて」いた。では、スパイクを出す細胞が多数つながったネットワークで、その関数はどう決まるのか。

**平均場近似**は、この問いに答える代表的な方法である。考え方は 6 章 2 項の適応の平均場と同じで、「1 個の細胞が受ける入力を、ネットワーク全体の平均の発火頻度で表し、自己無撞着に解く」というものである。

## ネットワークの設定

Brunel（2000）のモデルにならう。

:::definition[疎に結合した LIF ネットワーク]
- 興奮性の細胞 $N_E$ 個、抑制性の細胞 $N_I = N_E/4$ 個。どちらも同じ LIF（$\tau = 20$ ms、閾値 $\theta = 20$ mV、リセット $V_r = 10$ mV、不応期 2 ms。電位は静止膜電位から測る）。
- 各細胞は、ランダムに選んだ $C_E$ 個の興奮性の細胞と $C_I = \gamma C_E$（$\gamma = 1/4$）個の抑制性の細胞から入力を受ける。
- 興奮性のスパイクは膜電位を $J$ だけ上げ、抑制性のスパイクは $gJ$ だけ下げる。遅延は 1.5 ms。
- 外からは、各細胞が頻度 $C_E \nu_\mathrm{ext}$ の独立なポアソン入力（重み $J$）を受ける。
:::

シナプスは瞬時に膜電位を跳ばすデルタ関数型とする（8 章のような時間経過は省く）。$g$ は抑制の相対的な強さで、$g\gamma > 1$ なら抑制の総量が興奮を上回る。

## 入力の平均とゆらぎ

ネットワーク全体が定常で、どの細胞も平均頻度 $\nu$ でポアソン過程に近い発火をしていると仮定する。1 個の細胞が単位時間に受け取る入力は次のとおりである。

- 興奮性：$C_E(\nu_\mathrm{ext} + \nu)$ 本、それぞれ $+J$
- 抑制性：$C_I\, \nu = \gamma C_E \nu$ 本、それぞれ $-gJ$

:::derivation[平均とゆらぎ]
多数の小さな入力が独立にランダムに来るとき、膜電位への効果は、平均 $\mu$ とゆらぎ $\sigma$ をもつ白色雑音で近似できる（**拡散近似**）。時定数 $\tau$ をかけて電位の単位にすると

$$
\mu = C_E J \tau \big(\nu_\mathrm{ext} + \nu (1 - g\gamma)\big)
$$

$$
\sigma^2 = C_E J^2 \tau \big(\nu_\mathrm{ext} + \nu (1 + g^2\gamma)\big)
$$

となる。平均では興奮と抑制が打ち消し合う（$1 - g\gamma$）のに対し、ゆらぎでは両方が足し合わさる（$1 + g^2\gamma$）。
:::

### 自己無撞着の式

平均 $\mu$ とゆらぎ $\sigma$ の白色雑音を受ける LIF の発火頻度は、7 章 2 項の Siegert の式 $\phi(\mu, \sigma)$ で与えられる。ここでの $\sigma$ は、閾値とリセットがないときの膜電位の標準偏差の $\sqrt 2$ 倍にあたる（Brunel の表記）。

ネットワークのどの細胞も同じ立場にあるので、細胞の発火頻度はネットワークの平均頻度 $\nu$ そのものでなければならない。

$$
\nu = \phi\big(\mu(\nu),\ \sigma(\nu)\big)
$$

右辺も $\nu$ に依存するので、数値的に解く。

:::example[抑制の強さ g と発火頻度]
$C_E = 400$、$J = 0.2$ mV とする。外部入力だけで平均が閾値に届く頻度は $\nu_\mathrm{thr} = \theta/(C_E J\tau) = 12.5$ Hz で、外部入力はその 2 倍（25 Hz）にする。

| g | 発火頻度 | 平均 μ | ゆらぎ σ |
| --- | --- | --- | --- |
| 5 | 46.5 Hz | 21.4 mV | 10.8 mV |
| 6 | 29.4 Hz | 16.5 mV | 10.1 mV |
| 8 | 17.4 Hz | 12.2 mV | 10.1 mV |

g = 6 と 8 では、平均入力は閾値（20 mV）より下で、発火はゆらぎによって起きている。7 章で見たように、このような状況では発火は不規則になる。
:::

g = 5 では $g\gamma = 1.25$、g = 6 では 1.5 と、どちらも抑制が興奮を上回る。発火頻度が上がるほど平均入力が下がるので、ネットワーク全体として発火頻度が自動的に抑えられる。

## シミュレーションと比べる

規模を縮めたネットワーク（$N_E = 4000$、$N_I = 1000$、g = 6）を、スパイクのレベルでシミュレーションした。膜電位の減衰は時間刻み 0.05 ms ごとに厳密に計算し、最初の 200 ms を除いた 800 ms で発火頻度を数えた。

- 発火頻度：約 28.2 Hz（平均場 29.4 Hz より約 4 % 低い）
- 各細胞の ISI の CV の平均：約 0.69

平均場の予測は数 % の精度で合っており、発火も不規則である。ずれの原因として、次のようなものが考えられる。

- **有限の J**：拡散近似は、1 回の入力 $J = 0.2$ mV が閾値までの距離（10 mV 程度）より十分小さいことを前提にしている。実際には有限なので、閾値の越え方に補正が生じる。
- **入力の相関**：結合確率は $400/4000 = 10$ % で、2 個の細胞が共通の入力を受ける割合は小さいが 0 ではない。平均場は細胞どうしの相関を無視している。
- **時間刻み**：刻みを 0.02 ms にすると約 28.6 Hz となり、少し平均場に近づく。

## 平均場近似で分かること、分からないこと

平均場近似は、ネットワークの**定常状態**の発火頻度を、パラメータの関数として一度に計算できる強力な道具である。シミュレーションでパラメータを 1 つずつ試すよりはるかに速く、どのパラメータが何を決めているかの見通しも得られる。

一方で、上の計算は「ネットワーク全体の活動が時間的に一定」という状態だけを扱っている。Brunel（2000）は、同じモデルで、ネットワーク全体が同期して振動する状態も現れることを示した。どの状態が安定かを調べるには、定常状態のまわりの線形安定性解析が必要になる。ここでは扱わないが、外部入力や $g$ を変えると、非同期で不規則な状態と、同期した振動の状態のあいだで切り替わる。

:::implementation[自己無撞着の式を解く]
```python
import numpy as np
from scipy import integrate, special
from scipy.optimize import brentq

tau, theta, Vr, trp = 20.0, 20.0, 10.0, 2.0     # ms, mV
CE, J, g, gamma = 400, 0.2, 6.0, 0.25
nu_ext = 2 * theta / (CE * J * tau)              # 1/ms（= 25 Hz）

def siegert(mu, sig):
    a, b = (Vr - mu) / sig, (theta - mu) / sig
    v = integrate.quad(lambda u: special.erfcx(-u), a, b)[0]
    return 1 / (trp + tau * np.sqrt(np.pi) * v)

def F(nu):
    mu = CE * J * tau * (nu_ext + nu * (1 - g * gamma))
    sig = np.sqrt(CE * J**2 * tau * (nu_ext + nu * (1 + g**2 * gamma)))
    return siegert(mu, sig) - nu

nu = brentq(F, 1e-6, 0.4)
print(f"発火頻度 {nu * 1000:.1f} Hz")
```
:::
