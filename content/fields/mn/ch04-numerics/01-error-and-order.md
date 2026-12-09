---
id: mn.numerics.01
title: Euler 法と RK4：誤差と次数
field: mn
level: ua
estimated_minutes: 60
objectives:
  - 局所打ち切り誤差と大域誤差を区別し、Euler 法の局所誤差が $O(\Delta t^2)$、大域誤差が $O(\Delta t)$ になる理由を説明できる
  - RK4 の更新式を書き、線形の方程式で 1 ステップの倍率が $e^{z}$ の 4 次までのテイラー展開になることを確かめられる
  - 刻み幅を半分にしたときの誤差（または解の差）の比から、収束の次数を見積もれる
prerequisites: [mn.passive-membrane, prog.numerical-ode]
teaches: [mn.numerical-integration]
references:
  - ref: ref.hairer-norsett-wanner-1993
  - ref: ref.dayan-abbott-2001
resume: |
  - 局所打ち切り誤差：正確な値から 1 ステップ進めたときの誤差。Euler 法は $\frac{\Delta t^2}{2}y''$、RK4 は $O(\Delta t^5)$。
  - 大域誤差：一定の時刻まで $T/\Delta t$ ステップ積み重ねた誤差。Euler 法は $O(\Delta t)$、RK4 は $O(\Delta t^4)$。
  - 次数の見積もり：$p \approx \log_2\bigl(E(\Delta t)/E(\Delta t/2)\bigr)$。正解がなければ 3 つの刻み幅の解の差の比を使う。
  - 入力が途中で切り替わるときは、切り替え時刻を格子点に乗せないと次数が落ちる。
problems: []
papers: []
simulations: [sim.hh, sim.lif]
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_numerics.py::test_euler_local_error_is_second_order
    - checks/mn/test_numerics.py::test_euler_global_error_first_order_example
    - checks/mn/test_numerics.py::test_rk4_factor_matches_taylor_to_fourth_order
    - checks/mn/test_numerics.py::test_rk4_stage_formulas
    - checks/mn/test_numerics.py::test_rk4_global_error_fourth_order_example
    - checks/mn/test_numerics.py::test_observed_order_from_halving
    - checks/mn/test_numerics.py::test_discontinuous_input_lowers_observed_order
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch04.md）。
authoring:
  by: ai-assisted
---

## 数値解法で何が起きているか

2 章では受動膜の方程式を Euler 法で、3 章では HH 方程式を RK4 で解いた。どちらも、微分方程式

$$
\frac{dy}{dt} = f(t, y)
$$

の解を、刻み幅 $\Delta t$ ごとの点 $t_n = n\Delta t$ での近似値 $y_n$ の列で置き換えている。この章では、その近似がどれだけ正確か、どうすれば確かめられるかを扱う。$y$ は膜電位のような 1 つの量でも、HH モデルの $(V, m, h, n)$ のような組でもよい。

## 2 種類の誤差

:::definition[局所打ち切り誤差と大域誤差]
- **局所打ち切り誤差**：正確な値 $y(t_n)$ から出発して 1 ステップだけ進めたとき、数値解と正確な値 $y(t_{n+1})$ との差。
- **大域誤差**：$t = 0$ から $t = T$ まで $T/\Delta t$ ステップ進めたとき、数値解 $y_N$ と正確な値 $y(T)$ との差。
:::

実際に気にするのは大域誤差だが、手で計算しやすいのは局所誤差である。

:::derivation[Euler 法の局所誤差]
Euler 法は $y_{n+1} = y_n + \Delta t\,f(t_n, y_n)$。正確な解をテイラー展開すると

$$
y(t_n + \Delta t) = y(t_n) + \Delta t\,y'(t_n) + \frac{\Delta t^2}{2}y''(t_n) + O(\Delta t^3)
$$

$y' = f$ なので、Euler 法は右辺の第 2 項までを使っていることになる。局所打ち切り誤差は

$$
y(t_{n+1}) - \bigl(y(t_n) + \Delta t\,f\bigr) = \frac{\Delta t^2}{2}y''(t_n) + O(\Delta t^3)
$$

で、$\Delta t^2$ に比例する。
:::

:::established
$f$ が $y$ について滑らか（リプシッツ連続）で、解も十分滑らかなら、局所誤差が $O(\Delta t^{p+1})$ の方法の大域誤差は $O(\Delta t^{p})$ になる。$T/\Delta t$ 個の局所誤差が積み重なるので、次数が 1 つ下がる（途中で誤差が増幅される分は、$\Delta t$ によらない定数 $e^{LT}$ 程度で抑えられる）。この $p$ を方法の**次数**と呼ぶ。Euler 法は 1 次の方法である。
:::

:::example[受動膜で確かめる]
2 章の受動膜を、静止電位からのずれを初期値で割った量 $w$ で書くと $\tau_m\,dw/dt = -w$、$w(0) = 1$。正確な解は $w(t) = e^{-t/\tau_m}$。Euler 法では 1 ステップごとに $w$ が $(1 - \Delta t/\tau_m)$ 倍されるので、$w_n = (1 - \Delta t/\tau_m)^n$ となる。

$\tau_m = 20$ ms、$t = 20$ ms（正確な値 $e^{-1} \approx 0.3679$）で比べると次のようになる。

