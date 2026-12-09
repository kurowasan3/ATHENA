---
id: mn.numerics.02
title: 安定性と硬い方程式
field: mn
level: ua
estimated_minutes: 75
objectives:
  - 試験方程式 $dy/dt = \lambda y$ で陽的 Euler 法の安定条件を導き、受動膜では $\Delta t < 2\tau_m$ になることを示せる
  - 後退（陰的）Euler 法がどの刻み幅でも安定であることを、1 ステップの倍率から示せる
  - 硬い方程式の意味を説明し、HH 方程式の固有値（時定数）の幅と結びつけられる
  - HH シミュレーションの刻み幅の上限が、どの考え方で決まっているかを説明できる
prerequisites: [mn.numerical-integration, mn.hh-model]
teaches: [mn.numerical-integration]
references:
  - ref: ref.hairer-wanner-1996
  - ref: ref.hairer-norsett-wanner-1993
resume: |
  - 陽的 Euler 法の倍率 $1 + \lambda\Delta t$。$\lambda = -1/\tau$ なら安定条件は $\Delta t < 2\tau$。$\tau < \Delta t < 2\tau$ では符号が交互に変わりながら減衰する。
  - RK4 の実軸上の安定限界は $\lambda\Delta t \approx -2.785$。後退 Euler 法の倍率 $1/(1 - \lambda\Delta t)$ は常に安定（ただし 1 次）。
  - 硬い方程式：速い時間スケールと遅い時間スケールが混在し、精度ではなく安定性のために小さな刻み幅が必要になる方程式。
  - HH：静止時の固有値は −4.68 から −0.12 /ms（比 約 39）、立ち上がりでは最大 約 −36 /ms。RK4 は約 0.09 ms で発散し始める。
problems: []
papers: []
simulations: [sim.hh]
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_numerics.py::test_euler_stability_condition
    - checks/mn/test_numerics.py::test_rk4_real_stability_limit
    - checks/mn/test_numerics.py::test_backward_euler_unconditionally_stable
    - checks/mn/test_numerics.py::test_hh_eigenvalues_at_rest
    - checks/mn/test_numerics.py::test_hh_stiffness_during_upstroke_and_actual_limit
    - checks/mn/test_numerics.py::test_simulation_step_limit_formula
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch04.md）。
authoring:
  by: ai-assisted
---

## 精度とは別の問題

前の項では、刻み幅を小さくすれば誤差が小さくなることを見た。しかし刻み幅を大きくしたときに起こるのは、誤差が少し増えることだけではない。ある刻み幅を超えると、数値解が正確な解から離れて際限なく大きくなる（発散する）。これが**数値的な不安定**で、誤差の大きさとは別の問題である。

## 試験方程式と安定条件

:::definition[試験方程式と安定性]
$$
\frac{dy}{dt} = \lambda y \qquad (\lambda < 0)
$$

の正確な解 $y = y_0 e^{\lambda t}$ は 0 に減衰する。数値解法を当てはめると 1 ステップごとに $y$ が一定の倍率 $g(z)$（$z = \lambda\Delta t$）倍される。$|g(z)| < 1$ なら数値解も減衰し、これを**安定**という。$|g(z)| > 1$ なら数値解は発散する。
:::

受動膜の方程式 $\tau_m\,dw/dt = -w$ は、$\lambda = -1/\tau_m$ の試験方程式そのものである。HH 方程式のような非線形の方程式でも、ある状態のまわりで線形化すると、ヤコビ行列の固有値 $\lambda$ ごとに試験方程式と同じ振る舞いが現れる。

:::derivation[陽的 Euler 法の安定条件]
Euler 法では $y_{n+1} = y_n + \Delta t\,\lambda y_n = (1 + z)\,y_n$ なので $g(z) = 1 + z$。$|1 + z| < 1$ は $-2 < z < 0$ と同じなので、$\lambda = -1/\tau$ のとき

$$
0 < \Delta t < 2\tau
$$

が安定の条件になる。
:::

倍率 $1 - \Delta t/\tau$ の値で、数値解の振る舞いは 3 つに分かれる。

| 刻み幅 | 倍率 | 数値解 |
| --- | --- | --- |
| $\Delta t < \tau$ | 0 と 1 の間 | 正確な解と同じく、符号を変えずに減衰する |
| $\tau < \Delta t < 2\tau$ | −1 と 0 の間 | 1 ステップごとに符号が変わりながら減衰する（正確な解にはない振動） |
| $\Delta t > 2\tau$ | −1 より小さい | 符号が変わりながら大きくなる（発散） |

たとえば $\tau = 10$ ms で $\Delta t = 15$ ms なら倍率は −0.5 で、減衰はするが正負に振動する。「1 ステップごとに符号が変わる振動」は、数値的な不安定の典型的なしるしである。

:::established
同じ考え方で、ほかの方法の安定な範囲（安定領域）が求められる。RK4 の倍率 $1 + z + z^2/2 + z^3/6 + z^4/24$ は、実軸上では $-2.785 < z < 0$ で絶対値が 1 より小さい。陽的 Euler 法（$-2 < z < 0$）より少し広いが、どちらの方法にも「$|\lambda|\Delta t$ がある値を超えると発散する」という上限がある。このような方法を**陽的**な方法という。
:::

