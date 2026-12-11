---
id: sp.signals.02
title: 畳み込み
field: sp
level: ub
estimated_minutes: 50
objectives:
  - LTI システムの出力が、入力とインパルス応答の畳み込みで書けることを導ける
  - 離散・連続の畳み込みを、定義に従って手で計算できる
  - 畳み込みの交換則・結合則・分配則と、その意味を説明できる
prerequisites: [sp.lti]
teaches: [sp.convolution]
references:
  - ref: ref.mit-6003-2011
  - ref: ref.smith-dspguide
resume: |
  - インパルス $\delta[n]$（$n = 0$ で 1、他は 0）への応答 $h[n]$ をインパルス応答という。
  - LTI なら $y[n] = \sum_k x[k]\, h[n - k] = (x * h)[n]$。連続時間では $y(t) = \int x(s)\, h(t - s)\, ds$。
  - 例：$[1, 2, 3, 4] * [1, 2, 1]/4 = [0.25, 1, 2, 3, 2.75, 1]$。長さ $N$ と $M$ の畳み込みは長さ $N + M - 1$。
  - 矩形 * 矩形 = 三角形。$e^{-t/\tau}u(t) * u(t) = \tau(1 - e^{-t/\tau})$。
  - 交換則・結合則・分配則：直列につないだ LTI システムは順番を入れ替えてよい。
problems: [p.sp.signals.0002]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/sp/test_signals.py::test_discrete_convolution_examples
    - checks/sp/test_signals.py::test_convolution_by_definition_matches_numpy
    - checks/sp/test_signals.py::test_lti_output_equals_convolution_with_impulse_response
    - checks/sp/test_signals.py::test_continuous_convolution_examples
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/sp-ch01.md）。
authoring:
  by: ai-assisted
---

## インパルスで信号を組み立てる

離散時間の**単位インパルス**を

$$
\delta[n] = \begin{cases} 1 & (n = 0) \\ 0 & (n \ne 0) \end{cases}
$$

と定義する。どんな信号 $x[n]$ も、各時刻のインパルスを、その時刻の値で重みづけて足し合わせたものとして書ける。

$$
x[n] = \sum_{k} x[k]\, \delta[n - k]
$$

右辺で $n = k$ の項だけが残るので、当たり前の式である。しかし、この「信号をインパルスの和に分解する」見方が、LTI システムを理解する鍵になる。

## インパルス応答と畳み込み

:::definition[インパルス応答]
システム $S$ に単位インパルス $\delta[n]$ を入れたときの出力 $h[n] = S\{\delta\}[n]$ を、**インパルス応答**という。
:::

:::derivation[LTI システムの出力は畳み込み]
$S$ が LTI だとする。

1. **時不変性**より、$\delta[n - k]$ への応答は $h[n - k]$。
2. **線形性**より、重みつきの和 $\sum_k x[k]\,\delta[n - k]$ への応答は、応答の重みつきの和。

したがって

$$
y[n] = S\Big\{\sum_k x[k]\,\delta[n - k]\Big\} = \sum_k x[k]\, h[n - k]
$$

となる。
:::

:::definition[畳み込み]
$$
(x * h)[n] = \sum_{k} x[k]\, h[n - k]
$$

を $x$ と $h$ の**畳み込み**という。連続時間では

$$
(x * h)(t) = \int_{-\infty}^{\infty} x(s)\, h(t - s)\, ds
$$

である。
:::

この結果の意味は大きい。LTI システムがどれほど複雑でも、**インパルス応答 $h$ さえ分かれば、どんな入力への応答も畳み込みで計算できる**。システムの性質は、$h$ という 1 つの関数にすべて詰まっている。

## 手で計算する

$y[n] = \sum_k x[k]\, h[n - k]$ は、「$h$ を左右反転して $n$ だけずらし、$x$ と重なったところの積を足す」と読める。

:::example[離散の畳み込み]
$x = [1, 2, 3, 4]$、$h = [1, 2, 1]/4$（重みつきの 3 点平均）とする（どちらも $n = 0$ から始まる）。

