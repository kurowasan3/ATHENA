---
id: mn.synapse.01
title: シナプス電流のモデル
field: mn
level: gr
estimated_minutes: 60
objectives:
  - シナプス電流をコンダクタンスと逆転電位で表し、電流で近似したモデルとの違いを説明できる
  - 指数関数・α 関数・差の指数関数で、シナプスのコンダクタンスの時間経過を表せる
  - NMDA 受容体の Mg²⁺ ブロックと、シャント抑制の働きを式で説明できる
prerequisites: [mn.lif-model, mn.hh-model]
teaches: [mn.synapse-model]
references:
  - ref: ref.dayan-abbott-2001
  - ref: ref.gerstner-2014
  - ref: ref.jahr-stevens-1990
resume: |
  - コンダクタンス型：$I_\mathrm{syn} = g_\mathrm{syn}(t)\,(V - E_\mathrm{syn})$。電流型は $V$ を静止膜電位に固定した近似。
  - 差の指数関数（立ち上がり 0.5 ms、減衰 5 ms）の頂点は 1.28 ms。
  - 6 章の膜（C = 1 nF、g_L = 100 nS）で AMPA 型 10 nS は 2.05 mV の EPSP（電流近似 2.09 mV）、50 nS では 9.43 mV（電流近似 10.46 mV）。
  - NMDA：$B(V) = 1/(1 + [\mathrm{Mg}]/3.57\cdot e^{-0.062V})$。1 mM で −65 mV では 0.06、0 mV では 0.78。
  - 逆転電位が静止膜電位と同じ抑制は電位を動かさないが、EPSP を小さく短くする（シャント抑制）。
problems: [p.mn.synapse.0001, p.mn.synapse.0002, p.mn.synapse.0005]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_synapse.py::test_difference_of_exponentials_peak
    - checks/mn/test_synapse.py::test_alpha_function_peak
    - checks/mn/test_synapse.py::test_nmda_magnesium_block
    - checks/mn/test_synapse.py::test_epsp_sizes_conductance_vs_current
    - checks/mn/test_synapse.py::test_inhibition_hyperpolarizing_and_shunting
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch08.md）。
authoring:
  by: ai-assisted
---

## 化学シナプスで何が起きるか

化学シナプスでは、前の細胞（シナプス前細胞）のスパイクが軸索の終末に届くと、神経伝達物質が放出される。伝達物質は狭い隙間を拡散して、後ろの細胞（シナプス後細胞）の受容体に結合し、イオンチャネルを開く。

開いたチャネルを通ってイオンが流れ、シナプス後細胞の膜電位が変わる。脱分極させるものを **EPSP**（興奮性シナプス後電位）、過分極させたり脱分極を妨げたりするものを **IPSP**（抑制性シナプス後電位）という。

モデルで表すべきことは、「チャネルがどれだけ、どのくらいの時間開くか」と「開いたチャネルにどんな電流が流れるか」の 2 つである。

## コンダクタンス型のシナプス

開いたチャネルを流れる電流は、HH モデルのイオン電流（3 章）と同じ形で書ける。

:::definition[コンダクタンス型のシナプス電流]
$$
I_\mathrm{syn}(t) = g_\mathrm{syn}(t)\,\big(V(t) - E_\mathrm{syn}\big)
$$

$g_\mathrm{syn}(t)$ はシナプスのコンダクタンス（開いたチャネルの量に比例）、$E_\mathrm{syn}$ はそのチャネルを流れるイオンで決まる逆転電位である。外向きを正とする。
:::

代表的な受容体と、おおよその逆転電位は次のとおり。

| 受容体 | 伝達物質 | 主に通すイオン | 逆転電位の目安 | 働き |
| --- | --- | --- | --- | --- |
| AMPA | グルタミン酸 | Na⁺、K⁺ | 0 mV 付近 | 速い興奮 |
| NMDA | グルタミン酸 | Na⁺、K⁺、Ca²⁺ | 0 mV 付近 | 遅い興奮、膜電位に依存 |
| GABA_A | GABA | Cl⁻ | −70 mV 前後 | 速い抑制 |