| $\Delta t$ | Euler 法 | 大域誤差 |
| --- | --- | --- |
| 1 ms | 0.3585 | $9.39\times10^{-3}$ |
| 0.5 ms | 0.3632 | $4.65\times10^{-3}$ |
| 0.25 ms | 0.3656 | $2.31\times10^{-3}$ |

刻み幅を半分にするたびに誤差もほぼ半分になる。1 次の方法の特徴である。
:::

## RK4

:::definition[古典的 Runge–Kutta 法（RK4）]
$$
\begin{aligned}
k_1 &= f(t_n, y_n), \\
k_2 &= f\!\left(t_n + \tfrac{\Delta t}{2},\ y_n + \tfrac{\Delta t}{2}k_1\right), \\
k_3 &= f\!\left(t_n + \tfrac{\Delta t}{2},\ y_n + \tfrac{\Delta t}{2}k_2\right), \\
k_4 &= f\!\left(t_n + \Delta t,\ y_n + \Delta t\,k_3\right), \\
y_{n+1} &= y_n + \tfrac{\Delta t}{6}\left(k_1 + 2k_2 + 2k_3 + k_4\right)
\end{aligned}
$$
1 ステップで $f$ を 4 回計算し、区間の始め・中ほど・終わりの傾きの重み付き平均で進む。
:::

:::derivation[線形の方程式での RK4 の倍率]
$f = \lambda y$（$\lambda$ は定数）とし、$z = \lambda\Delta t$ とおく。上の式を順に計算すると

$$
\begin{aligned}
k_1 &= \lambda y_n, \quad k_2 = \lambda y_n\left(1 + \tfrac{z}{2}\right), \\
k_3 &= \lambda y_n\left(1 + \tfrac{z}{2} + \tfrac{z^2}{4}\right), \\
k_4 &= \lambda y_n\left(1 + z + \tfrac{z^2}{2} + \tfrac{z^3}{4}\right)
\end{aligned}
$$

となり、まとめると

$$
y_{n+1} = \left(1 + z + \frac{z^2}{2} + \frac{z^3}{6} + \frac{z^4}{24}\right) y_n
$$

である。正確な解の倍率は $e^{z}$ なので、RK4 の倍率は $e^{z}$ のテイラー展開を $z^4$ まで正しく再現している。違いは $z^5$ の項からで、局所誤差は $O(\Delta t^5)$、大域誤差は $O(\Delta t^4)$ になる。RK4 は 4 次の方法である。
:::

同じ受動膜の例で RK4 の大域誤差は、$\Delta t = 1$ ms で $2.00\times10^{-8}$、0.5 ms で $1.22\times10^{-9}$ になる。刻み幅を半分にすると誤差は約 1/16 になる。同じ $\Delta t = 1$ ms でも、Euler 法より 5 桁以上小さい。1 ステップあたりの計算は Euler 法の 4 倍だが、同じ精度を得るのに必要なステップ数ははるかに少ない。

## 次数を数値で見積もる

:::definition[観測された次数]
大域誤差が $E(\Delta t) \approx C\,\Delta t^p$ なら、刻み幅を半分にすると $E$ は $2^{-p}$ 倍になる。よって

$$
p \approx \log_2 \frac{E(\Delta t)}{E(\Delta t/2)}
$$

正解がわからないときは、3 つの刻み幅 $\Delta t, \Delta t/2, \Delta t/4$ の数値解 $y_1, y_2, y_3$ の差を使う。

$$
p \approx \log_2 \frac{|y_1 - y_2|}{|y_2 - y_3|}
$$
:::

この見積もりが理論どおりの次数になるのは、$\Delta t$ が十分小さく、解が滑らかな場合に限られる。計算した次数が理論と違えば、刻み幅がまだ大きすぎるか、実装に誤りがあるか、方程式が滑らかでないかのどれかである。

:::established
**入力が途中で切り替わる場合**：注入電流のように、右辺 $f$ がある時刻で不連続に変わると、その時刻をまたぐステップでは上のテイラー展開が成り立たない。RK4 でも、切り替え時刻が格子点に乗らないと誤差は $\Delta t$ の 1 乗程度でしか減らず、切り替えが格子のどこに入るかで誤差が上下する。切り替え時刻を格子点に乗せ、1 ステップの間は入力を一定に保てば、4 次の収束が保たれる。公開中の HH・LIF のシミュレーションは、入力を各ステップの始めの値で一定に保っている。
:::

## 実装

:::implementation[Euler 法と RK4 の次数を確かめる]
```python
import numpy as np

tau, T = 20.0, 20.0           # 受動膜：tau dw/dt = -w, w(0) = 1
f = lambda w: -w / tau
exact = np.exp(-T / tau)

def euler(dt):
    w = 1.0
    for _ in range(round(T / dt)):
        w = w + dt * f(w)
    return w

def rk4(dt):
    w = 1.0
    for _ in range(round(T / dt)):
        k1 = f(w); k2 = f(w + dt / 2 * k1); k3 = f(w + dt / 2 * k2); k4 = f(w + dt * k3)
        w = w + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return w

for name, method in [("Euler", euler), ("RK4", rk4)]:
    errs = [abs(method(dt) - exact) for dt in (1.0, 0.5, 0.25)]
    orders = [np.log2(a / b) for a, b in zip(errs, errs[1:])]
    print(name, ["%.2e" % e for e in errs], "次数", np.round(orders, 2))
```
:::
