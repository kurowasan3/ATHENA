---
id: mn.membrane.03
title: 膜の等価回路と膜容量
field: mn
level: ub
estimated_minutes: 60
objectives:
  - 脂質二重層を平行板コンデンサとみなして膜容量を見積もれる
  - 膜電位を変えるのに必要なイオン数が細胞内のイオン総数に比べてごく少ないことを計算で示せる
  - イオンごとの電池と抵抗を並べた等価回路から膜電位の方程式を立てられる
  - 定常状態の膜電位をコンダクタンスの重み付き平均として表せる
prerequisites: [mn.nernst, phys.circuits]
teaches: [mn.membrane-capacitance]
references:
  - ref: ref.gerstner-2014
  - ref: ref.koch-1999
resume: |
  - 膜容量 $C_m = \varepsilon_r\varepsilon_0/d$。$\varepsilon_r\approx 2$、$d\approx 2$ nm で約 0.9 μF/cm²。実測は約 1 μF/cm²。
  - 100 mV 変えるのに必要な電荷は $10^{-7}$ C/cm²（1 価イオン約 $6\times10^{11}$ 個/cm²）。細胞内イオンのごく一部。
  - 等価回路：$C_m \dfrac{dV}{dt} = -\sum_i g_i (V - E_i) + I_{\mathrm{ext}}$
  - 定常状態：$V_\infty = \dfrac{\sum_i g_i E_i}{\sum_i g_i}$（コンダクタンスで重み付けした平均）
problems: []
papers: []
simulations: [sim.hh, sim.lif]
verification:
  level: L1
  checked_on: 2026-12-08
  reviewed_by: reviewer
  checks:
    - checks/mn/test_membrane.py::test_bilayer_capacitance_estimate
    - checks/mn/test_membrane.py::test_charge_fraction_is_small
    - checks/mn/test_membrane.py::test_chord_conductance_steady_state
    - checks/mn/test_membrane.py::test_equivalent_circuit_relaxes_with_time_constant
    - checks/mn/test_membrane.py::test_lecture_numbers_misc
  notes: AI の補助で執筆。自動検算を通過し、2026-12-08 に通読担当が通読した（docs/reviews/mn-ch01.md）。
authoring:
  by: ai-assisted
---

## 膜はコンデンサである

脂質二重層の内部は炭化水素鎖でできた絶縁体で、両側を導電性の水溶液がはさんでいる。これは平行板コンデンサと同じ構造である。

:::definition[比膜容量]
膜の単位面積あたりの電気容量を比膜容量 $C_m$ と呼ぶ（2 章以降とシミュレーションでも同じ記号を使う。細胞全体の容量は $C = C_m A$、$A$ は膜の面積）。平行板コンデンサの式から

$$
C_m = \frac{\varepsilon_r \varepsilon_0}{d}
$$

である（$\varepsilon_r$ は比誘電率、$d$ は絶縁層の厚さ）。単位は F/m² だが、神経科学では μF/cm² をよく使う（1 μF/cm² = 0.01 F/m²）。
:::

:::example[値の見積もり]
炭化水素鎖の比誘電率を $\varepsilon_r \approx 2$、絶縁層の厚さを $d \approx 2$ nm とすると

$$
\begin{aligned}
C_m &= \frac{2 \times 8.85\times10^{-12}\ \mathrm{F/m}}{2\times10^{-9}\ \mathrm{m}} \\
&\approx 8.9\times10^{-3}\ \mathrm{F/m^2} \approx 0.89\ \mu\mathrm{F/cm^2}
\end{aligned}
$$

となる。
:::

:::established
生体膜の比膜容量はさまざまな細胞でほぼ同じで、約 1 μF/cm² とされる。以後のモデルではこの値を使う。
:::

## 膜電位を変えるのに必要なイオンの数

膜電位を $\Delta V$ だけ変えるには、膜の両側に $Q = C_m \Delta V$ の電荷を移せばよい。

:::derivation[必要な電荷とイオン数]
$C_m = 1\ \mu\mathrm{F/cm^2}$、$\Delta V = 100$ mV とすると

$$
Q = 10^{-6}\ \mathrm{F/cm^2} \times 0.1\ \mathrm{V} = 10^{-7}\ \mathrm{C/cm^2}
$$

