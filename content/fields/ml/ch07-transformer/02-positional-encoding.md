---
id: ml.transformer.02
title: 位置符号化
field: ml
level: gr
estimated_minutes: 40
objectives:
  - 正弦波の位置符号化の式を書き、各成分の周波数の意味を説明できる
  - 位置のずれが各周波数の回転になることを示し、内積がずれだけに依存することを導ける
  - 学習する位置埋め込みや相対位置表現との違いを説明できる
prerequisites: [ml.attention, sp.fourier-series]
teaches: [ml.positional-encoding]
references:
  - ref: ref.vaswani-2017
  - ref: ref.goodfellow-dl
resume: |
  - 正弦波の位置符号化：$\mathrm{PE}_{t,2i} = \sin(\omega_i t)$、$\mathrm{PE}_{t,2i+1} = \cos(\omega_i t)$、$\omega_i = 10000^{-2i/d}$。入力に足す。
  - 位置を k ずらすことは、各周波数の (sin, cos) の組を角度 $\omega_i k$ 回転させることに等しい。
  - 内積 $\mathrm{PE}(t)\cdot\mathrm{PE}(t+k) = \sum_i \cos(\omega_i k)$ は t によらない。d = 64 では k = 0・1・5・30・100 で 32・30.9・23.5・17.1・17.9（近いうちは単調に下がるが、遠くでは単調でない）。
problems: [p.ml.transformer.0004]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ml/test_transformer.py::test_sinusoidal_pe_relative_shift_is_rotation
    - checks/ml/test_transformer.py::test_pe_similarity_decreases_with_offset
    - checks/ml/test_transformer.py::test_pe_slowest_period
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ml-ch07.md）。
authoring:
  by: ai-assisted
---

## 位置を入力に書き込む

1 項で見たとおり、自己注意だけでは系列の順序を区別できない。そこで、各時刻の入力ベクトルに、**その時刻を表すベクトル**を足しておく。これを**位置符号化**という。

## 正弦波の位置符号化

Transformer の原論文では、いろいろな周波数の正弦波を並べたものを使った。

:::definition[正弦波の位置符号化]
次元 $d$ の位置符号化の、時刻 $t$ での成分は

$$
\mathrm{PE}_{t,\,2i} = \sin(\omega_i t)
$$

$$
\mathrm{PE}_{t,\,2i+1} = \cos(\omega_i t)
$$

$$
\omega_i = 10000^{-2i/d}
$$

$i = 0, 1, \ldots, d/2 - 1$。
:::

$i = 0$ の成分は周期 $2\pi \approx 6.3$ 時刻で速く回り、$i$ が大きくなるにつれて周波数は幾何級数的に下がって、最も遅い成分の周期は $2\pi \times 10000^{(d-2)/d}$ 時刻（$d = 64$ で約 47000、$d$ が大きいと $2\pi \times 10000$ に近づく）になる。時計の秒針・分針・時針のように、速い成分が細かい位置を、遅い成分が大まかな位置を表す。2 進数の各桁がそれぞれ違う周期で 0 と 1 を繰り返すのを、なめらかにしたものと見ることもできる。

## ずれは回転

この符号化のよい性質は、**位置のずれが線形な変換で表せる**ことである。

:::derivation[ずれと回転]
1 つの周波数 $\omega$ の組 $(\sin\omega t, \cos\omega t)$ を $k$ だけずらすと、加法定理から

$$
\begin{pmatrix} \sin\omega(t+k) \\ \cos\omega(t+k) \end{pmatrix}
= \begin{pmatrix} \cos\omega k & \sin\omega k \\ -\sin\omega k & \cos\omega k \end{pmatrix}
\begin{pmatrix} \sin\omega t \\ \cos\omega t \end{pmatrix}
$$

右辺の行列は角度 $\omega k$ の回転で、$t$ によらない。
:::

したがって、ずれ $k$ は $t$ によらない線形変換（各周波数の回転の組）で表せる。注意の内積の中で、ネットワークが「$k$ だけ前の時刻を見る」ような問い合わせを学習しやすくなると期待される。

さらに、2 つの位置の符号化の内積は

$$
\mathrm{PE}(t) \cdot \mathrm{PE}(t+k) = \sum_i \cos(\omega_i k)
$$

となり、**ずれ $k$ だけで決まる**。これは信号処理 8 章の（定常過程の）自己相関が時間差だけで決まるのと同じ構造である。

:::example[内積とずれ（d = 64）]
| ずれ $k$ | 0 | 1 | 5 | 30 | 100 |
| --- | --- | --- | --- | --- | --- |
| 内積 | 32.0 | 30.9 | 23.5 | 17.1 | 17.9 |

いろいろな $t$ で計算しても、内積は $\sum_i \cos(\omega_i k)$ と一致した。
:::

近い位置ほど内積は大きく、ずれが小さいうちは単調に下がる。しかし遠くでは単調でなく（$k = 30$ より $k = 100$ の方がわずかに大きい）、内積だけで距離を正確に読み取れるわけではない。

## 他の方式

- **学習する位置埋め込み**：位置ごとのベクトルを自由なパラメータとして学習する。柔軟だが、学習で見た長さより長い系列には使えない。
- **相対位置表現**：注意の内積に、時刻の差 $i - j$ に応じた項を直接加える。「どれだけ離れているか」を明示的に扱える。

正弦波の符号化は、パラメータがなく、どんな長さにも定義できるのが利点である。ただし、学習で見た長さより長い系列で、実際にうまく働くとは限らない。

神経信号では、サンプリング周波数が高く系列が長くなりやすい。そこで、5 章の 1 次元 CNN で時間方向を間引いてから Transformer に入れる、という組み合わせがよく使われる。このとき位置符号化は、間引いた後の時刻に対して与える。
