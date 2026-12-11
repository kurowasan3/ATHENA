---
id: sp.signals.03
title: インパルス応答と周波数応答
field: sp
level: ub
estimated_minutes: 50
objectives:
  - 1 次の RC 回路（受動膜）のインパルス応答とステップ応答を求められる
  - 因果性と BIBO 安定性を、インパルス応答の言葉で判定できる
  - 複素指数関数が LTI システムの固有関数であることを示し、周波数応答を計算できる
prerequisites: [sp.convolution]
teaches: [sp.impulse-response]
references:
  - ref: ref.mit-6003-2011
  - ref: ref.smith-dspguide
  - ref: ref.oppenheim-schafer
resume: |
  - 受動膜 $\tau\, dV/dt = -V + R I$ のインパルス応答は $h(t) = (R/\tau)\, e^{-t/\tau} u(t)$、ステップ応答は $RI(1 - e^{-t/\tau})$。
  - 因果的：$t < 0$ で $h = 0$。BIBO 安定：$\sum |h[n]| < \infty$。$a^n u[n]$ は $|a| < 1$ で安定（和 $1/(1 - |a|)$）。
  - $e^{i\omega t}$ を入れると $H(\omega) e^{i\omega t}$ が出る。受動膜では $H = 1/(1 + i\omega\tau)$（$R = 1$）。
  - $\tau = 10$ ms：遮断周波数 15.9 Hz で $|H| = 0.707$・位相 −45°。50 Hz で 0.303、100 Hz で 0.157。受動膜は低域通過フィルタ。
problems: [p.sp.signals.0003, p.sp.signals.0004]
papers: []
simulations: [sim.lif]
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/sp/test_signals.py::test_rc_impulse_and_step_response
    - checks/sp/test_signals.py::test_bibo_stability_geometric
    - checks/sp/test_signals.py::test_rc_frequency_response
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/sp-ch01.md）。
authoring:
  by: ai-assisted
---

## 受動膜をシステムとして見る

数理神経科学 2 章で扱った受動膜（漏れのある RC 回路）は、入力電流 $I(t)$ を膜電位 $V(t)$ に写すシステムである。静止膜電位からのずれを $V$ とすると

$$
\tau \frac{dV}{dt} = -V + R\, I(t)
$$

に従う。$\tau$ は膜時定数、$R$ は入力抵抗である。この式は線形で、係数が時刻によらないので、このシステムは LTI である。したがって、インパルス応答さえ求めれば、どんな入力電流への応答も畳み込みで計算できる。

## インパルス応答とステップ応答

連続時間のインパルス $\delta(t)$ は、「幅が 0 で、面積が 1 の極めて短いパルス」の極限として考える。電流で言えば、一瞬で電荷を注入する入力である。

:::derivation[受動膜のインパルス応答]
$t = 0$ に電流 $\delta(t)$ を入れると、その瞬間に膜電位は $R/\tau$ だけ跳ぶ（式を $t = 0$ の前後で積分すると $\tau\,\Delta V = R$）。その後は入力がないので、時定数 $\tau$ で減衰する。

$$
h(t) = \frac{R}{\tau}\, e^{-t/\tau}\, u(t)
$$
:::

一定の電流 $I$ を $t = 0$ から流し続けたとき（ステップ入力）の応答は、2 項の例と同じ計算で

$$
V(t) = \int_0^t \frac{R}{\tau}\, e^{-s/\tau}\, I\, ds = R I \left(1 - e^{-t/\tau}\right)
$$

となる。これが元の微分方程式を満たすことも、代入すれば確かめられる。

:::example[数値で]
$\tau = 10$ ms、$R = 10$ MΩ、$I = 0.1$ nA とすると、最終値は $RI = 1$ mV。10 ms（$= \tau$）の時点で $1 - e^{-1} \approx 0.632$ mV、つまり最終値の 63.2 % に達する。
:::

インパルス応答はステップ応答の時間微分であり、ステップ応答はインパルス応答の積分である。実験では、短いパルスより一定の電流を流すほうが簡単なので、ステップ応答を測ってから時定数を読み取ることが多い。

