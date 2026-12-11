---
id: ec.control.03
title: 状態空間法
field: ec
level: ua
estimated_minutes: 50
objectives:
  - 系を状態方程式で表し、可制御性を判定できる
  - 状態フィードバックで閉ループの極を望みの位置に置ける（極配置）
  - LQR で、状態の誤差と操作量の兼ね合いを最適にするゲインを求められる
prerequisites: [ec.transfer-function, math.linear-algebra]
teaches: [ec.state-space-control]
references:
  - ref: ref.astrom-murray
  - ref: ref.kalman-1960
resume: |
  - 状態方程式 $\dot{\mathbf x} = A\mathbf x + B\mathbf u$。可制御性行列 $[B, AB, \ldots]$ が満階数なら、任意の状態に動かせる。
  - 状態フィードバック $\mathbf u = -K\mathbf x$ で閉ループは $A - BK$。2 重積分器で極を −2 ± 2j に置くには K = [8, 4]。
  - LQR：$\int(\mathbf x^\top Q\mathbf x + \mathbf u^\top R\mathbf u)\,dt$ を最小にする K をリカッチ方程式から求める。2 重積分器、Q = I、R = 1 で K = [1, √3]、極 −0.866 ± 0.5j。
  - 状態が直接測れないときは、観測器（カルマンフィルタ）で推定し、その推定値でフィードバックする。
problems: [p.ec.control.0003]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ec/test_control.py::test_controllability
    - checks/ec/test_control.py::test_pole_placement
    - checks/ec/test_control.py::test_lqr_double_integrator
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ec-ch08.md）。
authoring:
  by: ai-assisted
---

## 状態で表す

伝達関数は入力と出力の関係だけを表すが、**状態空間法**では、系の内部の状態（位置と速度など）を変数としてもつ。

:::definition[状態方程式]
$$
\dot{\mathbf x} = A\mathbf x + B\mathbf u, \qquad \mathbf y = C\mathbf x
$$

$\mathbf x$ は状態、$\mathbf u$ は入力（操作量）、$\mathbf y$ は出力（測定値）。
:::

多入力・多出力の系も同じ形で扱え、行列の計算（線形代数）で設計できる。ml 9 章 1 項の状態空間モデル（離散時間）と同じ形である。

例として、質量 1 の物体に力 $u$ をかけたときの位置と速度（**2 重積分器**）は

$$
A = \begin{pmatrix} 0 & 1 \\ 0 & 0 \end{pmatrix}, \qquad B = \begin{pmatrix} 0 \\ 1 \end{pmatrix}
$$

## 可制御性

入力で、状態を任意の値に動かせるか（**可制御性**）は、

$$
\mathcal C = \begin{pmatrix} B & AB & A^2B & \cdots & A^{n-1}B \end{pmatrix}
$$

が満階数（階数 $n$）かどうかで判定できる。2 重積分器では $[B, AB]$ の階数は 2 で、可制御である。力で速度を変え、速度が位置を変えるので、両方を制御できる。

## 極配置

すべての状態を測れるなら、**状態フィードバック** $\mathbf u = -K\mathbf x$ をかけられる。閉ループは $\dot{\mathbf x} = (A - BK)\mathbf x$ で、その固有値（極）は $K$ で動かせる。可制御なら、**極を任意の位置に置ける**。

:::example[2 重積分器の極配置]
$K = [k_1, k_2]$ とすると、閉ループの特性多項式は $s^2 + k_2 s + k_1$。極を $-2 \pm 2j$（減衰比 0.71）に置くには、$(s + 2)^2 + 4 = s^2 + 4s + 8$ と比べて **$K = [8, 4]$**。
:::

$k_1$ は位置の誤差に、$k_2$ は速度にかかる利得で、2 項の PD 制御と同じ形になっている。

## LQR

極をどこに置くべきかは、設計者が決めなければならない。速くしたければ極を左に動かせばよいが、そのぶん大きな操作量（モーターのトルク、電力）が要る。**LQR**（線形 2 次レギュレータ）は、この兼ね合いを評価関数で表し、最適なゲインを求める。

:::definition[LQR]
$$
J = \int_0^\infty \left(\mathbf x^\top Q\,\mathbf x + \mathbf u^\top R\,\mathbf u\right)dt
$$

を最小にする状態フィードバックは $\mathbf u = -K\mathbf x$、$K = R^{-1}B^\top P$。$P$ は代数リカッチ方程式

$$
A^\top P + PA - PBR^{-1}B^\top P + Q = 0
$$

の正定値の解。
:::

:::example[2 重積分器の LQR]
$Q = I$、$R = 1$ でリカッチ方程式を解くと $K = [1, \sqrt 3]$、閉ループの極は $-0.866 \pm 0.5j$（減衰比 0.87）。
:::

$R$ を小さくする（操作量を安く見る）と、極は左に動いて速く強い制御になる。$Q$ の要素で、どの状態の誤差を重視するかを決められる。

## 観測器とカルマンフィルタ

実際には、すべての状態を直接測れるとは限らない（位置は測れても、速度は測れないなど）。そこで、測定値 $\mathbf y$ と入力 $\mathbf u$ から状態を推定する**観測器**をつくり、推定値でフィードバックする。雑音のある系で最適な観測器は、ml 9 章 1 項の**カルマンフィルタ**である。LQR とカルマンフィルタは、同じ形のリカッチ方程式で解ける双対な問題で、両者を組み合わせた制御（LQG）では、推定と制御を別々に設計してよい（**分離定理**）。

BCI の文脈では、mn 12 章・ml 11 章のカルマンフィルタのデコーダは、神経活動（測定値）から意図した運動（状態）を推定する観測器と見ることができる。推定した目標を、この章の制御器で義手に実行させれば、観測器と制御器を組み合わせた系になる。