GABA_A の逆転電位は Cl⁻ の濃度で決まり、細胞の種類や発達の段階によって違う（1 章の Nernst の式）。

### 電流型の近似

$V$ が $E_\mathrm{syn}$ から十分遠く、シナプスの入力で膜電位があまり動かないなら、駆動力 $V - E_\mathrm{syn}$ をほぼ一定とみなせる。そこで $V$ を静止膜電位 $E_L$ に固定し

$$
I_\mathrm{syn}(t) \approx g_\mathrm{syn}(t)\,(E_L - E_\mathrm{syn})
$$

とするのが**電流型**のシナプスである。膜電位の方程式が線形のまま保たれるので、解析がずっと簡単になる。どこまでこの近似が使えるかは、下の数値例で確かめる。

## コンダクタンスの時間経過

1 本のスパイクに対して $g_\mathrm{syn}(t)$ がどう変わるかは、簡単な関数で表すことが多い。スパイクが時刻 0 に届いたとする。

- **指数関数**：$g(t) = \bar g\, e^{-t/\tau_d}$。瞬時に立ち上がり、時定数 $\tau_d$ で減衰する。最も簡単。
- **α 関数**：$g(t) = \bar g\, \dfrac{t}{\tau}\, e^{1 - t/\tau}$。$t = \tau$ で最大値 $\bar g$ をとる。立ち上がりと減衰を 1 つの時定数で表す。
- **差の指数関数**：$g(t) \propto e^{-t/\tau_d} - e^{-t/\tau_r}$（$\tau_r < \tau_d$）。立ち上がり $\tau_r$ と減衰 $\tau_d$ を別々に選べる。

:::derivation[差の指数関数の頂点]
$f(t) = e^{-t/\tau_d} - e^{-t/\tau_r}$ を微分して 0 とおくと

$$
t_\mathrm{peak} = \frac{\tau_r \tau_d}{\tau_d - \tau_r}\, \ln\frac{\tau_d}{\tau_r}
$$

となる。最大値が $\bar g$ になるように、$f(t_\mathrm{peak})$ で割って規格化して使う。
:::

AMPA 型の例として $\tau_r = 0.5$ ms、$\tau_d = 5$ ms をとると、頂点は 1.28 ms、規格化の係数は約 1.435 になる。NMDA 型は減衰が数十〜100 ms 程度と、AMPA 型よりずっと遅い。

## EPSP の大きさ

6 章の LIF と同じ膜（$\tau_m = 10$ ms、$R_\mathrm{in} = 10$ MΩ。つまり膜容量 $C = 1$ nF、漏れのコンダクタンス $g_L = 100$ nS）に、上の AMPA 型のシナプス（$E_\mathrm{syn} = 0$ mV）を 1 つ入れて EPSP を計算した。

:::example[EPSP の大きさとコンダクタンス]
| 最大コンダクタンス | コンダクタンス型 | 電流型の近似 |
| --- | --- | --- |
| 1 nS | 0.21 mV | 0.21 mV |
| 10 nS | 2.05 mV | 2.09 mV |
| 50 nS | 9.43 mV | 10.46 mV |

頂点はどれも入力の約 7.4 ms 後で、シナプスのコンダクタンスの頂点（1.28 ms）よりずっと遅い。膜の時定数 10 ms で電荷がたまっていくからである。
:::

小さな EPSP では、2 つのモデルはほとんど区別できない。EPSP が大きくなると、膜電位が上がって駆動力 $V - E_\mathrm{syn}$ が減るため、コンダクタンス型の EPSP は電流型より小さくなる。50 nS では約 10 % の差である。多数の入力が同時に来て膜電位が大きく動く状況では、この差が無視できなくなる。

