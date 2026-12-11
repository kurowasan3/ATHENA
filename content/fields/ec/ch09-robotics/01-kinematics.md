---
id: ec.robotics.01
title: 順運動学と逆運動学
field: ec
level: gr
estimated_minutes: 45
objectives:
  - 2 リンクの平面の腕の順運動学（関節角 → 手先の位置）を書ける
  - 逆運動学（手先の位置 → 関節角）を解き、解が 2 つあることを説明できる
  - ヤコビ行列で速度を変換し、特異姿勢で関節速度が発散することを計算で示せる
prerequisites: [math.linear-algebra, ec.state-space-control]
teaches: [ec.kinematics]
references:
  - ref: ref.siciliano-robotics
  - ref: ref.collinger-2013
resume: |
  - 順運動学：$x = l_1\cos q_1 + l_2\cos(q_1 + q_2)$、$y = l_1\sin q_1 + l_2\sin(q_1 + q_2)$。
  - 逆運動学：余弦定理で $q_2$、次に $q_1$。肘を上げる解と下げる解の 2 つ。0.30 m・0.25 m の腕で (0.40, 0.20) なら (−5.46°, 71.54°) と (58.59°, −71.54°)。
  - ヤコビ行列 $J$ で $\dot{\mathbf x} = J\dot{\mathbf q}$。$\det J = l_1l_2\sin q_2$ で、腕が伸びきる（q₂ = 0）と特異。手先 1 m/s に要る関節速度は q₂ = 90°・10°・1° で 3.0・42.6・440 rad/s。
problems: [p.ec.robotics.0001, p.ec.robotics.0002]
papers:
  - doi: "10.1016/S0140-6736(12)61816-9"
    citation: "Collinger JL, et al. High-performance neuroprosthetic control by an individual with tetraplegia. The Lancet 381: 557–564 (2013)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ec/test_robotics.py::test_inverse_kinematics_two_solutions
    - checks/ec/test_robotics.py::test_jacobian_determinant
    - checks/ec/test_robotics.py::test_singularity_blows_up_joint_speed
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ec-ch09.md）。
authoring:
  by: ai-assisted
---

## BCI からロボットへ

皮質内 BCI で、四肢麻痺のある人が 7 自由度のロボットアームを操作して物をつかむ臨床研究が報告されている（Collinger ら、2013）。デコーダ（ml 11 章）が出力するのは多くの場合「手先をどちらへどれだけの速さで動かしたいか」で、それを各関節のモーターへの指令に変えるのがロボティクスの役割である。この章では、最も簡単な 2 リンクの平面の腕で、その基本を扱う。

## 順運動学

肩の関節角 $q_1$、肘の関節角 $q_2$、上腕の長さ $l_1$、前腕の長さ $l_2$ の腕の手先の位置は

:::definition[2 リンクの腕の順運動学]
$$
x = l_1\cos q_1 + l_2\cos(q_1 + q_2)
$$

$$
y = l_1\sin q_1 + l_2\sin(q_1 + q_2)
$$
:::

関節角から手先の位置を求めることを**順運動学**という。手先が届く範囲は、$|l_1 - l_2|$ から $l_1 + l_2$ の円環（0.30 m・0.25 m の腕なら半径 0.05〜0.55 m）である。

## 逆運動学

逆に、手先の位置から関節角を求めるのが**逆運動学**である。2 リンクでは解析的に解ける。

:::derivation[2 リンクの逆運動学]
原点から手先までの距離 $r = \sqrt{x^2 + y^2}$ について、余弦定理から

$$
\cos q_2 = \frac{x^2 + y^2 - l_1^2 - l_2^2}{2l_1l_2}
$$

$\sin q_2 = \pm\sqrt{1 - \cos^2 q_2}$ の符号で、肘を上げる解と下げる解の 2 つが得られる。次に

$$
q_1 = \operatorname{atan2}(y, x) - \operatorname{atan2}(l_2\sin q_2,\ l_1 + l_2\cos q_2)
$$
:::

:::example[2 つの解]
0.30 m・0.25 m の腕で手先を (0.40, 0.20) m に置く関節角は

- $(q_1, q_2) = (-5.46°, 71.54°)$
- $(q_1, q_2) = (58.59°, -71.54°)$

どちらも順運動学で (0.40, 0.20) に戻る。
:::

関節が多い腕（7 自由度など）では、同じ手先の位置と向きを実現する関節角が無数にあり（冗長性）、障害物の回避や関節の可動範囲などの追加の条件で選ぶ。

## ヤコビ行列と特異姿勢

BCI のデコーダが手先の**速度**を出すなら、それを関節の速度に変換する必要がある。順運動学を時間で微分すると

$$
\dot{\mathbf x} = J(\mathbf q)\,\dot{\mathbf q}
$$

$J$ は**ヤコビ行列**（各関節角の変化が手先をどう動かすか）である。関節速度は $\dot{\mathbf q} = J^{-1}\dot{\mathbf x}$ で求まる。2 リンクの腕では

$$
\det J = l_1 l_2 \sin q_2
$$

で、$q_2 = 0$（腕が伸びきる）や $q_2 = 180°$（折りたたむ）で 0 になる。このような姿勢を**特異姿勢**という。

:::example[特異姿勢に近づくと]
$q_1 = 0.3$ rad で、手先を $x$ 方向に 1 m/s で動かすのに要る関節速度の大きさ：

| $q_2$ | 90° | 10° | 1° |
| --- | --- | --- | --- |
| 関節速度 | 3.0 rad/s | 42.6 rad/s | 440 rad/s |
| $J$ の条件数 | 2.46 | 27.8 | 279 |
:::

腕が伸びきると、腕の向きに沿った方向には手先を動かせなくなり、その方向に近い速度を求めると関節速度が発散する。実際の制御では、特異姿勢の近くでは $J$ の逆行列の代わりに正則化した逆（減衰付き最小二乗、ml 1 章のリッジと同じ考え）を使い、関節速度を制限する。デコーダの雑音の多い速度の指令を、そのまま特異姿勢の近くで関節に渡すと、腕が急に動いて危険になりうる。
