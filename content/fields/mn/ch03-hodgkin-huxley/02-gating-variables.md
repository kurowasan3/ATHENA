---
id: mn.hh.02
title: ゲート変数の動力学
field: mn
level: ua
estimated_minutes: 90
objectives:
  - 2 状態のゲートの遷移から、ゲート変数の微分方程式を導出できる
  - 一定電位でのゲート変数の解を求め、定常値 $x_\infty$ と時定数 $\tau_x$ を速度定数で表せる
  - $g_\mathrm{K} = \bar g_\mathrm{K} n^4$ が S 字状の立ち上がりを生む理由を説明できる
  - 速度関数の除去可能な特異点を正しく扱う実装ができる
prerequisites: [mn.voltage-clamp, math.linear-ode]
teaches: [mn.gating]
references:
  - ref: ref.hodgkin-huxley-1952
  - ref: ref.gerstner-2014
  - ref: ref.dayan-abbott-2001
resume: |
  - ゲート変数 $x \in [0,1]$（開いているゲートの割合）：$\dfrac{dx}{dt} = \alpha_x(V)(1-x) - \beta_x(V)\,x$
  - 書き換え：$\tau_x \dfrac{dx}{dt} = x_\infty - x$、$x_\infty = \dfrac{\alpha_x}{\alpha_x+\beta_x}$、$\tau_x = \dfrac{1}{\alpha_x+\beta_x}$
  - 一定電位での解：$x(t) = x_\infty + (x_0 - x_\infty)e^{-t/\tau_x}$
  - $g_\mathrm{K} = \bar g_\mathrm{K} n^4$、$g_\mathrm{Na} = \bar g_\mathrm{Na} m^3 h$。$-65$ mV で $n_\infty \approx 0.32$、$m_\infty \approx 0.053$、$h_\infty \approx 0.60$。
problems: [p.mn.hh.0001]
papers:
  - doi: 10.1113/jphysiol.1952.sp004764
    citation: "Hodgkin AL, Huxley AF (1952) A quantitative description of membrane current and its application to conduction and excitation in nerve. J Physiol 117(4): 500–544"
simulations: [sim.hh]
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_hh.py::test_gating_solution
    - checks/mn/test_hh.py::test_steady_state_values_at_rest
    - checks/mn/test_hh.py::test_removable_singularity_limits
    - checks/mn/test_hh.py::test_power_law_delays_onset
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
    - checks/mn/test_hh.py::test_tau_m_range
    - checks/mn/test_hh.py::test_lecture_rates_match_simulation
    - checks/mn/test_hh.py::test_q10_factor
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch03.md）。
authoring:
  by: ai-assisted
---

## 2 状態のゲート

Hodgkin と Huxley は、膜の中に「開」と「閉」の 2 状態をとる粒子（ゲート）があり、その状態がコンダクタンスを決めると考えた。現在ではこれがイオンチャネルの開閉に大まかに対応することがわかっているが、モデル自体はチャネルの分子構造を知らずに組み立てられた現象論である。ゲートの数（$n^4$ の 4 など）も、チャネルの部品の数をそのまま表すとは限らない。

:::definition[ゲート変数]
ある種類のゲートのうち、開いているものの割合を $x$（$0 \le x \le 1$）とする。閉から開への遷移の速度定数を $\alpha_x(V)$、開から閉への速度定数を $\beta_x(V)$ とする。どちらも膜電位に依存し、単位は 1/ms である。
:::

:::derivation[ゲート変数の方程式]
時間 $dt$ の間に、閉じているゲート（割合 $1-x$）のうち $\alpha_x\,dt$ の割合が開き、開いているゲート（割合 $x$）のうち $\beta_x\,dt$ の割合が閉じる。

$$
dx = \alpha_x (1 - x)\,dt - \beta_x x\,dt
$$

両辺を $dt$ で割る。

$$
\frac{dx}{dt} = \alpha_x (1 - x) - \beta_x x
$$

右辺を $x$ について整理する。

$$
\frac{dx}{dt} = \alpha_x - (\alpha_x + \beta_x)\,x
$$

$x_\infty = \alpha_x/(\alpha_x+\beta_x)$、$\tau_x = 1/(\alpha_x+\beta_x)$ とおくと

$$
\tau_x \frac{dx}{dt} = x_\infty - x
$$

となる。$x_\infty$ は定常値、$\tau_x$ は緩和の時定数である。
:::

:::derivation[一定電位での解]
電位固定で $V$ を一定に保つと、$\alpha_x$、$\beta_x$、したがって $x_\infty$ と $\tau_x$ も一定になる。初期値を $x(0) = x_0$ とする。$y = x - x_\infty$ とおくと $\tau_x\,dy/dt = -y$ なので

$$
x(t) = x_\infty + (x_0 - x_\infty)\,e^{-t/\tau_x}
$$

ゲート変数は時定数 $\tau_x$ で新しい定常値へ指数関数的に近づく。
:::

## なぜ $n^4$ なのか

電位固定で測った $g_\mathrm{K}$ は S 字状に立ち上がった（前の項）。1 つのゲート変数 $n$ をそのまま使うと、立ち上がりは指数関数的で S 字にならない。Hodgkin と Huxley は、4 つの独立なゲートがすべて開いたときだけ通れると考え、$g_\mathrm{K} = \bar g_\mathrm{K} n^4$ とした。

:::derivation[べき乗が立ち上がりを遅らせる]
静止状態で $n_0$ が小さく、脱分極で $n_\infty$ が大きくなる場合を考える。$t = 0$ での変化率は

