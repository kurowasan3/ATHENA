---
id: sp.timeseries.03
title: Granger 因果
field: sp
level: gr
estimated_minutes: 50
objectives:
  - Granger 因果を「過去の値による予測の改善」として定義し、F 検定で評価できる
  - 共通の入力や瞬時の混合によって、結合がなくても Granger 因果が有意になる例を説明できる
  - Granger 因果の結果を、物理的な因果と区別して解釈できる
prerequisites: [sp.ar-model]
teaches: [sp.granger]
references:
  - ref: ref.granger-1969
  - ref: ref.nolte-2004
  - ref: ref.cohen-2014
resume: |
  - x が y を Granger の意味で「引き起こす」：y 自身の過去に x の過去を加えると、y の予測誤差が減る。2 つの AR モデルの残差を F 検定で比べる。
  - 真の結合 x → y（係数 0.4）：x → y は F = 499、y → x は F = 0.56（p = 0.57）。
  - 共通の源が x に 1 ステップ、y に 3 ステップ遅れて届く：直接の結合がないのに x → y は F = 1490、y → x も F = 15。
  - 独立な 2 源の瞬時の混合（体積伝導）：x → y が F = 261、y → x が F = 13 と両方向とも有意。
problems: []
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/sp/test_timeseries.py::test_granger_true_direction
    - checks/sp/test_timeseries.py::test_granger_common_driver
    - checks/sp/test_timeseries.py::test_granger_instantaneous_mixing
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/sp-ch08.md）。
authoring:
  by: ai-assisted
---

## 向きのある関係を知りたい

2 項のコヒーレンスは、2 つの信号の関係の強さを測るが、関係の**向き**（どちらがどちらに影響しているか）は測らない。位相の差は手がかりになるが、周期的な信号では「90° 進んでいる」と「270° 遅れている」を区別できない。

向きを測る代表的な方法が、Granger（1969）にさかのぼる **Granger 因果**である。

## 予測の改善としての因果

:::definition[Granger 因果]
$y$ の未来を予測するとき、$y$ 自身の過去に加えて $x$ の過去も使うと予測が**よくなる**なら、「$x$ は $y$ を Granger の意味で引き起こす」という。
:::

具体的には、1 項の AR モデルを 2 つ立てる。

- **制限モデル**：$y_t = \sum_{k=1}^{p} b_k\, y_{t-k} + e_t$
- **完全モデル**：$y_t = \sum_{k=1}^{p} b_k\, y_{t-k} + \sum_{k=1}^{p} c_k\, x_{t-k} + e'_t$

完全モデルの残差の分散が、制限モデルより有意に小さければ、$x \to y$ の Granger 因果があるとする。有意性は、2 つのモデルの残差平方和を比べる F 検定で判断できる。

この定義の要点は「時間の向き」を使っていることである。原因は結果より先に起きるはずなので、$x$ の**過去**が $y$ の**未来**について、$y$ 自身の過去にない情報をもっていれば、$x$ から $y$ への影響があると考える。

## 正しく働く例

$$
\begin{aligned}
x_t &= 0.5\, x_{t-1} + e^x_t \\
y_t &= 0.5\, y_{t-1} + 0.4\, x_{t-1} + e^y_t
\end{aligned}
$$

という系（$x$ から $y$ への結合だけがある）から 5000 点を作り、次数 2 で検定した。

| 向き | F | p 値 |
| --- | --- | --- |
| $x \to y$ | 499 | $< 10^{-190}$ |
| $y \to x$ | 0.56 | 0.57 |

真の向きだけが検出された。

## 誤る例 1：共通の入力

$x$ と $y$ のあいだに直接の結合はなく、第 3 の源 $z$（AR(1)）が、$x$ には 1 ステップ、$y$ には 3 ステップ遅れて届くとする（それぞれ独立な雑音を加える）。

| 向き | F |
| --- | --- |
| $x \to y$ | 1490 |
| $y \to x$ | 15.0（p ≈ 3 × 10⁻⁷） |

