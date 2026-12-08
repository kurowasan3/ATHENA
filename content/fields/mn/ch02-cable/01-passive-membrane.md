---
id: mn.cable.01
title: 受動膜の応答と膜時定数
field: mn
level: ub
estimated_minutes: 60
objectives:
  - 単一区画の受動膜の方程式を立て、ステップ電流に対する応答を解析的に解ける
  - 膜時定数 $\tau_m = R_m C_m$ と入力抵抗の意味を説明できる
  - Euler 法で同じ方程式を数値的に解き、解析解と比べられる
prerequisites: [mn.membrane-capacitance, math.linear-ode]
teaches: [mn.passive-membrane]
references:
  - ref: ref.gerstner-2014
  - ref: ref.koch-1999
resume: |
  - 受動膜：$\tau_m \dfrac{dV}{dt} = -(V - E_L) + R_{\mathrm{in}} I$、$\tau_m = R_m C_m$
  - ステップ電流 $I$（$t\ge 0$）への応答：$V(t) = E_L + R_{\mathrm{in}} I\,(1 - e^{-t/\tau_m})$
  - 例：$R_m = 20$ kΩ·cm²、$C_m = 1$ μF/cm² で $\tau_m = 20$ ms。時定数は細胞の大きさに依らない。
  - 入力抵抗 $R_{\mathrm{in}} = R_m / A$ は面積に反比例する。半径 10 μm の球で約 1.6 GΩ。
problems: [p.mn.cable.0001]
papers: []
simulations: [sim.lif]
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_cable.py::test_rc_step_response
    - checks/mn/test_cable.py::test_rc_example_numbers
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
    - checks/mn/test_cable.py::test_euler_is_first_order
    - checks/mn/test_cable.py::test_time_constant_does_not_depend_on_size
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch02.md）。
authoring:
  by: ai-assisted
---

## 受動膜のモデル

前の章の等価回路で、すべてのコンダクタンスが一定の場合を考える。このような膜を受動膜と呼ぶ。コンダクタンスの和を $g_L$、重み付き平均の電位を $E_L$ とまとめると、膜電位の方程式は 1 本の電池と抵抗で書ける。

:::definition[漏れ電流と静止電位]
$g_L = \sum_i g_i$、$E_L = \sum_i g_i E_i / g_L$ とおくと

$$
\sum_i g_i (V - E_i) = g_L (V - E_L)
$$

と書ける。$g_L$ を漏れコンダクタンス、$E_L$ を受動膜の静止電位と呼ぶ。比膜抵抗は $R_m = 1/g_L$（単位 Ω·cm²）である。
:::

:::derivation[膜時定数の導入]
等価回路の式

$$
C_m \frac{dV}{dt} = -g_L (V - E_L) + \frac{I}{A}
$$

に $R_m = 1/g_L$ をかける（$I$ は注入電流、$A$ は膜の面積）。

$$
R_m C_m \frac{dV}{dt} = -(V - E_L) + \frac{R_m}{A}\,I
$$

$\tau_m = R_m C_m$、$R_{\mathrm{in}} = R_m/A$ とおく。

$$
\tau_m \frac{dV}{dt} = -(V - E_L) + R_{\mathrm{in}}\,I
$$

$\tau_m$ を膜時定数、$R_{\mathrm{in}}$ を入力抵抗と呼ぶ。
:::

$\tau_m$ は比膜抵抗と比膜容量の積なので、細胞の大きさに依らない。一方、$R_{\mathrm{in}}$ は面積に反比例し、小さな細胞ほど同じ電流で大きく電位が動く。

## ステップ電流への応答

:::derivation[解析解]
$t<0$ で $V = E_L$、$t \ge 0$ で一定の電流 $I$ を注入する。$v = V - E_L$ とおくと

$$
\tau_m \frac{dv}{dt} = -v + R_{\mathrm{in}} I, \qquad v(0) = 0
$$

定常解は $v_\infty = R_{\mathrm{in}} I$ である。$w = v - v_\infty$ とおくと $\tau_m\,dw/dt = -w$ なので $w(t) = w(0)e^{-t/\tau_m} = -v_\infty e^{-t/\tau_m}$。よって

$$
V(t) = E_L + R_{\mathrm{in}} I\left(1 - e^{-t/\tau_m}\right)
$$

$t = \tau_m$ で定常値の $1 - e^{-1} \approx 63\%$ に達する。
:::

電流を止めると、電位は同じ時定数 $\tau_m$ で $E_L$ に戻る。実験ではこの立ち上がりや減衰の速さから $\tau_m$ を測り、定常値から $R_{\mathrm{in}}$ を求める。

:::example[典型的な値]
$R_m = 20\ \mathrm{k\Omega\,cm^2}$、$C_m = 1\ \mu\mathrm{F/cm^2}$ とすると

$$
\begin{aligned}
\tau_m &= 2\times10^4\ \Omega\,\mathrm{cm^2} \times 10^{-6}\ \mathrm{F/cm^2} \\
&= 20\ \mathrm{ms}
\end{aligned}
$$

半径 10 μm の球形の細胞（$A \approx 1.26\times10^{-5}\ \mathrm{cm^2}$）では

$$
R_{\mathrm{in}} = \frac{2\times10^4}{1.26\times10^{-5}}\ \Omega \approx 1.6\ \mathrm{G\Omega}
$$

なので、10 pA の電流で定常状態の電位は約 16 mV 上がる。
:::

:::experiment[電流注入による時定数の測定]
細胞内に電極を刺し、小さな矩形の電流パルスを注入して膜電位の応答を記録する。応答が指数関数 $1 - e^{-t/\tau}$ に当てはまれば、その細胞は注入した範囲で受動膜とみなせる。樹状突起をもつ実際のニューロンでは、応答は 1 つの指数関数では表せず、複数の時定数が現れる。これは膜電位が場所によって違うためで、次の項のケーブル理論が必要になる。
:::

## 数値解法との比較

解析解がある方程式は、数値解法の精度を確かめる教材になる。最も単純な Euler 法では、時間を $\Delta t$ 刻みにして

$$
V_{n+1} = V_n + \frac{\Delta t}{\tau_m}\left(-(V_n - E_L) + R_{\mathrm{in}} I\right)
$$

と更新する。

:::implementation[Euler 法と解析解]
```python
import numpy as np

tau_m = 20.0      # [ms]
E_L = -65.0       # [mV]
R_in = 1.6e3      # [MΩ]（1.6 GΩ）
I = 0.01          # [nA]（10 pA）。MΩ × nA = mV

def euler(dt, t_max=100.0):
    n = int(round(t_max / dt))
    v = np.empty(n + 1)
    v[0] = E_L
    for k in range(n):
        v[k + 1] = v[k] + dt / tau_m * (-(v[k] - E_L) + R_in * I)
    return np.arange(n + 1) * dt, v

for dt in [1.0, 0.1, 0.01]:
    t, v = euler(dt)
    exact = E_L + R_in * I * (1 - np.exp(-t / tau_m))
    print(f"dt = {dt:5.2f} ms  最大誤差 {np.max(np.abs(v - exact)):.2e} mV")
```
:::

刻み幅を 1/10 にすると誤差もおよそ 1/10 になる。これは Euler 法が 1 次の方法であることを反映している。HH モデルのように速い変化を含む方程式では刻み幅の選び方がさらに重要になり、4 章で詳しく扱う。