$$
\begin{aligned}
y[0] &= x[0]h[0] = 0.25 \\
y[1] &= x[0]h[1] + x[1]h[0] \\
&= 0.5 + 0.5 = 1 \\
y[2] &= x[0]h[2] + x[1]h[1] + x[2]h[0] \\
&= 0.25 + 1 + 0.75 = 2
\end{aligned}
$$

以下同様に $y[3] = 3$、$y[4] = 2.75$、$y[5] = 1$ となる。

結果は $[0.25, 1, 2, 3, 2.75, 1]$。長さ 4 と長さ 3 の畳み込みは、長さ $4 + 3 - 1 = 6$ になる。
:::

中央の $y[2]$、$y[3]$ では、$h$ 全体が $x$ に重なっていて、なめらかにした値（2、3）が出ている。両端では重なりが一部だけで、値が小さくなる。これは**端の効果**と呼ばれ、実際の信号処理でも、記録の最初と最後の処理に注意が必要な理由になる。

もう 1 つ、$[1, 1, 1] * [1, 1, 1] = [1, 2, 3, 2, 1]$ である。平らな箱どうしの畳み込みが、三角形になる。

### 連続時間の例

:::example[矩形どうし]
幅 1、高さ 1 の矩形（$0 \le t < 1$ で 1）どうしの畳み込みは

- $0 \le t \le 1$ では、重なりの長さは $t$
- $1 \le t \le 2$ では、重なりの長さは $2 - t$

で、$t = 1$ を頂点（高さ 1）とする三角形になる。上の離散の例と同じ形である。
:::

:::example[指数関数とステップ]
$h(t) = e^{-t/\tau}\, u(t)$（$u$ は $t \ge 0$ で 1 のステップ関数）に、ステップ入力 $x(t) = u(t)$ を畳み込むと、$t \ge 0$ で

$$
y(t) = \int_0^t e^{-s/\tau}\, ds = \tau\left(1 - e^{-t/\tau}\right)
$$

となる。数理神経科学 2 章で見た、受動膜にステップ電流を入れたときの膜電位の立ち上がりと同じ形である（3 項）。
:::

## 畳み込みの性質

:::established[畳み込みの代数的な性質]
- **交換則**：$x * h = h * x$
- **結合則**：$(x * h_1) * h_2 = x * (h_1 * h_2)$
- **分配則**：$x * (h_1 + h_2) = x * h_1 + x * h_2$
- **単位元**：$x * \delta = x$
:::

これらには、システムの言葉での意味がある。

- **結合則**：インパルス応答 $h_1$ と $h_2$ の LTI システムを直列につなぐと、全体はインパルス応答 $h_1 * h_2$ の 1 つの LTI システムになる。
- **交換則と結合則を合わせると**：直列につないだ LTI システムは、順番を入れ替えても結果が変わらない。
- **分配則**：並列につないで出力を足すと、インパルス応答を足した 1 つのシステムになる。

たとえば、記録装置のアンプのフィルタと、計算機で後からかけるフィルタは、どちらも LTI なら順番は関係ない。一方、スパイク検出のような非線形の処理が間にはさまると、順番を入れ替えることはできない。

:::implementation[畳み込みを定義どおりに計算する]
```python
import numpy as np

def convolve(x, h):
    """y[n] = Σ_k x[k] h[n − k] をそのまま計算する。"""
    y = np.zeros(len(x) + len(h) - 1)
    for n in range(len(y)):
        for k in range(len(x)):
            if 0 <= n - k < len(h):
                y[n] += x[k] * h[n - k]
    return y

x = np.array([1.0, 2.0, 3.0, 4.0])
h = np.array([1.0, 2.0, 1.0]) / 4
print(convolve(x, h))        # [0.25 1.   2.   3.   2.75 1.  ]
print(np.convolve(x, h))     # 同じ結果
```
:::

二重ループの計算量は、長さ $N$ と $M$ の畳み込みで $NM$ に比例する。長い信号と長いフィルタでは重くなるので、3 章で見る FFT を使った方法で計算することが多い。