$x$ の過去には、2 ステップ後に $y$ に現れる $z$ の情報が含まれているので、$x$ は $y$ の予測に役立つ。Granger 因果は「$x$ が $y$ を予測するのに役立つ」ことを正しく検出しているが、それは**物理的に $x$ が $y$ に影響している**ことを意味しない。逆向きにも小さいながら有意な値が出ていることにも注意する。$z$ が雑音に埋もれた形で観測されているため、$y$ の過去も $z$ の推定に少し役立つからだと考えられる。

$z$ も記録できていれば、$z$ を含めた多変量のモデルで条件づけることで、この見かけの因果を除ける。しかし、記録していない源の影響は除けない。

## 誤る例 2：瞬時の混合

互いに独立な 2 つの源（AR(2) の律動と AR(1)）を、体積伝導のように瞬時に混ぜ、独立な雑音を加えた 2 チャネルを作る。源のあいだには何の関係もない。

| 向き | F |
| --- | --- |
| $x \to y$ | 261 |
| $y \to x$ | 13.0 |

**両方向に有意な Granger 因果が現れる**。$x$ は源 1 を多く含み、$y$ にも源 1 が混ざっている。$y$ に含まれる源 1 は雑音で一部隠れているので、$x$ の過去（源 1 をよりきれいに含む）が $y$ の予測を助ける。逆向きも同様である。

Granger（1969）自身、見かけの瞬時の因果は、記録の遅さや、考慮する変数が足りないことから生じうると論じている。脳波・脳磁図のセンサーのデータに Granger 因果をそのまま当てはめると、この種の見かけの因果が生じやすい。源の推定をしてから解析する、2 項の虚部のような瞬時の混合に強い指標と組み合わせる、などの対策がとられる。

## 解釈の注意

Granger 因果は、統計的な予測の関係であって、物理的な因果の証明ではない。結果を解釈するときは、少なくとも次を確かめる。

- **共通の入力**：記録していない第 3 の源で説明できないか。
- **混合**：体積伝導や参照電極（5 章 3 項）による瞬時の混合はないか。
- **雑音の違い**：2 つの信号の SNR が大きく違うと、SNR の高い方から低い方への見かけの因果が出やすい（例 2 の仕組み）。
- **定常性とモデル**：AR モデルの次数、データの定常性は妥当か。

物理的な因果を示すには、一方を刺激したり抑えたりして他方の変化を見る、介入の実験が最も直接的である。Granger 因果は、そうした実験の仮説を立てる道具として使うのが安全である。

:::implementation[Granger 因果の F 検定]
```python
import numpy as np
from scipy import stats

def lagged(v, p):
    return np.column_stack([v[p - k - 1:len(v) - k - 1] for k in range(p)])

def granger(x, y, p=2):
    """x → y の Granger 因果の F 値と p 値。"""
    Y = y[p:]
    Xr = np.column_stack([np.ones(len(Y)), lagged(y, p)])   # y の過去だけ
    Xf = np.column_stack([Xr, lagged(x, p)])                # x の過去も加える
    rss = lambda X: np.sum((Y - X @ np.linalg.lstsq(X, Y, rcond=None)[0]) ** 2)
    F = ((rss(Xr) - rss(Xf)) / p) / (rss(Xf) / (len(Y) - Xf.shape[1]))
    return F, stats.f.sf(F, p, len(Y) - Xf.shape[1])

rng = np.random.default_rng(0)
n = 5000
x, y = np.zeros(n), np.zeros(n)
ex, ey = rng.normal(size=n), rng.normal(size=n)
for t in range(1, n):
    x[t] = 0.5 * x[t - 1] + ex[t]
    y[t] = 0.5 * y[t - 1] + 0.4 * x[t - 1] + ey[t]
print("x → y:", granger(x, y))
print("y → x:", granger(y, x))
```
:::