## 後退 Euler 法

:::derivation[後退 Euler 法の安定性]
傾きを区間の終わりの値で評価する方法を**後退（陰的）Euler 法**という。

$$
y_{n+1} = y_n + \Delta t\,f(t_{n+1}, y_{n+1})
$$

未知の $y_{n+1}$ が右辺にも現れるので、一般には毎ステップ方程式を解く必要がある。試験方程式では $y_{n+1} = y_n + z\,y_{n+1}$ から

$$
g(z) = \frac{1}{1 - z}
$$

$z < 0$ なら分母は 1 より大きいので、どんな刻み幅でも $0 < g(z) < 1$ になり、符号も変わらない。
:::

後退 Euler 法は安定性の上限がない代わりに、精度は陽的 Euler 法と同じ 1 次である（$1/(1 - z)$ と $e^z$ は $z^2$ の項から違う）。刻み幅を大きくしても発散はしないが、正確になるわけではない。

## 硬い方程式

:::definition[硬い方程式]
速く変化する成分と遅く変化する成分が混在する方程式を**硬い**（stiff）方程式という。陽的な方法では、刻み幅が最も速い成分（最大の $|\lambda|$）で決まる安定条件に縛られる。知りたいのが遅い成分の振る舞いでも、精度のためではなく安定のために、小さな刻み幅で長い時間を計算しなければならない。
:::

:::example[HH 方程式の固有値]
HH 方程式を静止状態（−65 mV）のまわりで線形化すると、ヤコビ行列の固有値は約 −4.68、$-0.20 \pm 0.38i$、−0.12 /ms になる。最も速い成分と最も遅い成分の比は約 39 である（複素数の組は、静止電位のまわりの減衰振動を表す）。

活動電位の立ち上がり（+37 mV 付近）では、Na⁺ のコンダクタンスが大きくなるため、最大の固有値は約 −36 /ms まで大きくなる。静止時の最も遅い成分との比は約 300 で、HH 方程式は活動電位の間に強く硬くなる。
:::

:::experiment[HH 方程式で RK4 が発散する刻み幅]
3 章の RK4 の実装で、10 μA/cm² の一定電流を入れた計算を刻み幅を変えて行うと、約 0.09 ms を超えたところで、活動電位の立ち上がり（12.3 ms 付近）で発散する。立ち上がりでの最大の固有値から RK4 の安定限界を見積もると $2.785/36 \approx 0.077$ ms で、実際の値と桁が合う（大きな固有値が一瞬しか現れないので、実際にはもう少し大きな刻み幅まで耐える）。
:::

## シミュレーションの刻み幅の上限

公開中の HH シミュレーションは、入力された刻み幅が次の上限を超えると、自動で小さくして知らせる。

$$
\Delta t_{\max} = \frac{2}{(\bar g_\mathrm{Na} + \bar g_\mathrm{K} + g_L)/C_m + 40}
$$

:::derivation[上限の考え方]
固有値の大きさを、方程式の係数から上から見積もる。膜電位の式で $V$ にかかる係数は $-(\bar g_\mathrm{Na}m^3h + \bar g_\mathrm{K}n^4 + g_L)/C_m$ で、ゲート変数は 1 以下なので、その大きさは $(\bar g_\mathrm{Na} + \bar g_\mathrm{K} + g_L)/C_m$ を超えない。ゲート変数の式の係数 $\alpha + \beta$ は、−100〜+50 mV で最大約 28 /ms（$m$、−100 mV）なので、余裕を見て 40 とする。この 2 つの和を最大の固有値の目安とし、RK4 の限界 2.785 より小さい 2 を使って、安全側に刻み幅を決めている。
:::

標準値では $\Delta t_{\max} = 2/196.3 \approx 0.0102$ ms で、上の実験で発散し始めた約 0.09 ms より 8〜9 倍小さい。ヤコビ行列の固有値を毎ステップ計算する代わりに、パラメータだけから決まる安全な値を使っている。最大 Na コンダクタンスを大きくすると上限も小さくなる（300 mS/cm² で約 0.0053 ms）。

この上限は安定性のためのもので、精度を保証するものではない。刻み幅がこの上限より小さくても、求めたい量に十分な精度があるかは、次の項の方法で別に確かめる。

## 硬い方程式の解き方

:::established
硬い方程式には、後退 Euler 法や後退微分公式（BDF）のような陰的な方法が使われる。安定性の制約がないので、遅い成分に合わせた大きな刻み幅で進められる。実用的な積分器（SciPy の LSODA など）は、方程式が硬いかどうかを途中で判定し、陽的な方法と陰的な方法を切り替えたり、刻み幅を自動で調整したりする。この教材の検算でも、HH 方程式の独立な照合に LSODA を使っている。
:::

## 実装

:::implementation[Euler 法の安定性の境目を見る]
```python
import numpy as np

tau = 10.0
for dt in [5.0, 15.0, 19.0, 21.0, 25.0]:
    g = 1 - dt / tau                  # 1 ステップの倍率
    w = [1.0]
    for _ in range(6):
        w.append(w[-1] * g)
    state = "安定" if abs(g) < 1 else "発散"
    print(f"dt = {dt:4.1f} ms  倍率 {g:+.2f}  {state}  ", np.round(w, 3))
```
:::