## 因果性と安定性

インパルス応答から、システムの 2 つの基本的な性質がすぐに読み取れる。

:::definition[因果性]
出力が、その時刻までの入力だけで決まるとき、システムは**因果的**であるという。LTI システムでは、$t < 0$（$n < 0$）で $h = 0$ であることと同じである。
:::

実時間で動くシステム（膜、アンプ、BCI の復号器）は因果的でなければならない。一方、記録が終わってから計算機で処理するときは、未来の値も使える。たとえば中心をそろえた移動平均 $\tfrac13(x[n-1] + x[n] + x[n+1])$ は因果的でないが、オフライン解析ではよく使う。

:::definition[BIBO 安定性]
有界な入力に対して、出力が常に有界であるとき、システムは **BIBO 安定**（bounded-input bounded-output）であるという。LTI システムでは

$$
\sum_n |h[n]| < \infty
$$

と同じである（連続時間では $\int |h(t)|\, dt < \infty$）。
:::

:::example[指数関数のインパルス応答]
$h[n] = a^n\, u[n]$ を考える。

- $|a| < 1$ なら $\sum_n |h[n]| = 1/(1 - |a|)$ で有限。$a = 0.5$ で 2、$a = \pm 0.9$ で 10。安定。
- $|a| \ge 1$ なら和が発散し、不安定。$a = 1$ では、一定の入力を入れると出力が際限なく増える（積分器）。

受動膜のインパルス応答 $(R/\tau)e^{-t/\tau}$ の積分は $R$ で、有限なので安定である。
:::

## 正弦波を入れると

LTI システムには、もう 1 つ重要な性質がある。複素指数関数 $e^{i\omega t}$ を入れると、**同じ周波数の複素指数関数に定数を掛けたもの**が出てくる。

:::derivation[複素指数関数は固有関数]
$x(t) = e^{i\omega t}$ を畳み込みに入れると

$$
y(t) = \int h(s)\, e^{i\omega (t - s)}\, ds = \left(\int h(s)\, e^{-i\omega s}\, ds\right) e^{i\omega t} = H(\omega)\, e^{i\omega t}
$$

となる。$H(\omega)$ は $t$ によらない複素数で、**周波数応答**と呼ばれる。
:::

$|H(\omega)|$ は振幅が何倍になるか、$\arg H(\omega)$ は位相がどれだけずれるかを表す。実数の正弦波 $\cos\omega t$ を入れても、振幅が $|H|$ 倍、位相が $\arg H$ だけずれた同じ周波数の正弦波が出てくる。

受動膜（$R = 1$ とする）では、$V = H e^{i\omega t}$ を微分方程式に代入して

$$
H(\omega) = \frac{1}{1 + i\omega\tau}
$$

を得る。

:::example[τ = 10 ms の受動膜の周波数応答]
| 周波数 | 1 Hz | 10 Hz | 15.9 Hz | 50 Hz | 100 Hz |
| --- | --- | --- | --- | --- | --- |
| $\lvert H \rvert$ | 0.998 | 0.847 | 0.707 | 0.303 | 0.157 |
| 位相 | −3.6° | −32.1° | −45° | −72.3° | −81.0° |

$\omega\tau = 1$、つまり $f = 1/(2\pi\tau) \approx 15.9$ Hz で、振幅は $1/\sqrt 2 \approx 0.707$ 倍、位相は −45° になる。この周波数を**遮断周波数**という。
:::

低い周波数はほとんどそのまま通り、高い周波数ほど弱められて遅れる。受動膜は**低域通過フィルタ**として働いている。速く揺れる入力電流は、膜電位にはなまって伝わる。

この見方は、2 章のフーリエ解析につながる。どんな信号も正弦波の重ね合わせで書けるなら、LTI システムの働きは「各周波数の成分を $H(\omega)$ 倍すること」に尽きる。畳み込み（時間領域）と周波数応答の掛け算（周波数領域）は、同じことの 2 つの表し方なのである。
