---
id: sp.fourier.02
title: フーリエ変換と畳み込み定理
field: sp
level: ub
estimated_minutes: 55
objectives:
  - 周期をもたない信号のフーリエ変換を定義し、ガウス関数・矩形の変換を求められる
  - 時間の幅と周波数の幅が反比例することを、具体例で説明できる
  - 畳み込み定理を使って、LTI システムの働きを周波数領域で説明できる
prerequisites: [sp.fourier-series]
teaches: [sp.fourier-transform]
references:
  - ref: ref.mit-6003-2011
  - ref: ref.smith-dspguide
resume: |
  - $X(f) = \int x(t)\, e^{-2\pi i f t}\, dt$、逆変換 $x(t) = \int X(f)\, e^{2\pi i f t}\, df$。
  - ガウス関数 → ガウス関数。$\sigma_f = 1/(2\pi\sigma_t)$：$\sigma_t = 10$ ms で 15.9 Hz。
  - 幅 $T$ の矩形 → $\sin(\pi f T)/(\pi f)$。最初の零点は $\pm 1/T$（100 ms で 10 Hz）。
  - 畳み込み定理：$x * h \leftrightarrow X(f)\,H(f)$。LTI システムは周波数ごとの掛け算。
  - 受動膜（τ = 10 ms）の $|H|^2$：15.9 Hz で 0.5（−3 dB）、50 Hz で 0.092。
problems: [p.sp.fourier.0003]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/sp/test_fourier.py::test_gaussian_transform_and_width_product
    - checks/sp/test_fourier.py::test_rect_transform_zeros
    - checks/sp/test_fourier.py::test_convolution_theorem_discrete
    - checks/sp/test_fourier.py::test_rc_power_spectrum_lorentzian
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/sp-ch02.md）。
authoring:
  by: ai-assisted
---

## 周期をもたない信号

神経信号の多くは周期的ではない。1 発の活動電位、刺激に対する誘発応答、ゆっくり変わる脳波。こうした信号にもフーリエ解析を使うには、周期 $T_0$ を無限に長くした極限を考える。

フーリエ級数の周波数は $f_0 = 1/T_0$ 刻みの離散的な値だった。$T_0 \to \infty$ でその刻みが 0 になり、和が積分に変わる。

:::definition[フーリエ変換]
$$
X(f) = \int_{-\infty}^{\infty} x(t)\, e^{-2\pi i f t}\, dt
$$

逆変換は

$$
x(t) = \int_{-\infty}^{\infty} X(f)\, e^{2\pi i f t}\, df
$$

である。
:::

$X(f)$ は、周波数 $f$ の成分がどれだけの大きさ（$|X|$）と位相（$\arg X$）で含まれているかを表す。ここでは周波数を Hz（$f$）で書く流儀をとった。角周波数 $\omega = 2\pi f$ で書く流儀もあり、その場合は係数 $2\pi$ の置き場所が変わる。教科書を読むときは、どちらの流儀かを最初に確かめるとよい。

## 2 つの基本的な例

### ガウス関数

$$
x(t) = e^{-t^2/(2\sigma_t^2)}
$$

のフーリエ変換は、やはりガウス関数になる。角周波数で書くと $\sigma_t \sqrt{2\pi}\, e^{-\sigma_t^2 \omega^2/2}$ で、周波数方向の幅は $\sigma_\omega = 1/\sigma_t$、Hz で書けば

$$
\sigma_f = \frac{1}{2\pi \sigma_t}
$$

である。

| 時間の幅 $\sigma_t$ | 10 ms | 100 ms |
| --- | --- | --- |
| 周波数の幅 $\sigma_f$ | 15.9 Hz | 1.59 Hz |

時間的に短い信号ほど、周波数方向に広がる。時間の幅と周波数の幅の積は一定で、両方を同時に狭くすることはできない。この関係は 6 章の時間周波数解析で「不確定性」として再び現れる。

### 矩形

幅 $T$ の矩形（$|t| < T/2$ で 1）のフーリエ変換は

$$
X(f) = \frac{\sin(\pi f T)}{\pi f} = T\, \mathrm{sinc}(fT)
$$

である（$\mathrm{sinc}(u) = \sin(\pi u)/(\pi u)$）。$f = \pm 1/T, \pm 2/T, \ldots$ で 0 になり、そのあいだに振動しながら減衰する「すそ」が続く。

| 矩形の幅 $T$ | 100 ms | 1 s |
| --- | --- | --- |
| 最初の零点 | ±10 Hz | ±1 Hz |

信号を長さ $T$ だけ切り出して解析することは、信号に幅 $T$ の矩形を掛けることにあたる。3 章で見るように、このすそが、スペクトル推定で「漏れ」として問題になる。

## 畳み込み定理

フーリエ変換の最も重要な性質は、畳み込みを掛け算に変えることである。

:::established[畳み込み定理]
$$
x * h \quad \longleftrightarrow \quad X(f)\, H(f)
$$

時間領域の畳み込みは、周波数領域の掛け算になる。逆に、時間領域の掛け算は周波数領域の畳み込みになる。
:::

1 章で見た「LTI システムの出力 = 入力とインパルス応答の畳み込み」は、周波数領域では

$$
Y(f) = H(f)\, X(f)
$$

となる。ここで $H(f)$（インパルス応答のフーリエ変換）は、1 章 3 項の周波数応答そのものである。LTI システムの働きは、**各周波数の成分を $H(f)$ 倍すること**に尽きる。

離散の信号でも同じことが成り立つ（3 章の DFT）。長さ 50 と 20 のランダムな数列を、DFT の積から逆変換して作った結果は、直接の畳み込みと一致する（両方をゼロで長さ 69 まで延ばしておく必要がある。理由は 3 章で扱う）。

## 受動膜のパワースペクトル

1 章 3 項の受動膜（$\tau = 10$ ms）の周波数応答 $H(f) = 1/(1 + 2\pi i f \tau)$ から、パワーの通しやすさ

$$
|H(f)|^2 = \frac{1}{1 + (2\pi f \tau)^2}
$$

を計算する。この形をローレンツ型という。

| 周波数 | 15.9 Hz | 50 Hz | 100 Hz |
| --- | --- | --- | --- |
| $\lvert H \rvert^2$ | 0.5 | 0.092 | 0.025 |

遮断周波数ではパワーが半分になる。デシベルで表すと $10\log_{10} 0.5 \approx -3$ dB なので、遮断周波数は「−3 dB の周波数」とも呼ばれる。

もし受動膜に、あらゆる周波数を等しく含む入力（白色雑音の電流）が入ると、膜電位のパワースペクトルはこのローレンツ型の形になる。記録された信号のスペクトルの形から、それを作ったシステムの性質を推し量る。この考え方は、8 章の時系列解析の土台になる。