## NMDA 受容体と Mg²⁺ ブロック

NMDA 受容体のチャネルは、静止膜電位付近では細胞外の Mg²⁺ によって塞がれている。膜が脱分極すると Mg²⁺ が押し出され、電流が流れるようになる。この膜電位依存性は、次の式でよく表される。

:::definition[Mg²⁺ ブロック（Jahr–Stevens の式）]
$$
I_\mathrm{NMDA} = g(t)\, B(V)\, (V - E_\mathrm{NMDA})
$$

$$
B(V) = \frac{1}{1 + ([\mathrm{Mg}^{2+}]/3.57)\, e^{-0.062\,V}}
$$

$g(t)$ は NMDA 受容体のコンダクタンス。$V$ は mV、$[\mathrm{Mg}^{2+}]$ は mM で表す。
:::

$[\mathrm{Mg}^{2+}] = 1$ mM で $B(V)$ を計算すると次のようになる。

| 膜電位 | −80 mV | −65 mV | −40 mV | −20 mV | 0 mV |
| --- | --- | --- | --- | --- | --- |
| $B(V)$ | 0.024 | 0.060 | 0.23 | 0.51 | 0.78 |

静止膜電位では 6 % ほどしか流れないが、0 mV 付近まで脱分極すると 8 割近くが流れる。

この性質のため、NMDA 受容体は「伝達物質が来ている」（シナプス前の活動）ことと「膜が脱分極している」（シナプス後の活動）ことが同時に起きたときにだけ、大きな電流（Ca²⁺ を含む）を流す。前後の細胞の活動の一致を検出する仕組みとして、長期のシナプス可塑性の誘導に関わると考えられている。

## 抑制：過分極とシャント

GABA_A の抑制には、2 つの働き方がある。

:::example[抑制性入力の 2 つの働き（10 nS、同じ時間経過）]
- 逆転電位が −80 mV（静止膜電位より低い）：約 −0.47 mV の IPSP が生じる。膜電位を下げる**過分極性の抑制**。
- 逆転電位が −65 mV（静止膜電位と同じ）：単独では膜電位はまったく動かない。
:::

後者は一見何もしていないが、そうではない。チャネルが開いてコンダクタンスが増えると、膜の抵抗が下がり、ほかの入力による電位の変化が小さくなる。これを**シャント抑制**という。

一定の抑制性コンダクタンスを加えた膜で、上の 10 nS の EPSP を計算すると次のようになる。

| 加えた抑制性コンダクタンス | 0 | 100 nS | 300 nS |
| --- | --- | --- | --- |
| EPSP の大きさ | 2.05 mV | 1.51 mV | 1.02 mV |
| 頂点の時刻 | 7.4 ms | 5.5 ms | 4.0 ms |

シャント抑制は EPSP を小さくするだけでなく、膜の実効的な時定数 $C/(g_L + g_\mathrm{inh})$ を短くし、EPSP を速く短くする。入力を足し合わせる時間の窓が狭まるので、時間的に揃った入力だけが効くようになる。

:::implementation[EPSP をコンダクタンス型で計算する]
```python
import numpy as np
from scipy.integrate import solve_ivp

C, gL, EL = 1.0, 0.1, -65.0          # nF, μS, mV
tr, td, gmax, Esyn = 0.5, 5.0, 0.01, 0.0
tp = tr * td / (td - tr) * np.log(td / tr)
pk = np.exp(-tp / td) - np.exp(-tp / tr)

def g(t):
    return gmax / pk * (np.exp(-t / td) - np.exp(-t / tr))

sol = solve_ivp(lambda t, V: [(-gL * (V[0] - EL) - g(t) * (V[0] - Esyn)) / C],
                [0, 60], [EL], max_step=0.01, rtol=1e-9)
i = np.argmax(sol.y[0])
print(f"EPSP {sol.y[0, i] - EL:.2f} mV（{sol.t[i]:.1f} ms）")
```
:::
