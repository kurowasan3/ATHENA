---
id: ml.nn.02
title: 誤差逆伝播
field: ml
level: ua
estimated_minutes: 50
objectives:
  - 連鎖律から誤差逆伝播の式を導ける
  - 誤差逆伝播で求めた勾配を数値微分で確かめられる
  - 順伝播と同程度の計算量で全パラメータの勾配が求まる理由を説明できる
prerequisites: [ml.mlp]
teaches: [ml.backprop]
references:
  - ref: ref.goodfellow-dl
  - ref: ref.rumelhart-1986
resume: |
  - 出力側から $\boldsymbol\delta^{(l)} = \partial L/\partial \mathbf z^{(l)}$ を $\boldsymbol\delta^{(l-1)} = \big(W^{(l)\top}\boldsymbol\delta^{(l)}\big) \odot \phi'(\mathbf z^{(l-1)})$ で逆向きに伝え、$\partial L/\partial W^{(l)} = \boldsymbol\delta^{(l)}\mathbf h^{(l-1)\top}$。
  - 交差エントロピー＋シグモイドでは出力の δ は $\sigma(z) - y$。tanh′ = 1 − tanh²。
  - 隠れ層 16・16 の MLP で、誤差逆伝播と中心差分の相対誤差は 10⁻⁹ 未満。
  - 勾配の計算量は順伝播の数倍で、パラメータ数によらない。
problems: [p.ml.nn.0002]
papers:
  - doi: "10.1038/323533a0"
    citation: "Rumelhart DE, Hinton GE, Williams RJ. Learning representations by back-propagating errors. Nature 323: 533–536 (1986)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ml/test_nn.py::test_backprop_matches_numerical_gradient
    - checks/ml/test_nn.py::test_chain_rule_tanh_derivative
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ml-ch04.md）。
authoring:
  by: ai-assisted
---

## 勾配が必要

MLP の重みは、1 章のロジスティック回帰と同じく、損失（交差エントロピー）を勾配降下法で最小化して学習する。ただしパラメータは数千から数十億個あり、損失は非凸である。そのため、まず**全パラメータについての勾配を効率よく求める**方法が必要になる。それが**誤差逆伝播**（バックプロパゲーション）である。

## 連鎖律で逆向きに伝える

1 項の記法で、層 $l$ の線形部分を $\mathbf z^{(l)} = W^{(l)}\mathbf h^{(l-1)} + \mathbf b^{(l)}$、出力を $\mathbf h^{(l)} = \phi(\mathbf z^{(l)})$ とする。

:::derivation[誤差逆伝播の式]
各層の「誤差」を $\boldsymbol\delta^{(l)} = \partial L / \partial \mathbf z^{(l)}$ と定める。

1. **出力層**：交差エントロピー損失とシグモイドの組み合わせでは、1 章 3 項と同じ計算で

$$
\delta^{(L)} = \sigma(z^{(L)}) - y
$$

2. **逆向きの漸化式**：$\mathbf z^{(l)}$ は $\mathbf h^{(l-1)} = \phi(\mathbf z^{(l-1)})$ を通して $\mathbf z^{(l-1)}$ に依存するので、連鎖律から

$$
\boldsymbol\delta^{(l-1)} = \big(W^{(l)\top} \boldsymbol\delta^{(l)}\big) \odot \phi'(\mathbf z^{(l-1)})
$$

（$\odot$ は成分ごとの積）

3. **パラメータの勾配**：$\mathbf z^{(l)}$ は $W^{(l)}$ について線形なので

$$
\frac{\partial L}{\partial W^{(l)}} = \boldsymbol\delta^{(l)}\, \mathbf h^{(l-1)\top}, \qquad \frac{\partial L}{\partial \mathbf b^{(l)}} = \boldsymbol\delta^{(l)}
$$
:::

活性化関数の微分は、tanh なら $\phi' = 1 - \tanh^2$、シグモイドなら $\sigma(1 - \sigma)$、ReLU なら $z > 0$ で 1、$z < 0$ で 0 である。どれも順伝播で計算した値から求まる。

手順をまとめると、**順伝播**で各層の $\mathbf z^{(l)}, \mathbf h^{(l)}$ を計算して保存し、**逆伝播**で出力側から $\boldsymbol\delta$ を伝えながら勾配を求める。ミニバッチでは、各データの勾配を平均する。

### 計算量

逆伝播の各段は、順伝播と同じ大きさの行列（$W^{(l)\top}$）をかけるだけなので、全パラメータの勾配を求める計算量は順伝播の数倍で済む。パラメータを 1 つずつ動かして差分をとる数値微分では、パラメータの数だけ順伝播が必要になる。数百万のパラメータを持つネットワークを学習できるのは、この違いのおかげである。

この仕組みは、計算を小さな演算のグラフとして記録し、出力から逆にたどって微分する**自動微分**（逆モード）の特別な場合である。PyTorch や JAX などのライブラリはこれを自動で行うので、実際に逆伝播の式を手で書くことは少ない。それでも、勾配がどう流れるかを知っておくことは、6 章の勾配消失のような問題を理解するために欠かせない。

## 数値微分で確かめる

自分で逆伝播を実装したら、必ず数値微分と比べる（**勾配チェック**）。

:::implementation[誤差逆伝播と勾配チェック]
```python
import numpy as np

rng = np.random.default_rng(0)
X = rng.normal(size=(50, 2))
y = (X[:, 0] * X[:, 1] > 0).astype(float)          # XOR に似たラベル
W1, b1 = rng.normal(0, 0.7, (2, 8)), np.zeros(8)
W2, b2 = rng.normal(0, 0.35, (8, 1)), np.zeros(1)

def loss_and_grad(W1, b1, W2, b2):
    z1 = X @ W1 + b1; h = np.tanh(z1)                 # 順伝播
    z2 = (h @ W2 + b2)[:, 0]
    L = np.mean(np.logaddexp(0, z2) - y * z2)
    d2 = ((1 / (1 + np.exp(-z2)) - y) / len(y))[:, None]   # 出力層の δ
    d1 = (d2 @ W2.T) * (1 - h**2)                     # 逆伝播
    return L, h.T @ d2, X.T @ d1

L, gW2, gW1 = loss_and_grad(W1, b1, W2, b2)
eps, err = 1e-5, 0.0
for (i, j) in [(0, 0), (1, 5)]:                      # W1 のいくつかの成分を中心差分で確かめる
    Wp, Wm = W1.copy(), W1.copy()
    Wp[i, j] += eps; Wm[i, j] -= eps
    num = (loss_and_grad(Wp, b1, W2, b2)[0] - loss_and_grad(Wm, b1, W2, b2)[0]) / (2 * eps)
    err = max(err, abs(num - gW1[i, j]) / abs(num))
print(f"損失 {L:.4f}、W1 の勾配の相対誤差の最大 {err:.1e}")
```
:::

1 項の moons の MLP（隠れ層 16・16、tanh）では、調べたすべての重みで、逆伝播の勾配と中心差分（刻み $10^{-5}$）の相対誤差は $10^{-9}$ 未満だった。中心差分自体の誤差は刻みの 2 乗程度なので、これより大きくずれていれば実装のどこかが誤っている。相対誤差が $10^{-3}$ 程度より大きい場合は、まず符号や転置、ミニバッチの平均の取り忘れを疑うとよい。
