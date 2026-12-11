---
id: ml.rnn.03
title: LSTM と GRU
field: ml
level: gr
estimated_minutes: 50
objectives:
  - LSTM の 3 つのゲートとセル状態の更新式を書ける
  - セル状態の加法的な更新が、勾配消失を和らげる理由を説明できる
  - GRU の更新式を書き、LSTM との違いを説明できる
prerequisites: [ml.vanishing-gradient]
teaches: [ml.gated-rnn]
references:
  - ref: ref.hochreiter-1997
  - ref: ref.cho-2014
  - ref: ref.goodfellow-dl
resume: |
  - LSTM：$\mathbf c_t = \mathbf f_t \odot \mathbf c_{t-1} + \mathbf i_t \odot \mathbf g_t$、$\mathbf h_t = \mathbf o_t \odot \tanh\mathbf c_t$。ゲート $\mathbf f, \mathbf i, \mathbf o$ はシグモイド。
  - セル状態の経路の微分は $\partial c_t/\partial c_{t-1} = f_t$。f = σ(5) = 0.9933 なら 100 ステップで 0.51 が残る（f = σ(1) なら 2.5×10⁻¹⁴）。
  - GRU：$\mathbf h_t = \mathbf z_t \odot \mathbf h_{t-1} + (1 - \mathbf z_t) \odot \tilde{\mathbf h}_t$。ゲート 2 つで LSTM より軽い。
  - 更新ゲートを手で設定した 1 ユニットの GRU は、合図の時刻の入力を 199 ステップ後まで 0.99 倍で保持できる。
problems: [p.ml.rnn.0003]
papers:
  - doi: "10.1162/neco.1997.9.8.1735"
    citation: "Hochreiter S, Schmidhuber J. Long short-term memory. Neural Computation 9: 1735–1780 (1997)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ml/test_rnn.py::test_lstm_cell_path_derivative
    - checks/ml/test_rnn.py::test_hand_built_gru_holds_value
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ml-ch06.md）。
authoring:
  by: ai-assisted
---

## 情報を「足して」運ぶ

2 項で見たとおり、素朴な RNN は毎時刻 $\mathbf h$ に行列 $W$ をかけて tanh を通すので、情報も勾配も掛け算で薄れていく。**LSTM**（long short-term memory）の発想は、状態を毎回作り直すのではなく、**前の状態に少しずつ足し引きする**経路を用意し、その足し引きを**ゲート**で制御するというものである。

## LSTM

:::definition[LSTM]
$\boldsymbol\sigma$ はシグモイド、$\odot$ は成分ごとの積。$[\mathbf h_{t-1}, \mathbf x_t]$ は 2 つのベクトルをつないだもの。

$$
\mathbf f_t = \sigma\big(W_f[\mathbf h_{t-1}, \mathbf x_t] + \mathbf b_f\big)
$$

$$
\mathbf i_t = \sigma\big(W_i[\mathbf h_{t-1}, \mathbf x_t] + \mathbf b_i\big)
$$

$$
\mathbf o_t = \sigma\big(W_o[\mathbf h_{t-1}, \mathbf x_t] + \mathbf b_o\big)
$$

$$
\mathbf g_t = \tanh\big(W_g[\mathbf h_{t-1}, \mathbf x_t] + \mathbf b_g\big)
$$

$$
\mathbf c_t = \mathbf f_t \odot \mathbf c_{t-1} + \mathbf i_t \odot \mathbf g_t
$$

$$
\mathbf h_t = \mathbf o_t \odot \tanh(\mathbf c_t)
$$
:::

- **忘却ゲート** $\mathbf f_t$：前のセル状態をどれだけ残すか
- **入力ゲート** $\mathbf i_t$：新しい候補 $\mathbf g_t$ をどれだけ書き込むか
- **出力ゲート** $\mathbf o_t$：セル状態のどれだけを外に見せるか

ゲートはどれも 0〜1 の値で、現在の入力と前の出力から決まる。つまり、「いつ覚え、いつ忘れ、いつ使うか」もデータから学習する。

### なぜ勾配が消えにくいか

セル状態の更新 $\mathbf c_t = \mathbf f_t \odot \mathbf c_{t-1} + \mathbf i_t \odot \mathbf g_t$ で、ゲートの値を固定して $\mathbf c_{t-1}$ で微分すると

