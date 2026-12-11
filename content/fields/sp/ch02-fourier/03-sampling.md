---
id: sp.fourier.03
title: 標本化定理とエイリアシング
field: sp
level: ub
estimated_minutes: 50
objectives:
  - 標本化定理を述べ、必要な標本化周波数を求められる
  - エイリアシングで現れる見かけの周波数を計算できる
  - アンチエイリアシングフィルタが必要な理由と、神経記録での標本化周波数の選び方を説明できる
prerequisites: [sp.fourier-transform]
teaches: [sp.sampling]
references:
  - ref: ref.mit-6003-2011
  - ref: ref.smith-dspguide
  - ref: ref.oppenheim-schafer
resume: |
  - 最高周波数が $f_\mathrm{max}$ の信号は、$f_s > 2 f_\mathrm{max}$ で標本化すれば、標本から完全に復元できる（$f_s/2$ をナイキスト周波数という）。
  - それより高い成分は、$|f - k f_s|$ の低い周波数に化ける（エイリアシング）。100 Hz 標本化で 60 Hz → 40 Hz。250 Hz で 300 Hz → 50 Hz。
  - 化けた成分は標本からは区別できない（60 Hz と 40 Hz の余弦波の標本は完全に一致）。標本化の前のアナログのフィルタで落とすしかない。
  - 復元は sinc 補間。2 s の記録で、端から離れた区間の誤差は約 0.006、端の近くでは約 0.20。
problems: [p.sp.fourier.0002, p.sp.fourier.0004]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/sp/test_fourier.py::test_alias_frequencies
    - checks/sp/test_fourier.py::test_aliased_samples_are_identical
    - checks/sp/test_fourier.py::test_sinc_reconstruction
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/sp-ch02.md）。
authoring:
  by: ai-assisted
---

## 連続から離散へ

電極の先の電圧は連続時間の信号だが、計算機に取り込むときは、一定の間隔 $T_s$ ごとの値 $x[n] = x(nT_s)$ だけを記録する。$f_s = 1/T_s$ を**標本化周波数**という。

標本と標本のあいだの値は捨てられる。それでも元の信号の情報が失われないのはどんな場合か。それに答えるのが標本化定理である。

## 標本化定理

:::established[標本化定理（Nyquist–Shannon）]
信号が $f_\mathrm{max}$ より高い周波数の成分を含まないとき、$f_s > 2 f_\mathrm{max}$ で標本化すれば、元の連続時間の信号を標本から完全に復元できる。復元は

$$
x(t) = \sum_n x[n]\, \mathrm{sinc}\big(f_s t - n\big)
$$

（sinc 補間）で与えられる。
:::

$f_s/2$ を**ナイキスト周波数**という。標本化で正しく表せるのは、ナイキスト周波数より低い成分だけである。

### なぜ 2 倍か

標本化は、連続の信号に間隔 $T_s$ のインパルスの列を掛けることにあたる。2 項の畳み込み定理より、周波数領域ではスペクトルがインパルス列のフーリエ変換（間隔 $f_s$ のインパルス列）と畳み込まれ、**元のスペクトルが $f_s$ おきに複製されて並ぶ**。

元のスペクトルが $-f_\mathrm{max}$ から $f_\mathrm{max}$ に収まっていれば、$f_s > 2f_\mathrm{max}$ のとき複製どうしは重ならず、低域通過フィルタで中央の 1 つを取り出せば元に戻る。sinc 補間は、その理想的な低域通過フィルタ（周波数領域の矩形 → 時間領域の sinc）を時間領域で書いたものである。

## エイリアシング

$f_s/2$ より高い成分があると、複製どうしが重なり、高い周波数の成分が低い周波数に化けて見える。これを**エイリアシング**という。

周波数 $f$ の成分は、$f_s$ の整数倍だけずらした中で最もナイキスト周波数の内側にくる

$$
f_\mathrm{alias} = |f - k f_s|
$$

に見える。ここで $k$ は $f/f_s$ に最も近い整数である。

