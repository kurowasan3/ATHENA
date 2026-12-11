---
id: mn.reduced.01
title: 相平面とヌルクライン
field: mn
level: ua
estimated_minutes: 60
objectives:
  - 2 変数の微分方程式の解を、相平面の上の軌道として読み取れる
  - FitzHugh–Nagumo モデルのヌルクラインを描き、固定点を求められる
  - ヌルクラインで区切られた領域ごとに、流れの向きを判定できる
prerequisites: [mn.hh-model, math.nonlinear-ode]
teaches: [mn.phase-plane]
references:
  - ref: ref.izhikevich-2007
  - ref: ref.ermentrout-terman-2010
resume: |
  - 相平面：2 つの状態変数を軸にとった平面。解は平面上の軌道になる。
  - ヌルクライン：$dv/dt = 0$ や $dw/dt = 0$ となる点の集まり。2 つのヌルクラインの交点が固定点。
  - FitzHugh–Nagumo：$dv/dt = v - v^3/3 - w + I$、$dw/dt = \varepsilon(v + a - bw)$。$v$ ヌルクラインは 3 次関数、$w$ ヌルクラインは直線。
  - $a = 0.7$、$b = 0.8$、$\varepsilon = 0.08$、$I = 0$ の固定点は $(v, w) \approx (-1.199, -0.624)$。
problems: [p.mn.reduced.0001]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/mn/test_reduced.py::test_fhn_nullclines_and_unique_fixed_point
    - checks/mn/test_reduced.py::test_fhn_flow_directions
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/mn-ch05.md）。
authoring:
  by: ai-assisted
---

## 4 変数から 2 変数へ

HH モデルは $(V, m, h, n)$ の 4 変数で、解の様子を一度に図にするのは難しい。しかし 3 章で見たように、ゲート変数の時間スケールには大きな差がある。$m$ は $h$・$n$ より 1 桁以上速く、$h$ と $n$ は似た時間スケールで動く。この差を使うと、本質を保ったまま変数を 2 つに減らせる（3 項）。

2 変数なら、解を平面の上の曲線として描ける。これが**相平面**の方法で、活動電位・閾値・反復発火の始まり方を、図の形として理解できる。

:::definition[相平面と軌道]
2 変数の自律系

$$
\frac{dv}{dt} = f(v, w), \qquad \frac{dw}{dt} = g(v, w)
$$

で、$(v, w)$ を座標とする平面を**相平面**という。各点 $(v, w)$ には速度ベクトル $(f, g)$ が決まっていて、解はこの向きに沿って動く曲線（**軌道**）になる。右辺が時刻 $t$ を含まない（自律系の）とき、相平面の 1 点を通る軌道は 1 本だけで、軌道どうしは交わらない。
:::

## FitzHugh–Nagumo モデル

:::definition[FitzHugh–Nagumo モデル]
$$
\begin{aligned}
\frac{dv}{dt} &= v - \frac{v^3}{3} - w + I \\
\frac{dw}{dt} &= \varepsilon\,(v + a - b\,w)
\end{aligned}
$$

$v$ は膜電位に当たる速い変数、$w$ は K⁺ の活性化と Na⁺ の不活性化をまとめた遅い回復変数、$I$ は注入電流に当たる。$\varepsilon$ は小さな正の数で、$w$ が $v$ よりずっと遅いことを表す。ここでは $a = 0.7$、$b = 0.8$、$\varepsilon = 0.08$ を使う。変数と時間は無次元である。
:::

:::established
このモデルは、FitzHugh（1961）が HH モデルの振る舞いを保つ最も簡単な 2 変数の方程式として提案し、南雲ら（1962）が同じ方程式を電子回路で実現した。$v$ の 3 次の項が、脱分極が脱分極を呼ぶ Na⁺ 電流の正帰還を、$w$ がそれを遅れて打ち消す回復過程を、定性的に表している。数値を実験と比べるためのモデルではなく、仕組みを理解するためのモデルである。
:::

