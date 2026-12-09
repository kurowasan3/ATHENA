---
id: mn.hh.03
title: HH 方程式と活動電位
field: mn
level: ua
estimated_minutes: 90
objectives:
  - HH 方程式（4 変数の連立常微分方程式）を書き下し、各項の物理的な意味を説明できる
  - 静止電位でイオン電流の和がほぼ 0 になることを確かめられる
  - 活動電位の立ち上がり・再分極・後過分極・不応期を、ゲート変数の時間スケールの差で説明できる
  - RK4 で HH 方程式を数値的に解き、反復発火を再現できる
prerequisites: [mn.gating, mn.passive-membrane]
teaches: [mn.hh-model, mn.action-potential]
references:
  - ref: ref.hodgkin-huxley-1952
  - ref: ref.gerstner-2014
  - ref: ref.dayan-abbott-2001
resume: |
  - $C_m \dfrac{dV}{dt} = -\bar g_\mathrm{Na} m^3 h (V - E_\mathrm{Na}) - \bar g_\mathrm{K} n^4 (V - E_\mathrm{K}) - g_L (V - E_L) + I_{\mathrm{ext}}$
  - $\dfrac{dx}{dt} = \alpha_x(V)(1-x) - \beta_x(V)\,x$（$x = m, h, n$）
  - 標準値：$C_m = 1$ μF/cm²、$\bar g_\mathrm{Na}=120$、$\bar g_\mathrm{K}=36$、$g_L=0.3$ mS/cm²、$E_\mathrm{Na}=50$、$E_\mathrm{K}=-77$、$E_L=-54.387$ mV
  - 立ち上がり：$m$ の速い活性化による正帰還。再分極：$h$ の不活性化と $n$ の活性化。不応期：$h$ が戻り $n$ が閉じるまで。
  - 一定電流 10 μA/cm² で反復発火（この実装で約 68 Hz、頂点は約 +40 mV）。
problems: []
papers:
  - doi: 10.1113/jphysiol.1952.sp004764
    citation: "Hodgkin AL, Huxley AF (1952) A quantitative description of membrane current and its application to conduction and excitation in nerve. J Physiol 117(4): 500–544"
simulations: [sim.hh]
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_hh.py::test_resting_state_is_stationary
    - checks/mn/test_hh.py::test_single_spike_and_repetitive_firing
    - checks/mn/test_hh.py::test_firing_rate_and_peak_at_10uA
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
    - checks/mn/test_hh.py::test_repetitive_firing_onset_independent
    - checks/mn/test_hh.py::test_tau_m_range
    - checks/mn/test_hh.py::test_lecture_rates_match_simulation
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch03.md）。
authoring:
  by: ai-assisted
---

## HH 方程式

前の 2 項の結果を等価回路に組み込むと、Hodgkin–Huxley 方程式になる。Hodgkin と Huxley は 1952 年の論文でこの式を示し、手回し計算機による数値積分で活動電位の形と伝導速度を再現した。

:::definition[Hodgkin–Huxley 方程式]
$$
\begin{aligned}
C_m \frac{dV}{dt} = &-\bar g_\mathrm{Na}\, m^3 h\,(V - E_\mathrm{Na}) \\
&- \bar g_\mathrm{K}\, n^4 (V - E_\mathrm{K}) \\
&- g_L (V - E_L) + I_{\mathrm{ext}}
\end{aligned}
$$

$$
\frac{dm}{dt} = \alpha_m(V)(1 - m) - \beta_m(V)\, m
$$

$$
\frac{dh}{dt} = \alpha_h(V)(1 - h) - \beta_h(V)\, h
$$

$$
\frac{dn}{dt} = \alpha_n(V)(1 - n) - \beta_n(V)\, n
$$

状態変数は $(V, m, h, n)$ の 4 つ。速度関数は前の項のものを使う。この式は、電位固定の実験と同じく膜を空間的に一様とみなしたもの（空間固定、1 区画）で、軸索を伝わる活動電位を扱うには 2 章のケーブル方程式と組み合わせる。
:::

| 量 | 値 | 意味 |
| --- | --- | --- |
| $C_m$ | 1 μF/cm² | 比膜容量 |
| $\bar g_\mathrm{Na}$ | 120 mS/cm² | Na⁺ の最大コンダクタンス |
| $\bar g_\mathrm{K}$ | 36 mS/cm² | K⁺ の最大コンダクタンス |
| $g_L$ | 0.3 mS/cm² | 漏れコンダクタンス |
| $E_\mathrm{Na}$ | 50 mV | Na⁺ の反転電位 |
| $E_\mathrm{K}$ | −77 mV | K⁺ の反転電位 |
| $E_L$ | −54.387 mV | 漏れ電流の反転電位 |

$E_L$ の半端な値は、静止電位がちょうど −65 mV になるように選んだ結果である。

:::derivation[静止状態]
$I_{\mathrm{ext}} = 0$ で、すべての変数が時間変化しない状態を考える。ゲート変数の式から $m = m_\infty(V)$、$h = h_\infty(V)$、$n = n_\infty(V)$ である。これを膜電位の式に代入すると、静止電位 $V_r$ は

$$
\begin{aligned}
&\bar g_\mathrm{Na}\, m_\infty^3 h_\infty (V_r - E_\mathrm{Na}) \\
&\quad + \bar g_\mathrm{K}\, n_\infty^4 (V_r - E_\mathrm{K}) + g_L (V_r - E_L) = 0
\end{aligned}
$$

