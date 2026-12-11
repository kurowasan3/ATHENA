---
id: sp.wavelet.02
title: 連続ウェーブレット変換
field: sp
level: ua
estimated_minutes: 50
objectives:
  - Morlet ウェーブレットを定義し、サイクル数から時間と周波数の幅を計算できる
  - ウェーブレット変換で、周波数ごとに分解能が変わることを説明できる
  - サイクル数の選び方と、記録の端の影響を説明できる
prerequisites: [sp.stft]
teaches: [sp.wavelet-transform]
references:
  - ref: ref.cohen-2014
resume: |
  - 複素 Morlet：$e^{2\pi i f t}\, e^{-t^2/(2\sigma_t^2)}$。$\sigma_t = n/(2\pi f)$、$\sigma_f = f/n$（$n$ はサイクル数）。
  - n = 7：10 Hz で 111.4 ms・1.43 Hz、40 Hz で 27.9 ms・5.71 Hz。高い周波数ほど時間が細かく、周波数が粗い。
  - インパルスの広がり（n = 7）：10 Hz で 78.8 ms、40 Hz で 19.7 ms。
  - 10 Hz と 12 Hz を分けるには n = 12 程度が必要（n = 7 では 1 つの山）。
  - 係数の絶対値の和で割ると、振幅 1 の正弦波のパワーは 0.25。
problems: [p.sp.wavelet.0001, p.sp.wavelet.0004]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/sp/test_timefreq.py::test_morlet_widths
    - checks/sp/test_timefreq.py::test_morlet_click_spread_scales_with_frequency
    - checks/sp/test_timefreq.py::test_morlet_frequency_resolution_needs_cycles
    - checks/sp/test_timefreq.py::test_morlet_amplitude_normalization
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/sp-ch06.md）。
authoring:
  by: ai-assisted
---

## 周波数ごとに窓の長さを変える

1 項の最後で、低い周波数には長い窓、高い周波数には短い窓が欲しいことを見た。**ウェーブレット変換**は、これを「どの周波数でも同じサイクル数の窓を使う」という形で実現する。

## Morlet ウェーブレット

神経信号の解析で最もよく使われるのが、複素 Morlet ウェーブレットである。

:::definition[複素 Morlet ウェーブレット]
周波数 $f$ の複素正弦波に、ガウス関数の包絡を掛けたもの。

$$
\psi_f(t) = e^{2\pi i f t}\, e^{-t^2/(2\sigma_t^2)}
$$

$$
\sigma_t = \frac{n}{2\pi f}
$$

$n$ を**サイクル数**と呼ぶ（包絡の幅の中に、おおよそ何周期の振動が入るかの目安）。
:::

信号 $x(t)$ と $\psi_f$ の畳み込みの絶対値の 2 乗が、時刻 $t$・周波数 $f$ でのパワーになる。これを周波数ごとに計算して並べたものが、ウェーブレットによる時間周波数の図である。

ガウス関数のフーリエ変換もガウス関数（2 章 2 項）なので、$\psi_f$ は周波数領域で $f$ を中心とする幅

$$
\sigma_f = \frac{1}{2\pi \sigma_t} = \frac{f}{n}
$$

のガウス関数になる。

:::example[Morlet の幅]
| サイクル数 $n$ | 周波数 | 時間の幅 $\sigma_t$ | 周波数の幅 $\sigma_f$ |
| --- | --- | --- | --- |
| 7 | 10 Hz | 111.4 ms | 1.43 Hz |
| 7 | 40 Hz | 27.9 ms | 5.71 Hz |
| 3 | 10 Hz | 47.7 ms | 3.33 Hz |
| 12 | 10 Hz | 191.0 ms | 0.83 Hz |
:::

$n$ を固定すると、高い周波数ほど時間の幅が狭く（時間が細かく）、周波数の幅が広く（周波数が粗く）なる。周波数の幅は周波数に比例するので、「相対的な」周波数の分解能（$\sigma_f/f = 1/n$）はどの周波数でも同じである。

## 時間の分解能が周波数で変わる

$t = 4$ s のインパルスを、$n = 7$ の Morlet で解析した。パワーの時間方向の広がり（標準偏差）は

- 10 Hz：78.8 ms
- 40 Hz：19.7 ms

で、周波数に反比例している（理論値 $\sigma_t/\sqrt 2$ と一致）。1 項の STFT では、窓の長さで決まる広がりが全周波数で共通だった。ウェーブレット変換では、高い周波数の短い出来事は鋭く、低い周波数のゆっくりした変化はなめらかに捉えられる。

## サイクル数の選び方

時間と周波数の兼ね合いは、ウェーブレット変換でも消えない。サイクル数 $n$ がそのつまみになる。

:::example[10 Hz と 12 Hz を分ける]
10 Hz と 12 Hz の和を Morlet で解析し、周波数ごとのパワーの山を探した。

| サイクル数 | 山の位置 |
| --- | --- |
| 7 | 11.35 Hz（1 つ） |
| 12 | 10.0 Hz と 11.95 Hz |
| 20 | 10.0 Hz と 12.0 Hz |
:::

$n = 7$ では、10 Hz での周波数の幅 1.43 Hz が、2 Hz の差に比べて大きすぎる。分けるには $n = 12$ 程度が要るが、そのとき時間の幅は約 190 ms に広がる。

実際の研究では、$n$ を 3〜10 程度に選ぶことが多い。また、低い周波数では少なく、高い周波数では多くなるように、$n$ を周波数とともに増やす方法もよく使われる。どちらにしても、選んだ $n$ と、それによる時間・周波数の幅を報告することが大切である。

## 正規化と端の影響

**正規化**：Morlet の係数の絶対値の和で割っておくと、振幅 $A$ の正弦波に対するパワーは $(A/2)^2$ になる（振幅 1 なら 0.25）。周波数によらず同じ大きさの正弦波が同じパワーになるので、異なる周波数のパワーを比べやすい。ただし、正規化の仕方はソフトウェアによって異なるので、絶対値を比べるときは注意が要る。

**端の影響**：記録の始まりと終わりの近くでは、ウェーブレットが記録の外にはみ出し、パワーが小さく出る。はみ出す範囲は時間の幅 $\sigma_t$ に比例するので、低い周波数ほど広い。10 Hz・$n = 7$ なら前後 0.3 s 程度（$3\sigma_t$）は信頼しにくい。解析したい区間の前後に余裕をもって記録を切り出すか、端の結果を除いて解釈する。

:::implementation[Morlet で時間周波数のパワーを計算する]
```python
import numpy as np

fs = 250
t = np.arange(0, 8, 1 / fs)
x = np.zeros_like(t)
burst = (t > 2) & (t < 4)
x[burst] = np.sin(2 * np.pi * 10 * t[burst])          # 2〜4 s の 10 Hz
x[1250:1275] += np.sin(2 * np.pi * 40 * t[1250:1275])  # 5 s 付近の短い 40 Hz

def morlet_power(x, f, n=7):
    st = n / (2 * np.pi * f)
    tw = np.arange(-4 * st, 4 * st + 1 / fs, 1 / fs)
    w = np.exp(2j * np.pi * f * tw) * np.exp(-tw**2 / (2 * st**2))
    w /= np.sum(np.abs(w))
    return np.abs(np.convolve(x, w, mode="same")) ** 2

for f in [10, 40]:
    p = morlet_power(x, f)
    print(f"{f} Hz: パワーが最大の時刻 {t[np.argmax(p)]:.2f} s")
```
:::