:::example[化ける周波数]
**$f_s = 100$ Hz**（ナイキスト周波数 50 Hz）

| 元の周波数 | 10 Hz | 40 Hz | 60 Hz | 90 Hz | 110 Hz | 250 Hz |
| --- | --- | --- | --- | --- | --- | --- |
| 見かけの周波数 | 10 Hz | 40 Hz | 40 Hz | 10 Hz | 10 Hz | 50 Hz |

**$f_s = 250$ Hz**（ナイキスト周波数 125 Hz）では、300 Hz の成分が 50 Hz に化ける。西日本の電源ノイズ（60 Hz）は 60 Hz のまま見えるが、筋電などに含まれる 300 Hz の成分は、東日本の電源ノイズ（50 Hz）と区別がつかなくなる。
:::

化けた成分は、標本を見ても**本物と区別できない**。たとえば $f_s = 100$ Hz で、60 Hz の余弦波と 40 Hz の余弦波を標本化すると

$$
\begin{aligned}
\cos\left(2\pi \cdot 60 \cdot \tfrac{n}{100}\right)
&= \cos\left(2\pi n - 2\pi \cdot 40 \cdot \tfrac{n}{100}\right) \\
&= \cos\left(2\pi \cdot 40 \cdot \tfrac{n}{100}\right)
\end{aligned}
$$

で、標本はすべての $n$ で完全に一致する。標本化した後で計算機をどう工夫しても、2 つを分けることはできない。

### アンチエイリアシングフィルタ

したがって、エイリアシングは**標本化する前に**防ぐしかない。記録装置は、標本化の前に、ナイキスト周波数より高い成分を落とすアナログの低域通過フィルタ（**アンチエイリアシングフィルタ**）を通す。

実際のフィルタは、遮断周波数で急に 0 になるわけではない（4 章）。そのため、標本化周波数は、知りたい最高周波数の 2 倍ぎりぎりではなく、余裕をもって高く選ぶ。

:::example[神経記録での目安]
- **脳波（EEG）**：主に 100 Hz 程度までの成分を見る。標本化周波数は 250〜1000 Hz がよく使われる。
- **局所場電位（LFP）**：数百 Hz まで。1 kHz 前後。
- **細胞外のスパイク**：活動電位の波形は 1 ms 程度で、数 kHz までの成分を含む。波形を分類する（9 章）には 20〜30 kHz 程度で標本化することが多い。

これらは典型的な値で、装置や研究の目的によって異なる。
:::

## sinc 補間を試す

30 Hz の正弦波を $f_s = 100$ Hz で 2 s 間（200 点）標本化し、sinc 補間で 1 kHz の細かい格子に戻してみる。

- 記録の中央付近（端から 0.5 s 以上離れた区間）：最大誤差は約 0.006
- 記録の最初の 0.1 s：最大誤差は約 0.20

標本化定理は、標本が**無限に**続くことを前提にしている。実際の記録は有限なので、端の近くでは補間に必要な外側の標本がなく、誤差が大きくなる。sinc 関数は $1/t$ でしかゆっくり減衰しないので、端の影響は意外に内側まで及ぶ。

:::implementation[標本化と sinc 補間]
```python
import numpy as np

fs, f = 100.0, 30.0
n = np.arange(200)                         # 2 s ぶんの標本
xs = np.sin(2 * np.pi * f * n / fs)

t = np.linspace(0, 1.99, 1991)             # 1 kHz の格子
xr = np.array([np.sum(xs * np.sinc(fs * ti - n)) for ti in t])
err = np.abs(xr - np.sin(2 * np.pi * f * t))

print("中央の最大誤差:", err[(t > 0.5) & (t < 1.49)].max().round(4))
print("端の最大誤差:  ", err[t < 0.1].max().round(3))

# エイリアシング：60 Hz と 40 Hz は標本では区別できない
print(np.allclose(np.cos(2 * np.pi * 60 * n / fs), np.cos(2 * np.pi * 40 * n / fs)))
```
:::