1 価イオン 1 個の電荷 $e = 1.60\times10^{-19}$ C で割ると、イオン数は

$$
\frac{Q}{e} \approx 6.2\times10^{11}\ \text{個/cm}^2
$$

である。
:::

:::example[球形の細胞]
半径 10 μm の球形の細胞を考える。表面積は $4\pi r^2 \approx 1.26\times10^{-5}\ \mathrm{cm^2}$ なので、100 mV 変えるのに必要なイオンは約 $7.8\times10^6$ 個である。

一方、体積は $\frac{4}{3}\pi r^3 \approx 4.19\times10^{-12}$ L で、K⁺ 濃度が 140 mM なら細胞内の K⁺ は約 $3.5\times10^{11}$ 個ある。必要なイオンはその約 $2\times10^{-5}$、つまり 10 万分の 2 程度にすぎない。
:::

この見積もりから、活動電位 1 回程度では細胞内外のイオン濃度はほとんど変わらないことがわかる。そのため、モデルでは平衡電位 $E_i$ を一定とみなしてよい。ただし、体積に比べて表面積の大きい細い突起や、高頻度の発火が長く続く場合、細胞外の狭い隙間では濃度が変わりうるので、この近似は成り立たなくなることがある。

## 等価回路

各イオンの通り道を、平衡電位 $E_i$ の電池とコンダクタンス $g_i$ の抵抗を直列にしたものとみなす。これらと膜容量 $C_m$ を並列につなぐと、膜の等価回路になる。

:::definition[イオン電流]
イオン $i$ の電流密度（外向きを正）を

$$
I_i = g_i\,(V - E_i)
$$

と書く。$V - E_i$ を駆動力と呼ぶ。$V = E_i$ のとき電流の向きが反転するので、$E_i$ は反転電位とも呼ばれる。
:::

GHK 電流式は電圧に対して直線ではないが、ここでは平衡電位のまわりで直線とみなしている。この直線近似が 3 章の Hodgkin–Huxley モデルの出発点である。

:::derivation[膜電位の方程式]
膜の内側に向かって外部から電流密度 $I_{\mathrm{ext}}$ を注入する。キルヒホッフの電流則から、注入した電流は膜容量を充電する電流とイオン電流に分かれる。

$$
I_{\mathrm{ext}} = C_m\frac{dV}{dt} + \sum_i g_i (V - E_i)
$$

$dV/dt$ について整理する。

$$
C_m \frac{dV}{dt} = -\sum_i g_i (V - E_i) + I_{\mathrm{ext}}
$$

$g_i$ が一定なら、$V$ についての 1 階線形微分方程式である。解は時定数 $C_m/\sum_i g_i$ で定常値に近づく指数関数になる（2 章で詳しく扱う）。この方程式は、公開中の LIF モデルと HH モデルのシミュレーションの出発点でもある。HH モデルでは $g_\mathrm{Na}, g_\mathrm{K}$ が膜電位と時間に依存する。
:::

:::derivation[定常状態の膜電位]
$I_{\mathrm{ext}} = 0$ で $dV/dt = 0$ とおくと

$$
\sum_i g_i (V_\infty - E_i) = 0
$$

$V_\infty$ について解く。

$$
V_\infty = \frac{\sum_i g_i E_i}{\sum_i g_i}
$$

定常状態の膜電位は、各イオンの平衡電位をコンダクタンスで重み付けした平均になる。
:::

GHK 電位式と同じく、コンダクタンスの大きいイオンの平衡電位に膜電位が引き寄せられる。違いは、こちらは駆動力についての直線近似にもとづく点である。

## 実装

:::implementation[定常電位の計算]
```python
import numpy as np

E = np.array([-89.0, 61.0, -64.0])   # K+, Na+, Cl- の平衡電位 [mV]（前の項の例示値）
g = np.array([1.0, 0.05, 0.3])       # 相対コンダクタンス（例示値）

v_inf = np.sum(g * E) / np.sum(g)
print(f"定常状態の膜電位 {v_inf:.1f} mV")

# Na+ のコンダクタンスを 100 倍にすると E_Na に近づく
g_active = g * np.array([1, 100, 1])
print(f"g_Na を 100 倍にした場合 {np.sum(g_active * E) / np.sum(g_active):.1f} mV")
```
:::
