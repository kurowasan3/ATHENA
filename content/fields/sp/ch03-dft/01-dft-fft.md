---
id: sp.dft.01
title: 離散フーリエ変換と FFT
field: sp
level: ua
estimated_minutes: 50
objectives:
  - DFT を定義し、各成分がどの周波数に対応するかを計算できる
  - 周波数の分解能が記録の長さで決まり、ゼロを詰めても上がらないことを説明できる
  - DFT の積が巡回畳み込みになることと、FFT が速い理由を説明できる
prerequisites: [sp.sampling]
teaches: [sp.dft-fft]
references:
  - ref: ref.smith-dspguide
  - ref: ref.oppenheim-schafer
  - ref: ref.cohen-2014
resume: |
  - $X[k] = \sum_{n=0}^{N-1} x[n]\, e^{-2\pi i k n/N}$。$k$ 番目の成分は周波数 $k f_s/N$。
  - 周波数の刻みは $f_s/N = 1/T$（$T$ は記録の長さ）。$f_s = 250$ Hz、2 s で 0.5 Hz。
  - ゼロを詰めると刻みは細かくなるが、分解能（近い 2 つの周波数を分ける力）は上がらない。10 Hz と 10.6 Hz は 1 s では誤った位置（9.625、10.938 Hz）に山が出て、2 s で正しく分かれる。
  - DFT の積の逆変換は巡回畳み込み。普通の畳み込みにはゼロを詰める。
  - FFT：$N^2$ の計算を $N\log_2 N$ 程度に。$N = 1024$ で約 100 分の 1。
problems: [p.sp.dft.0001, p.sp.dft.0002, p.sp.dft.0004]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/sp/test_dft.py::test_dft_definition_matches_fft
    - checks/sp/test_dft.py::test_bin_frequencies_and_resolution
    - checks/sp/test_dft.py::test_circular_convolution_wraps
    - checks/sp/test_dft.py::test_fft_operation_count
    - checks/sp/test_dft.py::test_zero_padding_does_not_resolve
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/sp-ch03.md）。
authoring:
  by: ai-assisted
---

## 計算機でフーリエ解析をする

2 章のフーリエ変換は、無限に続く連続時間の信号についての積分だった。実際に手元にあるのは、有限個の標本 $x[0], x[1], \ldots, x[N-1]$ である。これに対応するフーリエ解析が、**離散フーリエ変換**（DFT）である。

:::definition[離散フーリエ変換]
$$
X[k] = \sum_{n=0}^{N-1} x[n]\, e^{-2\pi i k n/N}
$$

（$k = 0, 1, \ldots, N - 1$）。

逆変換は

$$
x[n] = \frac{1}{N} \sum_{k=0}^{N-1} X[k]\, e^{2\pi i k n/N}
$$

である。
:::

DFT は、$N$ 個の数を $N$ 個の複素数に写す、行列の掛け算である。行列の成分 $e^{-2\pi i kn/N}$ を直接並べて掛けた結果は、numpy の `np.fft.fft` と一致する。

## どの成分がどの周波数か

標本化周波数を $f_s$ とすると、$k$ 番目の成分は周波数

$$
f_k = \frac{k f_s}{N}
$$

に対応する。$k > N/2$ の成分は負の周波数（$f_k - f_s$）にあたり、実数の信号では正の周波数の成分の複素共役になる。そのため、実数の信号では $k = 0$ から $N/2$ まで（0 からナイキスト周波数まで）を見れば十分である（numpy の `rfft`）。

周波数の刻みは

$$
\Delta f = \frac{f_s}{N} = \frac{1}{T}
$$

で、記録の長さ $T = N/f_s$ の逆数になる。

:::example[脳波の 2 秒間]
$f_s = 250$ Hz で 2 s（$N = 500$）記録すると、刻みは 0.5 Hz。10 Hz の正弦波は $k = 20$ の成分に現れる。
:::

## 分解能とゼロ詰め

信号の後ろにゼロを足して $N$ を大きくしてから DFT をとると（**ゼロ詰め**）、周波数の刻みは細かくなる。しかし、これで**分解能**、つまり近い 2 つの周波数を別々の山として見分ける力が上がるわけではない。

:::example[10 Hz と 10.6 Hz]
振幅の等しい 10 Hz と 10.6 Hz の正弦波（位相差 1 rad）を $f_s = 256$ Hz で記録し、16 倍の長さまでゼロを詰めて DFT をとる。

- **1 s の記録**：山は 9.625 Hz と 10.938 Hz に出る。どちらも本当の周波数ではない。
- **2 s の記録**：山は 10.0 Hz と 10.625 Hz に出て、正しく分かれる。
:::

1 s の記録では、2 つの周波数の差 0.6 Hz が $1/T = 1$ Hz より小さい。この場合、2 つの成分のスペクトルの山（幅 $1/T$ 程度）が重なり合い、位相によっては見かけ上 2 つの山に見えるが、その位置は本当の周波数とずれる。ゼロ詰めは、重なり合ったスペクトルを細かくなぞるだけで、重なりそのものは解消しない。

近い周波数を分けたければ、**記録を長くする**しかない。逆に、短い時間の変化を見たければ周波数の分解能は粗くなる。これは 2 章 2 項の「時間の幅と周波数の幅の反比例」と同じことで、6 章の時間周波数解析で中心的な問題になる。

## 巡回畳み込み

2 章の畳み込み定理は、DFT でも成り立つ。ただし、DFT は信号を周期 $N$ で繰り返すものとして扱うので、DFT の積の逆変換は**巡回畳み込み**（端が反対側に回り込む畳み込み）になる。

:::example[回り込み]
$x = [1, 2, 3, 4]$、$h = [1, 1]$ の普通の畳み込みは $[1, 3, 5, 7, 4]$（長さ 5）である。

長さ 4 のままの DFT の積から逆変換すると $[5, 3, 5, 7]$ になる。はみ出した最後の 4 が先頭に回り込んで、1 に足されている。
:::

普通の畳み込みを DFT で計算するには、両方の信号を長さ $N + M - 1$ 以上までゼロで延ばしておく必要がある。2 章 2 項で、DFT の積で畳み込みを計算するときにゼロを詰めたのはこのためである。

## FFT

DFT を定義どおりに計算すると、$N$ 個の成分それぞれに $N$ 回の掛け算が要るので、計算量は $N^2$ に比例する。

**高速フーリエ変換**（FFT）は、$N$ 点の DFT を、偶数番目と奇数番目の標本の $N/2$ 点の DFT 2 つに分け、それを再帰的に繰り返すことで、計算量を $N \log_2 N$ 程度に減らす。

| $N$ | $N^2$ | $N\log_2 N$ |
| --- | --- | --- |
| 1024 | 1,048,576 | 10,240 |

$N = 1024$ で約 100 分の 1、長い信号ほど差は大きくなる。FFT は DFT の近似ではなく、**同じ結果**をより速く計算する方法である。長い信号の畳み込み（フィルタ）も、FFT で周波数領域に移して掛け算するほうが速くなることが多い。

:::implementation[DFT を定義どおりに計算して FFT と比べる]
```python
import numpy as np

rng = np.random.default_rng(0)
N = 64
x = rng.normal(size=N)

n = np.arange(N)
F = np.exp(-2j * np.pi * np.outer(n, n) / N)   # DFT の行列
print(np.allclose(F @ x, np.fft.fft(x)))        # True

fs = 250
f = np.fft.rfftfreq(500, 1 / fs)                 # 2 秒ぶん
print("周波数の刻み:", f[1], "Hz")
```
:::
