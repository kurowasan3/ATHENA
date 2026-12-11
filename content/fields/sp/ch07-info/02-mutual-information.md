---
id: sp.info.02
title: 相互情報量
field: sp
level: ua
estimated_minutes: 45
objectives:
  - 相互情報量を、エントロピーの差と KL ダイバージェンスの 2 通りで定義できる
  - 2 値対称通信路の相互情報量を計算できる
  - データ処理不等式を述べ、信号処理の段階で情報が増えないことを説明できる
prerequisites: [sp.entropy]
teaches: [sp.mutual-information]
references:
  - ref: ref.cover-thomas
  - ref: ref.rieke-1997
resume: |
  - $I(X;Y) = H(X) + H(Y) - H(X,Y) = H(Y) - H(Y\mid X) = D_\mathrm{KL}(p(x,y)\,\|\,p(x)p(y)) \ge 0$。独立なら 0。
  - 2 値対称通信路（誤り ε、等確率の入力）：$I = 1 - H_b(\varepsilon)$。ε = 0.1 で 0.531 bit、0.01 で 0.919、0.25 で 0.189。
  - データ処理不等式：$S \to R \to Z$ なら $I(S;Z) \le I(S;R)$。ε = 0.1 を 2 段つなぐと 0.531 → 0.320 bit。
problems: [p.sp.info.0002]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/sp/test_info.py::test_mi_equals_kl_and_is_nonnegative
    - checks/sp/test_info.py::test_bsc_mutual_information
    - checks/sp/test_info.py::test_data_processing_inequality
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/sp-ch07.md）。
authoring:
  by: ai-assisted
---

## 相互情報量

2 つの確率変数 $X$（送ったもの、刺激）と $Y$（受け取ったもの、応答）を考える。

:::definition[相互情報量]
$$
I(X;Y) = H(Y) - H(Y \mid X)
$$

$H(Y\mid X) = \sum_x p(x)\, H(Y \mid X = x)$ は、$X$ を知ったあとに残る $Y$ の不確かさ（雑音のエントロピー）である。
:::

同じ量は、次のようにも書ける。

$$
\begin{aligned}
I(X;Y) &= H(X) + H(Y) - H(X, Y) \\
&= H(X) - H(X \mid Y)
\end{aligned}
$$

最後の形は「$Y$ を見たことで、$X$ についての不確かさがどれだけ減ったか」と読める。

### KL ダイバージェンスとしての表現

$$
\begin{aligned}
I(X;Y) &= \sum_{x, y} p(x, y)\log_2\frac{p(x, y)}{p(x)\,p(y)} \\
&= D_\mathrm{KL}\big(p(x, y)\,\|\,p(x)p(y)\big)
\end{aligned}
$$

$D_\mathrm{KL}$ は 2 つの分布の違いを測る KL ダイバージェンスで、常に 0 以上、2 つの分布が等しいときだけ 0 になる。したがって

- $I(X;Y) \ge 0$
- $I(X;Y) = 0$ となるのは、$X$ と $Y$ が独立（$p(x, y) = p(x)p(y)$）のときだけ

である。相互情報量は、「独立からどれだけ離れているか」を測る量と言える。相関係数と違い、線形でない依存関係もとらえる。

ランダムに作った 3 × 4 の同時分布 100 個で、エントロピーの差と KL ダイバージェンスの 2 つの式が一致し、どれも 0 以上であることを確かめた。

## 2 値対称通信路

最も基本的な通信路のモデルが、**2 値対称通信路**である。0 か 1 を送り、確率 $\varepsilon$ で反転して届く。

:::derivation[2 値対称通信路の相互情報量]
入力が等確率のとき、出力も等確率なので $H(Y) = 1$。どちらを送っても、出力の不確かさは $H_b(\varepsilon)$ なので $H(Y \mid X) = H_b(\varepsilon)$。したがって

$$
I(X;Y) = 1 - H_b(\varepsilon)
$$

となる。
:::

| 誤り確率 $\varepsilon$ | 0.01 | 0.1 | 0.25 |
| --- | --- | --- | --- |
| 相互情報量 | 0.919 bit | 0.531 bit | 0.189 bit |

誤りが 10 % あると、1 回の送信で運べる情報は 1 bit の半分程度に減る。$\varepsilon = 0.5$ なら出力は入力と無関係になり、情報は 0 になる。

## データ処理不等式

信号は、記録・フィルタ・特徴抽出・分類と、何段もの処理を経る。各段階で情報はどうなるか。

:::established[データ処理不等式]
$S \to R \to Z$ がマルコフ連鎖（$Z$ は $R$ だけから作られ、$S$ を直接は見ない）なら

$$
I(S; Z) \le I(S; R)
$$

である。
:::

**どんな処理をしても、元の信号がもっていた情報を増やすことはできない**。

:::example[通信路を 2 段つなぐ]
$\varepsilon = 0.1$ の 2 値対称通信路を 2 段つなぐと、全体では反転が 1 回だけ起きる確率 $2 \times 0.1 \times 0.9 = 0.18$ の通信路になる。

- 1 段目のあと：$I(S;R) = 0.531$ bit
- 2 段目のあと：$I(S;Z) = 1 - H_b(0.18) = 0.320$ bit
:::

ランダムに作った処理（2 値 → 3 値 → 4 値の確率的な写像）50 通りでも、2 段目のあとの情報が 1 段目を超えることはなかった。

この不等式は、信号処理の役割を正しく理解するために重要である。フィルタや特徴抽出は、情報を「作る」のではなく、後の段階（分類器、人間の目）が使いやすい形に**整理する**だけである。不要な成分を捨てることで後段の推定が楽になり、結果として性能が上がることはあるが、元の記録に含まれていなかった情報が生まれることはない。逆に、処理によって必要な情報を捨ててしまうと、後から取り戻すことはできない（5 章の ICA で脳活動の成分を誤って消した場合など）。