$$
\frac{d}{dt}n^4\Big|_{t=0} = 4n_0^3\,\frac{dn}{dt}\Big|_{t=0} = 4n_0^3\,\frac{n_\infty - n_0}{\tau_n}
$$

である。$n_0$ が小さいと $n_0^3$ はさらに小さいので、最初はほとんど増えない。$n$ が大きくなるにつれて $n^4$ は急に増え、S 字状の曲線になる。
:::

Na⁺ については、速く開く活性化ゲート $m$ が 3 つと、ゆっくり閉じる不活性化ゲート $h$ が 1 つあると考え、$g_\mathrm{Na} = \bar g_\mathrm{Na} m^3 h$ とした。脱分極すると $m$ は速く増え、$h$ はゆっくり減るので、$g_\mathrm{Na}$ は一時的に大きくなってから下がる。

## 速度関数

速度関数の形は、電位固定のデータに合うように選ばれた経験式である。以下は静止電位を −65 mV にとった、現在よく使われる表し方である（$V$ は mV、速度は 1/ms）。

$$
\begin{aligned}
\alpha_n &= \frac{0.01\,(V+55)}{1 - e^{-(V+55)/10}}, \\
\beta_n &= 0.125\,e^{-(V+65)/80}
\end{aligned}
$$

$$
\begin{aligned}
\alpha_m &= \frac{0.1\,(V+40)}{1 - e^{-(V+40)/10}}, \\
\beta_m &= 4\,e^{-(V+65)/18}
\end{aligned}
$$

$$
\begin{aligned}
\alpha_h &= 0.07\,e^{-(V+65)/20}, \\
\beta_h &= \frac{1}{1 + e^{-(V+35)/10}}
\end{aligned}
$$

:::example[静止電位での値]
$V = -65$ mV では次のようになる。

| ゲート | 定常値 $x_\infty$ | 時定数 $\tau_x$ [ms] |
| --- | --- | --- |
| $m$ | 0.053 | 0.24 |
| $h$ | 0.596 | 8.5 |
| $n$ | 0.318 | 5.5 |

$m$ の時定数は $h$ や $n$ より 1 桁以上短い。この時間スケールの差が、Na⁺ が先に流れ込み、遅れて K⁺ が流れ出る活動電位の順序を生む。
:::

:::established
これらの速度関数は 6.3 °C のヤリイカ巨大軸索のデータに合わせたものである。温度を上げると速度は速くなり、Hodgkin と Huxley は温度係数 $Q_{10} = 3$ として、すべての速度に $\phi = 3^{(T - 6.3)/10}$ をかけて補正した。
:::

## 除去可能な特異点

$\alpha_n$ は $V = -55$ mV で、$\alpha_m$ は $V = -40$ mV で、分子と分母がともに 0 になる。式のまま計算すると 0/0 になるが、極限は有限である。

:::derivation[特異点での極限]
$u = x/y$ とおくと、$e^{-u} = 1 - u + u^2/2 - \cdots$ より

$$
\frac{x}{1 - e^{-x/y}} = \frac{y\,u}{u - u^2/2 + \cdots} = y\left(1 + \frac{u}{2} + O(u^2)\right)
$$

$x \to 0$ の極限は $y$ である。したがって $\alpha_n(-55) = 0.01 \times 10 = 0.1$、$\alpha_m(-40) = 0.1 \times 10 = 1$ となる。
:::

数値計算でちょうどこの電位を通る確率は小さいが、ゼロではない。実装では、$|u|$ が十分小さいときに展開式を使う。

## 実装

:::implementation[速度関数とゲート変数の緩和]
```python
import numpy as np

def vtrap(x, y):
    """x / (1 - exp(-x/y))。x → 0 の特異点では展開式 y (1 + x/(2y)) を使う。"""
    u = np.asarray(x, dtype=float) / y
    safe = np.where(np.abs(u) < 1e-6, 1.0, u)
    return np.where(np.abs(u) < 1e-6, y * (1 + u / 2), y * safe / (1 - np.exp(-safe)))

def rates(V):
    a_n = 0.01 * vtrap(V + 55, 10)
    b_n = 0.125 * np.exp(-(V + 65) / 80)
    a_m = 0.1 * vtrap(V + 40, 10)
    b_m = 4 * np.exp(-(V + 65) / 18)
    a_h = 0.07 * np.exp(-(V + 65) / 20)
    b_h = 1 / (1 + np.exp(-(V + 35) / 10))
    return a_n, b_n, a_m, b_m, a_h, b_h

for V in [-65.0, -40.0, 0.0]:
    a_n, b_n, a_m, b_m, a_h, b_h = rates(V)
    print(f"V = {V:6.1f} mV  n_inf = {a_n / (a_n + b_n):.3f}  m_inf = {a_m / (a_m + b_m):.3f}  "
          f"h_inf = {a_h / (a_h + b_h):.3f}")

# -65 mV から 0 mV への電位固定での g_K の立ち上がり（n^4）
a_n0, b_n0, *_ = rates(-65.0)
a_n1, b_n1, *_ = rates(0.0)
n0, n_inf, tau_n = a_n0 / (a_n0 + b_n0), a_n1 / (a_n1 + b_n1), 1 / (a_n1 + b_n1)
t = np.linspace(0, 10, 6)
n = n_inf + (n0 - n_inf) * np.exp(-t / tau_n)
print("t [ms]   :", np.round(t, 1))
print("g_K/gbar :", np.round(n**4, 3))
```
:::
