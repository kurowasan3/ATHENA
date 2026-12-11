---
id: sp.info.03
title: 通信路容量と BCI の情報伝達率
field: sp
level: ua
estimated_minutes: 45
objectives:
  - 通信路容量を、入力の分布について最大化した相互情報量として定義できる
  - Shannon–Hartley の式で、帯域と SNR から容量を計算できる
  - BCI の情報伝達率（Wolpaw の式）を計算し、その前提と限界を説明できる
prerequisites: [sp.mutual-information]
teaches: [sp.channel-capacity]
references:
  - ref: ref.cover-thomas
  - ref: ref.wolpaw-2002
resume: |
  - 容量 $C = \max_{p(x)} I(X;Y)$。2 値対称通信路では一様な入力で最大、$C = 1 - H_b(\varepsilon)$（ε = 0.1 で 0.531 bit/回）。
  - Shannon–Hartley：$C = B\log_2(1 + \mathrm{SNR})$ bit/s。100 Hz・SNR 15 で 400 bit/s。
  - Wolpaw の情報伝達率：$\log_2 N + P\log_2 P + (1-P)\log_2\frac{1-P}{N-1}$ bit/試行。4 択 90 % で 1.373、36 択 90 % で 4.188。4 択 90 %・4 s/試行で 20.6 bit/分。
  - 誤りが他の選択肢に一様に起きるという前提の下での値。
problems: [p.sp.info.0003, p.sp.info.0004]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/sp/test_info.py::test_bsc_capacity_at_uniform_input
    - checks/sp/test_info.py::test_shannon_hartley
    - checks/sp/test_info.py::test_wolpaw_itr
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/sp-ch07.md）。
authoring:
  by: ai-assisted
---

## 通信路容量

相互情報量 $I(X;Y)$ は、入力 $X$ の分布によって変わる。送り手は、入力の分布を自由に選べる。最もうまく選んだときの値が、通信路そのものの性能を表す。

:::definition[通信路容量]
$$
C = \max_{p(x)} I(X; Y)
$$
:::

Shannon の通信路符号化定理によれば、容量より低い速さでなら、符号をうまく作ることで、誤りの確率をいくらでも小さくして情報を送ることができる。容量より速くは送れない。容量は、雑音のある通信路の**原理的な上限**である。

:::example[2 値対称通信路の容量]
$\varepsilon = 0.1$ の 2 値対称通信路で、入力が 1 である確率 $p$ を動かして相互情報量を最大にすると、$p = 0.5$（一様）で最大となり、容量は 0.531 bit/回。2 項の値と同じである。
:::

## Shannon–Hartley の式

連続的な信号をガウス雑音のある通信路で送る場合、容量は帯域と SNR で決まる。

:::established[Shannon–Hartley の式]
帯域幅 $B$（Hz）、信号と雑音のパワーの比 SNR の通信路の容量（bit/s）は

$$
C = B \log_2(1 + \mathrm{SNR})
$$

である。
:::

1 回あたりの容量 $\tfrac12\log_2(1 + \mathrm{SNR})$（数理神経科学 11 章 3 項のガウス通信路）に、標本化定理（2 章）から 1 秒あたり $2B$ 回の独立な標本を送れることを掛けたものになっている。

| 帯域 | SNR | 容量 |
| --- | --- | --- |
| 100 Hz | 15 | 400 bit/s |
| 100 Hz | 1 | 100 bit/s |
| 30 Hz | 3 | 60 bit/s |

容量は帯域には比例するが、SNR には対数でしか増えない。

## BCI の情報伝達率

BCI（脳–コンピュータ・インターフェース）の性能を比べるには、課題の選択肢の数も正答率も違うシステムを、共通の物差しで測る必要がある。そのために広く使われているのが、Wolpaw らの総説（2002）などで用いられている次の情報伝達率（ITR）である。

:::definition[Wolpaw の情報伝達率]
$N$ 択の課題で、正答率が $P$ のとき、1 試行あたりの情報量を

$$
\begin{aligned}
B = \log_2 N &+ P\log_2 P \\
&+ (1 - P)\log_2\frac{1 - P}{N - 1}
\end{aligned}
$$

（単位は bit/試行）

とする。1 分あたりの試行数を掛ければ bit/分になる。
:::

これは、次の前提を置いた通信路の相互情報量にあたる。

- $N$ 個の選択肢を等確率で選ぶ。
- 正しく伝わる確率は $P$ で、誤りは残りの $N - 1$ 個に一様に起きる。

実際、この形の $N$ 択の通信路の相互情報量を数値で計算すると、式の値と一致する。2 択なら 2 値対称通信路そのもので、90 % の正答率で 0.531 bit/試行になる。

:::example[情報伝達率]
| 選択肢 | 正答率 | bit/試行 |
| --- | --- | --- |
| 2 | 90 % | 0.531 |
| 4 | 90 % | 1.373 |
| 4 | 70 % | 0.643 |
| 36 | 90 % | 4.188 |
| 2 | 50 % | 0 |

4 択・正答率 90 %・1 試行 4 s（1 分に 15 試行）なら、20.6 bit/分。
:::

Wolpaw らの総説（2002）は、当時の BCI の最大の情報伝達率を 10〜25 bit/分程度と述べている。

### 前提に注意する

ITR は便利だが、前提が崩れると実際の性能を正しく表さない。

- **誤りの偏り**：誤りが特定の選択肢に偏っていると、式の値は実際の相互情報量とずれる。
- **試行の時間**：1 試行の時間に、選択と選択のあいだの休止や、誤りを訂正する時間を含めるかどうかで、bit/分の値は大きく変わる。
- **使い勝手**：情報伝達率が高くても、疲れやすい、誤りの訂正が難しい、といった実用上の問題は測れない。

論文の ITR を比べるときは、どの時間を含めたか、誤りの分布がどうだったかを確かめる必要がある。
