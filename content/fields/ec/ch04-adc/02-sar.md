---
id: ec.adc.02
title: 逐次比較型 ADC
field: ec
level: ua
estimated_minutes: 45
objectives:
  - 逐次比較型 ADC の二分探索の手順と構成（比較器、DAC、論理）を説明できる
  - 容量 DAC の素子のばらつきが、微分非直線性（DNL）を生む仕組みを説明できる
  - ワルデンの性能指数で ADC のエネルギー効率を比べられる
prerequisites: [ec.quantization, ec.sequential-circuits]
teaches: [ec.sar-adc]
references:
  - ref: ref.walden-1999
  - ref: ref.razavi-cmos
resume: |
  - 逐次比較型：上の桁から 1 を仮に立て、DAC の出力と入力を比較して残すか戻すかを決める（二分探索）。N bit で N 回の比較。
  - 容量 DAC：2 進の重みのコンデンサで電圧をつくる。単位容量のばらつき σ = 0・0.5・2 % で、10 bit の DNL の最大は 0・0.060・0.239 LSB。
  - ワルデンの FOM P/(2^ENOB f_s)：ENOB 9.5、30 kS/s、1 µW で 46 fJ。中程度の速さ・分解能で効率がよく、神経記録に多く使われる。
problems: [p.ec.adc.0003]
papers:
  - doi: "10.1109/49.761034"
    citation: "Walden RH. Analog-to-digital converter survey and analysis. IEEE Journal on Selected Areas in Communications 17: 539–550 (1999)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ec/test_adc.py::test_sar_binary_search_ideal
    - checks/ec/test_adc.py::test_capacitor_mismatch_dnl
    - checks/ec/test_adc.py::test_dnl_peaks_at_major_transitions
    - checks/ec/test_adc.py::test_walden_fom
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ec-ch04.md）。
authoring:
  by: ai-assisted
---

## 二分探索で数を当てる

**逐次比較型**（SAR）ADC は、「入力は範囲の半分より上か下か」を 1 回ずつ比較して、上の桁から順に決めていく。

:::definition[逐次比較の手順]
入力 $v$（0〜1）を $N$ bit に変換する。符号 $c = 0$ から始めて、$b = N-1, \ldots, 0$ について

1. 仮に $c' = c + 2^b$ とする
2. DAC で $c'$ に対応する電圧 $c'/2^N$ をつくり、比較器で $v$ と比べる
3. $c'/2^N \le v$ なら $c \leftarrow c'$（その桁は 1）、そうでなければ $c$ のまま（0）
:::

$N$ 回の比較で $\lfloor v \cdot 2^N \rfloor$ が得られる（理想の 10 bit で、0〜1 の 1001 点すべてで確かめられる）。構成は、入力を保持する回路（サンプルホールド）、比較器 1 つ、DAC、手順を進める論理（2 章の順序回路）だけで、**比較器が 1 つで済み、大きな増幅器が要らない**ので、低消費電力で小さい。

## 容量 DAC

集積回路の SAR ADC では、DAC を**2 進の重みのコンデンサ**（$2^{N-1}C, 2^{N-2}C, \ldots, C$）でつくることが多い。各ビットに対応するコンデンサの下の端を基準電圧か接地につなぎかえると、上の端の電圧が重みに比例して変わる（電荷の再分配）。入力のサンプリングも同じコンデンサで行える。

### ばらつきと DNL

コンデンサは製造でわずかにばらつく。大きなコンデンサは小さな単位容量を何個も並べてつくるので、重み $w$ のコンデンサの相対的なばらつきは、単位容量のばらつき $\sigma$ の $1/\sqrt w$ 倍程度になる。

ばらつきがあると、段階の幅が不均一になる。理想の幅（1 LSB）からのずれを**微分非直線性**（DNL）という。大きなずれは、**上位の桁が切り替わる**遷移（たとえば 511 → 512 や 767 → 768）で起きやすい。この遷移では、大きなコンデンサと、それより小さなコンデンサ全部の和が入れ替わるからである（下の例でも、乱数を変えた 10 通りすべてで、最大のずれは 64 の倍数への遷移で起きた）。

:::example[容量のばらつきと DNL（10 bit）]
| 単位容量のばらつき σ | DNL の最大 | 単調か |
| --- | --- | --- |
| 0 | 0 LSB | はい |
| 0.5 % | 0.060 LSB | はい |
| 2 % | 0.239 LSB | はい |
:::

DNL が −1 LSB に達すると、その段階が消えて（符号の欠落）、変換が単調でなくなりうる。ビット数を増やすと、最上位のコンデンサと残りの和の比較がより厳しくなるので、高い分解能ではばらつきの補正（校正）が必要になる。

## エネルギー効率

ADC の効率は、**ワルデンの性能指数**

$$
\text{FOM} = \frac{P}{2^{\text{ENOB}} \cdot f_s}
$$

（1 変換ステップあたりのエネルギー）で比べることが多い（Walden、1999）。

:::example[性能指数]
ENOB 9.5、30 kS/s、消費電力 1 µW なら、$10^{-6}/(2^{9.5} \times 30 \times 10^3) = 46$ fJ/変換ステップ。
:::

SAR ADC は、10 bit 前後・kS/s〜数十 MS/s の範囲で特に効率がよく、神経記録のチップに広く使われている（この範囲の効率の比較は ADC の調査報告を参照、未検証（文献））。神経工学 4 章 3 項の時分割多重で 1 つの ADC を多チャネルで共有する構成とも相性がよい。
