---
id: ec.digital.01
title: 論理回路
field: ec
level: ub
estimated_minutes: 40
objectives:
  - ブール代数と基本的な論理ゲートを使って、任意の論理関数を表せる
  - NAND だけで任意の論理関数がつくれることを示せる
  - 加算器の構成と遅れ、CMOS の動的電力の式を説明できる
prerequisites: [ec.mosfet]
teaches: [ec.logic-circuits]
references:
  - ref: ref.harris-digital
resume: |
  - 論理ゲート（NOT・AND・OR・XOR など）は MOSFET のスイッチの組み合わせでつくる。NAND だけで NOT・AND・OR・XOR をつくれる（万能）。
  - 全加算器：和 a ⊕ b ⊕ c、桁上げ ab + c(a ⊕ b)。リプルキャリー加算器は桁上げが順に伝わり、1 段 0.1 ns なら 32 bit で 3.2 ns。
  - CMOS の動的電力 P = αCV²f：1 nF・100 MHz・α = 0.1 で、1.0 V なら 10 mW、0.5 V なら 2.5 mW。
problems: [p.ec.digital.0001, p.ec.digital.0004]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ec/test_digital.py::test_nand_is_universal
    - checks/ec/test_digital.py::test_full_adder_and_ripple_carry
    - checks/ec/test_digital.py::test_dynamic_power
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ec-ch02.md）。
authoring:
  by: ai-assisted
---

## 0 と 1 の回路

1 章の MOSFET は、ゲートの電圧でオン・オフする**スイッチ**として使うこともできる。電圧の高・低を 1・0 に対応させ、スイッチの組み合わせで論理演算をする回路が**デジタル回路**である。BCI では、ADC（4 章）の後の信号処理、デコーダの計算、通信の制御を、デジタル回路やマイコン（3 項）で行う。

## 論理ゲート

論理関数は**真理値表**（すべての入力の組に対する出力の表）で定義できる。基本的なゲートは

| a | b | NOT a | a AND b | a OR b | a XOR b | a NAND b |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| 0 | 1 | 1 | 0 | 1 | 1 | 1 |
| 1 | 0 | 0 | 0 | 1 | 1 | 1 |
| 1 | 1 | 0 | 1 | 1 | 0 | 0 |

である。CMOS では、n チャネルと p チャネルの MOSFET を相補的に組み合わせ、出力を電源か接地のどちらかに必ずつなぐ。たとえば NOT（インバータ）は 2 個、NAND は 4 個のトランジスタでできる。

### NAND は万能

NAND だけで、どんな論理関数でもつくれる。

- NOT a = a NAND a
- a AND b = NOT(a NAND b)
- a OR b = (NOT a) NAND (NOT b)（ド・モルガンの法則）
- a XOR b = (a NAND n) NAND (b NAND n)、ここで n = a NAND b

（真理値表のすべての行で確かめられる）。任意の論理関数は AND・OR・NOT で書ける（真理値表の 1 の行を OR でつなぐ）ので、NAND だけで十分である。同じことが NOR にも言える。

## 加算器

2 進数の足し算は、1 桁ごとに 3 つの入力（a、b、下の桁からの桁上げ c）から、和と上の桁への桁上げを出す**全加算器**でできる。

:::definition[全加算器]
$$
s = a \oplus b \oplus c, \qquad c_{out} = ab + c\,(a \oplus b)
$$

（$\oplus$ は XOR、$+$ は OR、並べた積は AND）。$2c_{out} + s = a + b + c$ が成り立つ。
:::

全加算器を桁の数だけ並べ、桁上げを下の桁から順に渡すと、多桁の加算器になる（**リプルキャリー加算器**）。8 bit の場合、すべての組で和が正しいことを確かめられる。ただし桁上げが最下位から最上位まで順に伝わるので、遅れは桁数に比例する。1 段の遅れが 0.1 ns なら、32 bit で 3.2 ns。速い加算器では、桁上げを先読みする回路を加えて、遅れを桁数の対数程度に減らす。

## 消費電力

CMOS のゲートは、出力が変わらない間は（ほぼ）電流が流れない。電力を使うのは、出力が 0 と 1 の間で切り替わり、つながっている配線や次のゲートの容量を充放電するときである。

:::definition[動的電力]
$$
P = \alpha\, C\, V^2 f
$$

$C$ は充放電される総容量、$V$ は電源電圧、$f$ はクロック周波数、$\alpha$ は 1 クロックあたりに実際に切り替わる割合（活性化率）。
:::

:::example[電源電圧を下げる効果]
総容量 1 nF、100 MHz、$\alpha = 0.1$ なら、1.0 V で 10 mW、0.5 V で 2.5 mW。
:::

電力は**電圧の 2 乗**に比例するので、電源電圧を下げるのが最も効く。ただし電圧を下げるとトランジスタが遅くなり、しきい値に近づくと 1 章 2 項の弱反転の領域に入る。埋植デバイスのデジタル回路では、必要な速さ（神経信号の処理には GHz は要らない）の範囲で電圧と周波数をできるだけ下げる。この考え方は 6 章で詳しく扱う。
