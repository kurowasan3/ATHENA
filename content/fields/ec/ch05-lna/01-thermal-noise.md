---
id: ec.lna.01
title: 増幅器の熱雑音
field: ec
level: gr
estimated_minutes: 45
objectives:
  - 増幅器の雑音を入力換算で表し、どのトランジスタが寄与するかを説明できる
  - 差動対と能動負荷の雑音の寄与を計算できる
  - 雑音効率係数（NEF）で、雑音と消費電流の効率を比べられる
prerequisites: [ec.noise-physics, ec.amplifier-basics]
teaches: [ec.amplifier-thermal-noise]
references:
  - ref: ref.steyaert-sansen-1987
  - ref: ref.razavi-cmos
  - ref: ref.harrison-2003
resume: |
  - 入力換算雑音：出力の雑音を利得で割り、入力に加わった雑音とみなす。初段の雑音が支配的になる。
  - 差動対はトランジスタ 2 個で、雑音電力は 1 個の 2 倍。能動負荷の雑音も g_m,負荷/g_m,入力 の割合で加わる（同じ g_m なら計 4 倍）→ 負荷の g_m を小さく。
  - NEF = v_rms √(2I/(πU_T·4kT·BW))：理想的なバイポーラトランジスタ 1 個で 1。2 µV・10 kHz・8 µA で 2.18。
problems: [p.ec.lna.0001]
papers:
  - doi: "10.1109/JSSC.1987.1052869"
    citation: "Steyaert MSJ, Sansen WMC. A micropower low-noise monolithic instrumentation amplifier for medical purposes. IEEE Journal of Solid-State Circuits 22: 1163–1168 (1987)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ec/test_lna.py::test_differential_pair_noise
    - checks/ec/test_lna.py::test_nef
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ec-ch05.md）。
authoring:
  by: ai-assisted
---

## どこから雑音が来るか

神経信号の増幅器（神経工学 4 章）では、入力換算の雑音を数 µV 以下に抑えることが求められる。1 章 3 項の雑音の物理と、3 章の増幅回路を組み合わせて、増幅器の雑音を設計する。

増幅器の中のすべてのトランジスタと抵抗が雑音を出すが、それらを**入力換算**（出力の雑音を利得で割り、入力に加わったとみなした値）でまとめると、比べやすい。多段の増幅器では、2 段目以降の雑音は初段の利得で割られるので、**初段の雑音が支配的**になる。したがって低雑音の設計は、主に初段の設計である。

## 差動対と能動負荷

神経信号の増幅器の初段は、同相雑音を除くために差動対（3 章 1 項）にすることが多い。

- 差動対は、2 つの入力のそれぞれにトランジスタが 1 個ずつあり、どちらの雑音も出力に現れる。入力換算の雑音電力は、1 個のトランジスタの**2 倍**（電圧で $\sqrt 2$ 倍）
- 差動対の負荷に使う電流源のトランジスタ（能動負荷）も雑音を出す。その入力換算の寄与は、負荷の $g_m$ と入力の $g_m$ の比 $g_{m,\text{負荷}}/g_{m,\text{入力}}$ に比例する

負荷の $g_m$ が入力と同じなら、雑音電力は 1 個のトランジスタの $2 \times (1 + 1) = 4$ 倍（電圧で 2 倍）になる。低雑音の設計では、

- 入力のトランジスタの $g_m$ を大きくする（弱反転で $g_m/I$ を最大にする、1 章 2 項）
- 負荷のトランジスタの $g_m$ を小さくする（強反転で $V_{ov}$ を大きくする）

ことで、雑音を入力のトランジスタの分に近づける。

## 雑音効率係数

雑音を下げるには電流を増やせばよい（神経工学 4 章 1 項：雑音電力は電流に反比例）。しかし電流を増やせば電力も増える。異なる増幅器を公平に比べるために、**雑音効率係数**（NEF）が使われる（Steyaert と Sansen、1987）。

:::definition[雑音効率係数]
$$
\text{NEF} = v_{rms}\sqrt{\frac{2I_{tot}}{\pi\, U_T \cdot 4kT \cdot \text{BW}}}
$$

$v_{rms}$ は入力換算雑音、$I_{tot}$ は増幅器の総電流、BW は帯域。理想的なバイポーラトランジスタ 1 個（ショット雑音だけ）で NEF = 1 になるように定義されている。
:::

:::example[NEF の計算]
入力換算雑音 2 µV rms、帯域 10 kHz、総電流 8 µA なら、300 K で NEF = 2.18。
:::

差動対だけでも雑音電力が 2 倍、総電流も入力のトランジスタの電流より多いので、NEF を 1 に近づけるのは難しい。差動の構成をとりつつ NEF を下げるための回路の工夫（電流の再利用など）が、神経記録用の増幅器の研究の中心的な課題の 1 つになっている。NEF の値を比べるときは、帯域や温度の条件、1/f 雑音を含むかどうかがそろっているかに注意する。

熱雑音（白色）だけなら、ここまでの設計で決まる。しかし LFP や脳波のような低い周波数では、2 項の 1/f 雑音が支配的になる。
