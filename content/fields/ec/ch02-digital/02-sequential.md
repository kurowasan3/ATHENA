---
id: ec.digital.02
title: 順序回路
field: ec
level: ub
estimated_minutes: 45
objectives:
  - 記憶をもつ順序回路（フリップフロップ、レジスタ）の働きを説明できる
  - クロックの周期と、フリップフロップ・論理の遅れの関係から最大周波数を計算できる
  - 状態機械で、しきい値検出と不応期をもつスパイク検出器を設計できる
prerequisites: [ec.logic-circuits]
teaches: [ec.sequential-circuits]
references:
  - ref: ref.harris-digital
resume: |
  - 順序回路：出力が今の入力だけでなく、記憶した状態にもよる。クロックの立ち上がりで状態を更新するフリップフロップが基本。
  - 最大のクロック周波数 1/(t_cq + t_logic + t_setup)：0.1 + 2.0 + 0.1 ns で 455 MHz。
  - 状態機械の例：しきい値を下向きに越えたら検出し、1 ms（30 サンプル）は検出しない。50 個のスパイクをすべて検出、誤検出 0。不応期なしでは 52 個（二重検出）。
problems: [p.ec.digital.0002]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ec/test_digital.py::test_max_clock_frequency
    - checks/ec/test_digital.py::test_spike_detector_fsm
    - checks/test_code_blocks.py::test_lecture_code_blocks_run
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ec-ch02.md）。
authoring:
  by: ai-assisted
---

## 記憶をもつ回路

1 項の論理回路（**組み合わせ回路**）の出力は、今の入力だけで決まる。しかし、「直前にスパイクを検出したか」「何個数えたか」のように、**過去を覚えておく**必要のある処理も多い。記憶をもつ回路を**順序回路**という。

### フリップフロップ

最も基本的な記憶素子は **D フリップフロップ**で、クロック信号が 0 から 1 に変わる瞬間（立ち上がり）に入力 D の値を取り込み、次の立ち上がりまでその値を出力 Q に保持する。これを $n$ 個並べたものが $n$ bit の**レジスタ**である。

順序回路の一般形は、

- 現在の**状態**を保持するレジスタ
- 現在の状態と入力から、**次の状態**と出力を計算する組み合わせ回路

からなり、クロックごとに状態が更新される。これを**同期式の状態機械**（有限状態機械）という。

## クロックの速さの限界

1 つのクロック周期の間に、

1. フリップフロップがクロックを受けてから出力を変えるまでの遅れ $t_{cq}$
2. 組み合わせ回路の中を信号が伝わる遅れ $t_{logic}$（1 項の加算器なら桁上げの伝わり）
3. 次のフリップフロップが値を正しく取り込むために、クロックの前に入力が落ち着いていなければならない時間 $t_{setup}$

がすべて収まらなければならない。したがって最大のクロック周波数は

$$
f_{max} = \frac{1}{t_{cq} + t_{logic} + t_{setup}}
$$

:::example[最大周波数]
$t_{cq} = 0.1$ ns、$t_{logic} = 2.0$ ns、$t_{setup} = 0.1$ ns なら、$f_{max} = 1/2.2\ \text{ns} = 455$ MHz。
:::

最も遅い経路（**クリティカルパス**）が全体の速さを決める。長い計算を途中にレジスタを入れて段に分ける（**パイプライン**）と、1 段の遅れが減り、クロックを速くできる。

## 状態機械の例：スパイク検出器

神経工学 4 章 3 項で、体内でスパイクを検出してデータを減らすことを述べた。最も簡単なスパイク検出器は、「信号がしきい値を下向きに越えたら検出」という規則である。しかし、1 つのスパイクの間に雑音で信号がしきい値の前後を行き来すると、同じスパイクを何度も検出してしまう。そこで、検出した後の一定時間は検出しない（**不応期**）状態を加える。

:::implementation[不応期つきのしきい値検出器]
```python
import numpy as np

def detect(x, th, refractory):
    """状態 WAIT：しきい値を下向きに越えたら検出して REFRACTORY へ。
    状態 REFRACTORY：refractory サンプル数えたら WAIT に戻る。"""
    state, count, hits = "WAIT", 0, []
    for i in range(1, len(x)):
        if state == "WAIT":
            if x[i - 1] > th >= x[i]:
                hits.append(i)
                if refractory > 0:
                    state, count = "REFRACTORY", refractory
        else:
            count -= 1
            if count == 0:
                state = "WAIT"
    return hits

rng = np.random.default_rng(0)
x = rng.normal(0, 10, 30000)                       # 30 kHz で 1 秒、雑音 10 µV
shape = -100 * np.sin(np.pi * np.arange(15) / 14)  # 幅 0.5 ms、−100 µV のスパイク
pos = np.sort(rng.choice(np.arange(100, 29900, 500), 50, replace=False))
for p in pos:
    x[p:p + 15] += shape
print("不応期 1 ms:", len(detect(x, -50, 30)), "個、不応期なし:", len(detect(x, -50, 0)), "個（正解 50 個）")
```
:::

この例では、不応期 1 ms（30 サンプル）で 50 個のスパイクをすべて、誤検出なしで検出した。不応期をなくすと、1 つのスパイクの間にしきい値を 2 度越えるものがあり、52 個になった。

この状態機械は、ハードウェアでは「状態（1 bit）」「カウンタ（5 bit）」「前のサンプル」を保持するレジスタと、比較器・減算器の組み合わせ回路で実装でき、1 チャネルあたりごくわずかな回路で済む。実際のスパイク検出では、しきい値を雑音の大きさに合わせて自動で決める（たとえば雑音の標準偏差の数倍）、波形のエネルギーを使う、などの工夫が加わる（信号処理 9 章 2 項）。
