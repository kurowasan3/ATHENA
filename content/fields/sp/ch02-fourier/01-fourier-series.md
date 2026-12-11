---
id: sp.fourier.01
title: フーリエ級数
field: sp
level: ub
estimated_minutes: 50
objectives:
  - 周期信号を正弦波の和で表すフーリエ級数の係数を、積分で求められる
  - パワーが各周波数成分に分配されること（Parseval の等式）を説明できる
  - 不連続な信号で現れる Gibbs 現象を説明できる
prerequisites: [sp.impulse-response]
teaches: [sp.fourier-series]
references:
  - ref: ref.mit-6003-2011
  - ref: ref.smith-dspguide
resume: |
  - 周期 $T_0$ の信号は $x(t) = \sum_k c_k e^{2\pi i k t/T_0}$、$c_k = \frac{1}{T_0}\int_0^{T_0} x(t) e^{-2\pi i k t/T_0} dt$。
  - 振幅 ±1 の方形波：$x = \sum_{k\,\text{奇数}} \frac{4}{\pi k}\sin(2\pi k t/T_0)$。
  - Parseval：平均パワー = 各成分のパワーの和。方形波では基本波だけで 81.1 %。
  - Gibbs 現象：部分和の山は項数を増やしても約 1.179（飛びの約 9 %）の行き過ぎが残る。
problems: [p.sp.fourier.0001]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/sp/test_fourier.py::test_square_wave_coefficients
    - checks/sp/test_fourier.py::test_parseval_and_first_harmonic
    - checks/sp/test_fourier.py::test_gibbs_overshoot
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/sp-ch02.md）。
authoring:
  by: ai-assisted
---

## 1 章からのつながり

1 章 3 項で、LTI システムに複素指数関数 $e^{i\omega t}$ を入れると、$H(\omega)$ 倍されて出てくることを見た。もし任意の信号を複素指数関数（正弦波）の重ね合わせとして書ければ、LTI システムの出力は、各成分を $H(\omega)$ 倍して足し直すだけで求められる。

この「正弦波への分解」がフーリエ解析である。この項では、まず周期的な信号から始める。

## フーリエ級数

:::definition[フーリエ級数]
周期 $T_0$ の信号 $x(t)$ は、基本周波数 $f_0 = 1/T_0$ の整数倍の複素指数関数の和で表せる。

$$
x(t) = \sum_{k=-\infty}^{\infty} c_k\, e^{2\pi i k f_0 t}
$$

係数は

$$
c_k = \frac{1}{T_0} \int_0^{T_0} x(t)\, e^{-2\pi i k f_0 t}\, dt
$$

で求められる。
:::

係数の式は、異なる $k$ の複素指数関数どうしが 1 周期で**直交する**（積の積分が 0 になる）ことから出てくる。$x(t)$ に $e^{-2\pi i k f_0 t}$ を掛けて 1 周期積分すると、$k$ 番目の成分だけが残る。

$x(t)$ が実数なら $c_{-k} = \overline{c_k}$ で、正と負の $k$ を組にすると、実数の正弦波と余弦波の和で書ける。

$$
\begin{aligned}
x(t) = a_0 + \sum_{k=1}^{\infty} \big(&a_k \cos 2\pi k f_0 t \\
&+ b_k \sin 2\pi k f_0 t\big)
\end{aligned}
$$

$k f_0$ の成分を **$k$ 次の高調波**（$k = 1$ は基本波）と呼ぶ。

## 例：方形波

周期 $T_0$ の 1 周期の前半で $+1$、後半で $-1$ をとる方形波を考える。奇関数なので余弦の項はなく、正弦の係数は

$$
b_k = \begin{cases} \dfrac{4}{\pi k} & (k \text{ が奇数}) \\[2mm] 0 & (k \text{ が偶数}) \end{cases}
$$

となる。

$$
\begin{aligned}
x(t) = \frac{4}{\pi}\Big(&\sin 2\pi f_0 t + \frac13 \sin 6\pi f_0 t \\
&+ \frac15 \sin 10\pi f_0 t + \cdots\Big)
\end{aligned}
$$

角ばった方形波が、なめらかな正弦波を無限に足し合わせて作られる。高調波の振幅は $1/k$ でしか減らないので、急な変化（角）を作るには高い周波数の成分がたくさん必要になる。

## パワーの分配

:::established[Parseval の等式（フーリエ級数）]
$$
\frac{1}{T_0}\int_0^{T_0} |x(t)|^2\, dt = \sum_{k=-\infty}^{\infty} |c_k|^2
$$
:::

左辺は信号の平均パワー、右辺は各周波数成分のパワーの和である。フーリエ級数は、パワーを周波数ごとに分配する。この見方が、3 章のパワースペクトルにつながる。

方形波では、平均パワーは 1（$x^2 = 1$）である。$k$ 次の正弦波（振幅 $b_k$）の平均パワーは $b_k^2/2$ なので

$$
\sum_{k\,\text{奇数}} \frac{1}{2}\left(\frac{4}{\pi k}\right)^2 = 1
$$

となり、確かに一致する。基本波だけで $\frac12(4/\pi)^2 \approx 0.811$、つまりパワーの 81.1 % を占めている。

## Gibbs 現象

方形波の級数を有限個の項で打ち切った部分和を描くと、不連続な点（飛び）の近くで、方形波の高さ 1 を超える「行き過ぎ」が現れる。項数を増やせば正確になりそうだが、そうはならない。

:::example[部分和の最大値]
| 打ち切り | 9 次まで | 49 次まで | 199 次まで | 極限 |
| --- | --- | --- | --- | --- |
| 最大値 | 1.182 | 1.1791 | 1.1790 | 1.17898 |
:::

項数を増やすと、行き過ぎの山は飛びの点に近づいて細くなるが、高さは約 1.179 に近づくだけで、1 には近づかない。飛びの大きさ（−1 から +1 で 2）の約 9 % の行き過ぎが、どこまでも残る。これを **Gibbs 現象**という。極限の値は $\frac{2}{\pi}\mathrm{Si}(\pi) \approx 1.17898$（$\mathrm{Si}$ は正弦積分）で与えられる。

これは数学の細かい話にとどまらない。信号処理では、ある周波数より上を急に切り捨てる処理（理想的な低域通過フィルタ）が、まさに「級数を打ち切る」ことにあたる。急な変化をもつ信号（スパイク、電極のアーチファクト）をそうしたフィルタに通すと、波打った「リンギング」が現れる。4 章のフィルタ設計で、急な遮断を避ける理由の 1 つである。

:::implementation[部分和を計算する]
```python
import numpy as np

t = np.linspace(0, 1, 20001)          # 1 周期（T0 = 1）
target = np.where(t < 0.5, 1.0, -1.0)

for K in [1, 9, 49, 199]:
    s = sum(4 / (np.pi * k) * np.sin(2 * np.pi * k * t) for k in range(1, K + 1, 2))
    rms = np.sqrt(np.mean((s - target) ** 2))
    print(f"{K:4d} 次まで: 最大値 {s.max():.4f}, 二乗平均誤差 {rms:.4f}")
```
:::

最大値（行き過ぎ）は減らないが、二乗平均の誤差は項数とともに減っていく。フーリエ級数は「各点で」ではなく「二乗平均の意味で」元の信号に収束する。