$$
\frac{\partial c_t}{\partial c_{t-1}} = f_t
$$

（成分ごと）となる。素朴な RNN の $\mathrm{diag}(1 - h^2)W$ と違って、**行列をかけず、tanh の傾きも入らない**。忘却ゲートが 1 に近ければ、情報も勾配もほとんど減らずに長い時間を伝わる。

:::example[忘却ゲートの値と 100 ステップ後の残り]
- $f = \sigma(5) = 0.9933$ なら、$0.9933^{100} = 0.51$ が残る。
- $f = \sigma(1) = 0.731$ なら、$0.731^{100} = 2.5 \times 10^{-14}$。
:::

忘却ゲートが 1 に近い値をとれることが重要で、これは学習で決まる。学習の初めに長い記憶を保ちやすくするため、忘却ゲートのバイアスを正の値（たとえば 1）で初期化することがよく行われる。それでも上の計算のとおり、$\sigma(1)$ のままでは 100 ステップの記憶は保てず、学習でバイアスがさらに大きくなる必要がある。

実際には、ゲート自体も $\mathbf h_{t-1}$ を通して前の時刻に依存するので、勾配の経路はこれだけではない。それでも、セル状態を通る「減衰の少ない経路」が 1 本あることで、長い依存関係を学習できるようになる。この構造は、Transformer（7 章）や深い CNN の残差接続（$\mathbf h_{l+1} = \mathbf h_l + F(\mathbf h_l)$）とも共通する考え方である。

## GRU

**GRU**（gated recurrent unit）は、LSTM のセル状態と隠れ状態を 1 つにまとめ、ゲートを 2 つに減らしたものである。

:::definition[GRU]
$$
\mathbf z_t = \sigma\big(W_z[\mathbf h_{t-1}, \mathbf x_t] + \mathbf b_z\big)
$$

$$
\mathbf r_t = \sigma\big(W_r[\mathbf h_{t-1}, \mathbf x_t] + \mathbf b_r\big)
$$

$$
\tilde{\mathbf h}_t = \tanh\big(W_h[\mathbf r_t \odot \mathbf h_{t-1}, \mathbf x_t] + \mathbf b_h\big)
$$

$$
\mathbf h_t = \mathbf z_t \odot \mathbf h_{t-1} + (1 - \mathbf z_t) \odot \tilde{\mathbf h}_t
$$
:::

更新ゲート $\mathbf z_t$ が LSTM の忘却ゲートと入力ゲートの両方の役割を兼ね（残す割合と書き込む割合の和が 1）、リセットゲート $\mathbf r_t$ は候補をつくるときに過去をどれだけ参照するかを決める。$\mathbf z_t$ と $1 - \mathbf z_t$ の役割を逆にする書き方もあるので、文献を読むときは注意が要る。

:::example[値を保持する GRU を手で組む]
1 ユニットの GRU で、更新ゲートを $z_t = \sigma(10 - 20\, m_t)$、候補を $\tanh(3x_t)$ とする（$m_t$ は「今の入力を覚えよ」という合図）。

- 合図のある時刻（$m = 1$）：$z = \sigma(-10) \approx 0$ なので、状態がその時刻の入力で上書きされる。
- それ以外の時刻（$m = 0$）：$z = \sigma(10) = 0.99995$ なので、状態はほぼそのまま保たれる。

時刻 0 に合図とともに入力を与え、その後 199 ステップ ±1 の乱数を入力し続けても、状態は書き込んだ値の 0.992 倍を保ち、符号も正しかった（$\sigma(10)^{199} = 0.991$ に、乱数入力のわずかな混入が加わる）。
:::

これは学習した結果ではなく、ゲートが「適切な値をとれば」長い記憶が可能であることを示す構成例である。1 項の重みを固定した素朴な RNN は 20 ステップで記憶を失ったのと対照的に、ゲートがあれば 200 ステップの保持も表現できる。

## どちらを使うか

LSTM と GRU の性能は課題によって入れ替わり、どちらかが常に優れているわけではないと報告されている（未検証（文献））。GRU はパラメータが 3/4 で計算が軽く、LSTM は記憶（$\mathbf c$）と出力（$\mathbf h$）を分けられる。神経信号のデコーダでは、両方とも 11 章で見るように使われてきた。
