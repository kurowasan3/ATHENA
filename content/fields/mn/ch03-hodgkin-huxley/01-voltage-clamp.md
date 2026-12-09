---
id: mn.hh.01
title: 電位固定法とイオン電流の分離
field: mn
level: ua
estimated_minutes: 60
objectives:
  - 電位固定法で容量性電流が消え、イオン電流だけを測れる理由を説明できる
  - 外液のイオン置換によって Na⁺ 電流と K⁺ 電流を分ける考え方を説明できる
  - 測った電流と反転電位からコンダクタンスの時間変化を求められる
prerequisites: [mn.membrane-capacitance, mn.ghk]
teaches: [mn.voltage-clamp]
references:
  - ref: ref.hodgkin-huxley-1952
  - ref: ref.hodgkin-katz-1949
  - ref: ref.gerstner-2014
resume: |
  - 膜電流 $I_m = C_m\dfrac{dV}{dt} + I_{\mathrm{ion}}$。電位を一定に保てば $dV/dt = 0$ となり、$I_m = I_{\mathrm{ion}}$。
  - 外液の Na⁺ を透過しない陽イオンで置き換えて K⁺ 電流を測り、差をとって Na⁺ 電流を得る。
  - コンダクタンス $g_i(t) = I_i(t) / (V - E_i)$。
  - 脱分極に対し、$g_\mathrm{K}$ は遅れて S 字状に増えて持続し、$g_\mathrm{Na}$ は速く増えたあと減る（不活性化）。
problems: []
papers:
  - doi: 10.1113/jphysiol.1952.sp004716
    citation: "Hodgkin AL, Huxley AF, Katz B (1952) Measurement of current-voltage relations in the membrane of the giant axon of Loligo. J Physiol 116(4): 424–448"
  - doi: 10.1113/jphysiol.1952.sp004717
    citation: "Hodgkin AL, Huxley AF (1952) Currents carried by sodium and potassium ions through the membrane of the giant axon of Loligo. J Physiol 116(4): 449–472"
simulations: []
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_hh.py::test_clamp_removes_capacitive_current
    - checks/mn/test_hh.py::test_conductance_from_current
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch03.md）。
authoring:
  by: ai-assisted
---

## 何を測りたいのか

前の章までで、膜電位はイオンごとのコンダクタンス $g_i$ で決まることを見た。活動電位を理解するには、$g_i$ が膜電位と時間によってどう変わるかを知る必要がある。ところが活動電位の最中は膜電位そのものが刻々と変わるため、「この電位でのコンダクタンス」を直接測ることができない。

この問題を解いたのが電位固定法（ボルテージクランプ）である。Hodgkin、Huxley、Katz はヤリイカの巨大軸索でこの方法を使い、1952 年の一連の論文にまとめた。

このとき軸索の中心に細い金属線を通し、測る範囲の軸索全体を同じ電位にしている（空間固定、space clamp）。こうすると軸方向の電流（2 章のケーブルの項）が流れないので、膜の一部分だけを取り出した 1 区画の等価回路（1 章）として扱える。公開中の HH モデルのシミュレーションも、この空間固定の条件を計算している。

## 電位固定の原理

:::definition[電位固定法]
膜電位を測りながら、それが指令値に一致するように電流を注入し続ける負帰還回路で、膜電位を一定に保つ方法。注入した電流が膜を流れる電流に等しい。
:::

:::derivation[容量性電流が消える理由]
膜を流れる電流は、膜容量を充電する電流とイオン電流の和である。

$$
I_m = C_m \frac{dV}{dt} + I_{\mathrm{ion}}
$$

電位を階段状に $V_0$ から $V_1$ へ切り替え、その後 $V_1$ に保つ。切り替えの瞬間を除けば $dV/dt = 0$ なので

$$
I_m = I_{\mathrm{ion}}
$$

となり、注入電流からイオン電流だけを読み取れる。切り替えの瞬間には短い容量性電流が流れるが、時間的に分けて扱える。
:::

さらに、電位を一定に保つと駆動力 $V - E_i$ も一定になる。電流の時間変化はそのままコンダクタンスの時間変化を表す。

## Na⁺ 電流と K⁺ 電流を分ける

測れるのはイオン電流の合計なので、成分に分ける工夫が要る。

:::experiment[外液のイオン置換]
外液の Na⁺ を、膜を透過しない陽イオン（コリンなど）に置き換えると、Na⁺ 電流がほぼ消える。この条件で測った電流をおもに K⁺ 電流とみなし、通常の外液で測った電流との差を Na⁺ 電流とする。Hodgkin と Huxley はこの方法で 2 つの成分を分け、それぞれの時間経過を調べた。

この差し引きは、外液の Na⁺ を置き換えても K⁺ 電流は変わらない（2 種類のイオンの流れは互いに独立である）という仮定にもとづいている。
:::

現在では、Na⁺ チャネルを選択的に阻害するテトロドトキシン（TTX）や、K⁺ チャネルを阻害するテトラエチルアンモニウム（TEA）を使って成分を分けるのが一般的である。

:::derivation[コンダクタンスへの換算]
電流 $I_i(t)$ と反転電位 $E_i$ がわかれば、固定した電位 $V$ でのコンダクタンスは

$$
g_i(t) = \frac{I_i(t)}{V - E_i}
$$

で求まる。$V = E_i$ では割り算ができないが、そこでは電流が 0 になることから反転電位 $E_i$ 自体を測定できる。
:::

## 観察された性質

:::established
脱分極させる電位固定で、2 つのコンダクタンスは次のように振る舞う。

- $g_\mathrm{K}$：少し遅れて S 字状に増え、脱分極を続ける間は高いまま保たれる。
- $g_\mathrm{Na}$：$g_\mathrm{K}$ より速く増えるが、脱分極を続けても自然に減っていく（不活性化）。
- どちらも、脱分極が大きいほど速く大きく変化する。
:::

この 2 つの性質、つまり「速い活性化と遅い不活性化をもつ Na⁺」と「遅い活性化をもつ K⁺」が、活動電位の形を決める。次の項では、これらの時間変化をゲート変数で記述する。

## 実装

:::implementation[電位固定の数値実験（受動膜）]
```python
import numpy as np

# 受動膜に理想的な電位固定をかけ、膜電流を容量性成分とイオン成分に分ける
C_m, g_L, E_L = 1.0, 0.3, -65.0   # [μF/cm^2], [mS/cm^2], [mV]
dt = 0.001                         # [ms]
t = np.arange(0, 5, dt)
V = np.where(t < 1.0, -65.0, -20.0)  # 1 ms で -65 mV から -20 mV へ

dVdt = np.gradient(V, dt)
I_cap = C_m * dVdt          # 切り替えの瞬間だけ大きい
I_ion = g_L * (V - E_L)     # 固定中は一定
print(f"固定中の容量性電流の最大値 {np.max(np.abs(I_cap[t > 1.1])):.2e} μA/cm^2")
print(f"固定中のイオン電流 {I_ion[-1]:.2f} μA/cm^2")
print(f"コンダクタンスの復元 {I_ion[-1] / (V[-1] - E_L):.2f} mS/cm^2")
```
:::
