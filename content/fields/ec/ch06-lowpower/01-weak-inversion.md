---
id: ec.lowpower.01
title: 弱反転領域
field: ec
level: gr
estimated_minutes: 45
objectives:
  - 反転係数で、弱反転から強反転までの動作点を連続的に表せる
  - g_m/I_D が反転係数とともにどう変わるかを、EKV モデルの補間式で計算できる
  - 神経信号の回路では、電流が速さではなく雑音で決まることを説明できる
prerequisites: [ec.amplifier-thermal-noise]
teaches: [ec.weak-inversion-design]
references:
  - ref: ref.ekv-1995
  - ref: ref.razavi-cmos
resume: |
  - 反転係数 IC：電流を、弱反転と強反転の境目の電流で割ったもの。IC ≪ 1 が弱反転、IC ≫ 1 が強反転。
  - EKV の補間式 $g_m/I_D = \frac{1}{nU_T}\cdot\frac{2}{1 + \sqrt{1 + 4\,\mathrm{IC}}}$：IC = 0.01・0.1・1・10・100 で 25.5・23.6・15.9・6.97・2.45 V⁻¹。
  - 速さ（帯域）は g_m/C で決まる。1 pF を 10 kHz で動かすのに要る電流は弱反転で 2.4 nA。神経信号の回路では、電流は速さではなく雑音で決まる。
problems: [p.ec.lowpower.0001]
papers:
  - doi: "10.1007/BF01239381"
    citation: "Enz CC, Krummenacher F, Vittoz EA. An analytical MOS transistor model valid in all regions of operation and dedicated to low-voltage and low-current applications. Analog Integrated Circuits and Signal Processing 8: 83–114 (1995)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ec/test_lowpower.py::test_inversion_coefficient
    - checks/ec/test_lowpower.py::test_interpolation_limits
    - checks/ec/test_lowpower.py::test_speed_needs_little_current
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ec-ch06.md）。
authoring:
  by: ai-assisted
---

## 弱反転と強反転をつなぐ

1 章 2 項で、MOSFET の電流は、強反転では 2 乗則、弱反転では指数関数になることを見た。実際の設計では、その中間（**中間反転**）も使うので、両者をなめらかにつなぐ表し方が便利である。

**反転係数** IC は、ドレイン電流を、そのトランジスタの寸法で決まる「弱反転と強反転の境目の電流」（特性電流）で割ったものである。

- IC ≪ 1（たとえば 0.1 以下）：弱反転
- IC ≈ 1：中間反転
- IC ≫ 1（たとえば 10 以上）：強反転

同じ電流でも、トランジスタの幅 $W$ を大きくすれば特性電流が増え、IC は小さく（弱反転寄りに）なる。

## g_m/I_D と反転係数

EKV モデル（Enz、Krummenacher、Vittoz、1995）の補間式では、

:::definition[g_m/I_D の補間式]
$$
\frac{g_m}{I_D} = \frac{1}{nU_T}\cdot\frac{2}{1 + \sqrt{1 + 4\,\mathrm{IC}}}
$$

IC → 0 で $1/(nU_T)$（弱反転の上限）、IC → ∞ で $1/(nU_T\sqrt{\mathrm{IC}})$ に近づく（強反転の 2 乗則に対応）。
:::

:::example[反転係数と g_m/I_D（n = 1.5、300 K）]
| IC | 0.01 | 0.1 | 1 | 10 | 100 |
| --- | --- | --- | --- | --- | --- |
| $g_m/I_D$（V⁻¹） | 25.5 | 23.6 | 15.9 | 6.97 | 2.45 |
| 上限に対する比 | 0.99 | 0.92 | 0.62 | 0.27 | 0.095 |
:::

IC を 0.1 程度まで下げれば、上限の 9 割以上の $g_m/I_D$ が得られる。それ以上下げても $g_m$ はほとんど増えず、トランジスタが大きくなる（寄生容量が増える）だけである。

## 速さと電流

増幅器の帯域は、おおよそ $g_m/C$（$C$ は負荷の容量）で決まる。弱反転では $g_m$ が電流に比例するので、帯域も電流に比例する。

:::example[10 kHz に必要な電流]
負荷 1 pF で帯域 10 kHz を得るには、$g_m = 2\pi \times 10\ \text{kHz} \times 1\ \text{pF} = 62.8$ nS。弱反転なら $I = g_m nU_T = 2.4$ nA。
:::

一方、5 章で見たように、2 µV 程度の入力換算雑音には数 µA の電流が要る。神経信号の増幅器では、**必要な電流は速さではなく雑音で決まり**、速さの点では電流に大きな余裕がある。そのため、

- 入力のトランジスタは、電流あたりの $g_m$（つまり雑音の低さ）が最大になる弱反転（IC ≲ 0.1）で使う
- 雑音に効かない部分（負荷、後段）は、電流をできるだけ絞る

という設計方針になる。高速の通信回路などでは逆に、速さのために強反転を使い、電力を払う。

デジタル回路（2 章 1 項）でも、電源電圧をしきい値付近やそれ以下まで下げて弱反転で動かすと、1 回の演算あたりのエネルギーを大きく下げられることが知られている（ただし速さは大きく落ち、漏れ電流の割合が増えるので、エネルギーが最小になる電圧がある、未検証（文献））。神経信号の処理は遅くてよいので、この方法と相性がよい。
