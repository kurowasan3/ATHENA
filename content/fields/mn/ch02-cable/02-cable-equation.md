---
id: mn.cable.02
title: ケーブル方程式と長さ定数
field: mn
level: ub
estimated_minutes: 75
objectives:
  - 円柱状の神経突起について、電荷の保存からケーブル方程式を導出できる
  - 長さ定数 $\lambda$ を比膜抵抗・軸索内の抵抗率・半径で表せる
  - 半無限ケーブルの定常解を求め、電位が距離とともに指数関数的に減衰することを示せる
prerequisites: [mn.passive-membrane, math.diffusion-pde]
teaches: [mn.cable-equation]
references:
  - ref: ref.koch-1999
  - ref: ref.dayan-abbott-2001
resume: |
  - ケーブル方程式（$v = V - E_L$）：$\tau_m \dfrac{\partial v}{\partial t} = \lambda^2 \dfrac{\partial^2 v}{\partial x^2} - v$
  - 長さ定数：$\lambda = \sqrt{\dfrac{a R_m}{2 R_i}}$（$a$ は半径、$R_i$ は軸索内の抵抗率）
  - 半無限ケーブルの定常解：$v(x) = v_0\, e^{-x/\lambda}$
  - 例：$a = 2$ μm、$R_m = 20$ kΩ·cm²、$R_i = 100$ Ω·cm で $\lambda \approx 1.4$ mm。$\lambda \propto \sqrt{a}$。
problems: []
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_cable.py::test_cable_equation_from_conservation
    - checks/mn/test_cable.py::test_cable_steady_state_solution
    - checks/mn/test_cable.py::test_length_constant_example
    - checks/mn/test_cable.py::test_cable_equation_from_ohm_and_conservation
    - checks/mn/test_cable.py::test_compartment_chain_decays_with_length_constant
    - checks/mn/test_cable.py::test_finite_difference_implementation_value
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch02.md）。
authoring:
  by: ai-assisted
---

## なぜ場所を考えるのか

前の項では膜電位が細胞全体で同じだと仮定した。しかし軸索や樹状突起は細長く、電流は内部を流れるうちに膜から漏れていく。そのため膜電位は場所によって異なる。この効果を扱うのがケーブル理論である。

## ケーブル方程式の導出

半径 $a$ の円柱を考え、軸に沿った座標を $x$ とする。半径が長さに比べて十分小さく、膜電位は断面内で一様とみなす。

:::definition[記号]
- $R_i$：細胞内液の抵抗率（Ω·cm）
- $R_m$：比膜抵抗（Ω·cm²）、$C_m$：比膜容量（F/cm²）
- $I_a(x,t)$：軸に沿って流れる電流（$+x$ 向きを正）
- $v(x,t) = V(x,t) - E_L$：静止電位からのずれ

細胞外は抵抗が十分小さく、電位は一定とみなす。
:::

:::derivation[電荷の保存から]
断面積 $\pi a^2$ の導体を流れる電流はオームの法則に従う。

$$
I_a = -\frac{\pi a^2}{R_i}\frac{\partial V}{\partial x}
$$

長さ $\Delta x$ の区間を考える。左から入る電流 $I_a(x)$ と右から出る電流 $I_a(x+\Delta x)$ の差は、膜を通って外へ出る電流に等しい。膜の面積は $2\pi a\,\Delta x$ なので

$$
\begin{aligned}
&I_a(x) - I_a(x+\Delta x) \\
&\quad = 2\pi a\,\Delta x\left(C_m\frac{\partial V}{\partial t} + \frac{V - E_L}{R_m}\right)
\end{aligned}
$$

$\Delta x \to 0$ とすると左辺は $-\frac{\partial I_a}{\partial x}\Delta x$ になる。オームの法則を代入する。

$$
\frac{\pi a^2}{R_i}\frac{\partial^2 V}{\partial x^2} = 2\pi a\left(C_m\frac{\partial V}{\partial t} + \frac{V - E_L}{R_m}\right)
$$

両辺に $R_m/(2\pi a)$ をかけ、$v = V - E_L$ で書き直す。

$$
\frac{a R_m}{2 R_i}\frac{\partial^2 v}{\partial x^2} = R_m C_m\frac{\partial v}{\partial t} + v
$$

$\tau_m = R_m C_m$、$\lambda^2 = a R_m/(2R_i)$ とおくと、ケーブル方程式

$$
\tau_m \frac{\partial v}{\partial t} = \lambda^2 \frac{\partial^2 v}{\partial x^2} - v
$$

を得る。
:::

右辺第 1 項は拡散方程式と同じ形で、電位が軸方向に広がることを表す。第 2 項は膜からの漏れによる減衰である。

## 定常解と長さ定数

:::derivation[半無限ケーブル]
$x = 0$ から $x \to \infty$ まで伸びるケーブルの端に一定の電流を注入し続ける。定常状態では $\partial v/\partial t = 0$ なので

$$
\lambda^2 \frac{d^2 v}{dx^2} = v
$$

一般解は $v = A e^{-x/\lambda} + B e^{x/\lambda}$ である。$x\to\infty$ で発散しないためには $B=0$。$x=0$ での値を $v_0$ とすると

$$
v(x) = v_0\, e^{-x/\lambda}
$$

電位は距離 $\lambda$ ごとに $1/e$ に減衰する。
:::

:::example[長さ定数の大きさ]
$a = 2\ \mu\mathrm{m} = 2\times10^{-4}$ cm、$R_m = 2\times10^4\ \Omega\,\mathrm{cm^2}$、$R_i = 100\ \Omega\,\mathrm{cm}$ とすると

$$
\begin{aligned}
\lambda &= \sqrt{\frac{2\times10^{-4} \times 2\times10^4}{2\times100}}\ \mathrm{cm} \\
&= \sqrt{0.02}\ \mathrm{cm} \approx 0.14\ \mathrm{cm} = 1.4\ \mathrm{mm}
\end{aligned}
$$

半径を 4 倍にすると $\lambda$ は 2 倍になる。
:::

$\lambda \propto \sqrt{a}$ なので、太い突起ほど受動的な信号が遠くまで届く。それでも数 mm 程度であり、長い軸索で信号を伝えるには活動電位による能動的な再生が必要になる。

:::established
ケーブル方程式は、細胞外の抵抗を無視し、膜を受動的とみなした近似である。実際の樹状突起は枝分かれし、電位依存性チャネルももつため、詳しい解析には区画モデル（多数の短い円柱をつないだモデル）を数値的に解く。
:::

## 実装

:::implementation[定常解の数値計算]
```python
import numpy as np

a, R_m, R_i = 2e-4, 2e4, 100.0     # [cm], [Ω cm^2], [Ω cm]
lam = np.sqrt(a * R_m / (2 * R_i))  # [cm]
print(f"長さ定数 {lam * 10:.2f} mm")

# 有限差分で lam^2 v'' = v を解く（左端 v=1、右端は十分遠くで v=0）
L, n = 10 * lam, 500
x = np.linspace(0, L, n + 1)
h = x[1] - x[0]
A = np.zeros((n + 1, n + 1))
b = np.zeros(n + 1)
A[0, 0] = 1.0
b[0] = 1.0
A[n, n] = 1.0
for k in range(1, n):
    A[k, k - 1] = A[k, k + 1] = lam**2 / h**2
    A[k, k] = -2 * lam**2 / h**2 - 1
v = np.linalg.solve(A, b)
print(f"x = λ での値 {np.interp(lam, x, v):.4f}（解析解 {np.exp(-1):.4f}）")
```
:::