を満たす。$V_r = -65$ mV を代入すると左辺はほぼ 0（$10^{-2}$ μA/cm² 以下）になり、上の $E_L$ の値が静止電位 −65 mV を与えることが確かめられる。
:::

## 活動電位の仕組み

:::established
活動電位の各相は、ゲート変数の時間スケールの違いで説明できる。

1. **立ち上がり**：脱分極で $m$ が速く増え、Na⁺ が流れ込む。流れ込んだ Na⁺ がさらに脱分極させ、$m$ をさらに増やす（正帰還）。膜電位は $E_\mathrm{Na}$ に向かって急上昇する。
2. **再分極**：遅れて $h$ が減って Na⁺ チャネルが不活性化し、$n$ が増えて K⁺ が流れ出る。膜電位は下がる。
3. **後過分極**：$n$ はゆっくり戻るので、しばらく $g_\mathrm{K}$ が静止時より大きく、膜電位は静止電位より下がる。
4. **不応期**：$h$ が回復し $n$ が戻るまでは、次の活動電位が起こりにくい（絶対不応期・相対不応期）。
:::

HH モデルには厳密な意味での閾値電位はない。刺激の強さを少しずつ変えると応答は連続的に変わるが、その変化がある範囲で非常に急なため、実際上は閾値があるように見える。これは 5 章と 9 章で相平面と分岐の言葉で扱う。

:::experiment[刺激電流の強さを変える（数値実験）]
静止状態から $t = 10$ ms に一定電流を入れ続ける数値実験では、次の振る舞いが見られる（下の実装と同じ条件、500 ms の計算）。

- 2 μA/cm²：活動電位は出ず、膜電位が少し上がって落ち着く。
- 5 μA/cm²：活動電位が 1 回だけ出て止まる。
- 6.5 μA/cm²：活動電位を出し続ける（反復発火）。
- 10 μA/cm²：反復発火。後半の発火頻度は約 68 Hz、頂点は約 +40 mV。

反復発火は 0 Hz から連続的に始まらず、約 6.26 μA/cm² を境に、有限の頻度（約 49 Hz）から突然始まる（6.5 μA/cm² では約 55 Hz）。境目のすぐ上では、発火が続くまでに長い過渡状態がある。これは HH モデルの興奮性の特徴で、9 章で「クラス II 興奮性」として扱う。
:::

:::established
HH モデルの限界も知られている。Na⁺ チャネルの不活性化は実際には活性化と独立ではなく、開いたチャネルが不活性化しやすい。また多くの哺乳類ニューロンは、HH モデルにない種類の K⁺ チャネルや Ca²⁺ チャネルをもつ。HH モデルは「どのような種類の電流をどう組み合わせると活動電位が生じるか」を示す枠組みとして使われ、個々の細胞には別のチャネルを加えたモデルが使われる。
:::

## 実装

古典的 Runge–Kutta 法（RK4）で解く。刻み幅は 0.01 ms とする。$m$ の時定数（活動電位が通る −90〜+50 mV の範囲で約 0.06〜0.5 ms、−40 mV 付近で最大）より十分短くないと、計算が不安定になったり誤差が大きくなったりする。

:::implementation[RK4 による HH 方程式の数値積分]
```python
import numpy as np

C_m, g_Na, g_K, g_L = 1.0, 120.0, 36.0, 0.3
E_Na, E_K, E_L = 50.0, -77.0, -54.387

def vtrap(x, y):
    u = x / y
    return y * (1 + u / 2) if abs(u) < 1e-6 else x / (1 - np.exp(-u))

def derivs(state, I_ext):
    V, m, h, n = state
    a_m, b_m = 0.1 * vtrap(V + 40, 10), 4 * np.exp(-(V + 65) / 18)
    a_h, b_h = 0.07 * np.exp(-(V + 65) / 20), 1 / (1 + np.exp(-(V + 35) / 10))
    a_n, b_n = 0.01 * vtrap(V + 55, 10), 0.125 * np.exp(-(V + 65) / 80)
    I_ion = g_Na * m**3 * h * (V - E_Na) + g_K * n**4 * (V - E_K) + g_L * (V - E_L)
    return np.array([
        (I_ext - I_ion) / C_m,
        a_m * (1 - m) - b_m * m,
        a_h * (1 - h) - b_h * h,
        a_n * (1 - n) - b_n * n,
    ])

def simulate(I_amp, t_max=200.0, dt=0.01, t_on=10.0):
    V0 = -65.0
    a_m, b_m = 0.1 * vtrap(V0 + 40, 10), 4.0
    a_h, b_h = 0.07, 1 / (1 + np.exp(3.0))
    a_n, b_n = 0.01 * vtrap(V0 + 55, 10), 0.125
    state = np.array([V0, a_m / (a_m + b_m), a_h / (a_h + b_h), a_n / (a_n + b_n)])
    steps = int(round(t_max / dt))
    t = np.arange(steps + 1) * dt
    V = np.empty(steps + 1)
    V[0] = V0
    for k in range(steps):
        I = I_amp if t[k] >= t_on else 0.0
        k1 = derivs(state, I)
        k2 = derivs(state + dt / 2 * k1, I)
        k3 = derivs(state + dt / 2 * k2, I)
        k4 = derivs(state + dt * k3, I)
        state = state + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        V[k + 1] = state[0]
    return t, V

for I_amp in [2.0, 5.0, 10.0]:
    t, V = simulate(I_amp)
    spikes = np.sum((V[:-1] < 0) & (V[1:] >= 0))
    print(f"I = {I_amp:4.1f} μA/cm^2  活動電位 {spikes} 回  頂点 {V.max():5.1f} mV")
```
:::