## ヌルクライン

:::definition[ヌルクライン]
$dv/dt = 0$ となる点の集まりを $v$ ヌルクライン、$dw/dt = 0$ となる点の集まりを $w$ ヌルクラインという。$v$ ヌルクラインを横切る軌道は、そこで $v$ 方向の速度が 0 なので、垂直（$w$ 方向）に横切る。$w$ ヌルクラインは水平に横切る。2 つのヌルクラインの交点では両方の速度が 0 なので、状態が時間変化しない**固定点**になる。
:::

FitzHugh–Nagumo モデルでは

$$
\begin{aligned}
v\ \text{ヌルクライン}&:\ w = v - \frac{v^3}{3} + I \\
w\ \text{ヌルクライン}&:\ w = \frac{v + a}{b}
\end{aligned}
$$

$v$ ヌルクラインは 3 次関数、$w$ ヌルクラインは直線である。

$v$ ヌルクラインは $v = \pm 1$ で極値をとる N 字形の曲線である。注入電流 $I$ は、この曲線を上下に平行移動させる。

:::derivation[固定点がつねに 1 つであること]
固定点では $v - v^3/3 + I = (v + a)/b$。3 次関数 $v - v^3/3$ の傾き $1 - v^2$ は最大でも 1 で、直線の傾き $1/b = 1.25$ はそれより大きい。よって

$$
h(v) = v - \frac{v^3}{3} - \frac{v + a}{b} + I
$$

の傾き $1 - v^2 - 1/b$ はつねに負で、$h$ は単調に減少する。$v \to \mp\infty$ で $h \to \pm\infty$ なので、$h(v) = 0$ の解（固定点）は $I$ によらずちょうど 1 つである。
:::

:::example[I = 0 の固定点]
$I = 0$ で $h(v) = 0$ を数値的に解くと $v^* \approx -1.1994$、$w^* = (v^* + a)/b \approx -0.6243$。固定点は $v$ ヌルクラインの左の枝（$v < -1$）、つまり N 字の左下の、傾きが負の部分にある。これが静止状態に当たる。
:::

## 流れの向き

ヌルクラインは相平面をいくつかの領域に分け、各領域の中では $dv/dt$ と $dw/dt$ の符号が変わらない。

- $v$ ヌルクラインより**上**（$w$ が大きい）では $dv/dt < 0$（左へ）、**下**では $dv/dt > 0$（右へ）。
- $w$ ヌルクラインより**右**（$v$ が大きい）では $dw/dt > 0$（上へ）、**左**では $dw/dt < 0$（下へ）。

$\varepsilon$ が小さいので、$v$ ヌルクラインから離れたところでは軌道はほぼ水平に速く動き、$v$ ヌルクラインの近くでは曲線に沿ってゆっくり動く。活動電位は「左の枝から右の枝へ速く跳び、右の枝をゆっくり上り、左の枝へ速く戻り、左の枝をゆっくり下る」軌道として描ける。速い跳びが立ち上がりと再分極に、遅い部分が活動電位の頂上付近と後過分極からの回復に当たる。

## 実装

:::implementation[FitzHugh–Nagumo モデルのヌルクラインと固定点]
```python
import numpy as np
from scipy.optimize import brentq

a, b, eps, I = 0.7, 0.8, 0.08, 0.0

def rhs(v, w):
    return v - v**3 / 3 - w + I, eps * (v + a - b * w)

# 固定点：2 つのヌルクラインの交点
v_star = brentq(lambda v: v - v**3 / 3 - (v + a) / b + I, -3, 3)
w_star = (v_star + a) / b
print(f"固定点 v* = {v_star:.4f}, w* = {w_star:.4f}")

# ヌルクラインの上下で dv/dt の符号が変わる
for dw in (+0.1, -0.1):
    v = 0.5
    print(f"v ヌルクラインから w を {dw:+.1f} ずらすと dv/dt = {rhs(v, v - v**3 / 3 + I + dw)[0]:+.2f}")
```
:::
