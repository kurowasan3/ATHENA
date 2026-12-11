---
id: sp.filters.02
title: IIR フィルタ
field: sp
level: ua
estimated_minutes: 50
objectives:
  - 差分方程式で表される IIR フィルタの構造と、極による安定性の判定を説明できる
  - Butterworth フィルタの周波数応答を読み、FIR との違い（短さ・非線形位相）を説明できる
  - 高次の IIR を 2 次区間の縦続（SOS）で実装すべき理由を説明できる
prerequisites: [sp.fir]
teaches: [sp.iir]
references:
  - ref: ref.smith-dspguide
  - ref: ref.oppenheim-schafer
resume: |
  - IIR：$y[n] = \sum_k b_k x[n-k] - \sum_{k\ge1} a_k y[n-k]$。出力を戻すのでインパルス応答が無限に続く。極が単位円の内側なら安定。
  - 4 次 Butterworth（f_s = 1000 Hz、40 Hz）：40 Hz で −3 dB、60 Hz で −14.5 dB、100 Hz で −32.8 dB。係数はわずか 10 個。
  - 群遅延は 1 Hz で 10.3 ms、40 Hz で 14.9 ms と周波数で変わる（非線形位相）。
  - 1〜4 Hz の帯域通過を b, a の係数で表すと、丸め誤差で極が単位円の外に出る（8 次で発散）。2 次区間の縦続（sos）を使う。
problems: [p.sp.filters.0002]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/sp/test_filters.py::test_butterworth_response
    - checks/sp/test_filters.py::test_iir_group_delay_varies
    - checks/sp/test_filters.py::test_high_order_ba_breaks_sos_works
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/sp-ch04.md）。
authoring:
  by: ai-assisted
---

## 出力を戻す

1 項の FIR は、入力の過去の値だけを使った。出力の過去の値も使うと、短い式で長い（無限に続く）インパルス応答を作れる。

:::definition[IIR フィルタ]
$$
y[n] = \sum_{k=0}^{M} b_k\, x[n - k] - \sum_{k=1}^{N} a_k\, y[n - k]
$$

インパルス応答が無限に続くので、IIR（infinite impulse response）フィルタという。$N$ を次数という。
:::

最も簡単な例は $y[n] = x[n] + a\, y[n-1]$ で、インパルス応答は $a^n$（1 章 3 項）である。$|a| < 1$ なら減衰し、$|a| \ge 1$ なら発散する。

### 極と安定性

IIR フィルタの安定性は、係数 $a_k$ から作る多項式の根（**極**）で決まる。

:::established[IIR フィルタの安定性]
多項式 $z^N + a_1 z^{N-1} + \cdots + a_N$ の根（極）がすべて複素平面の単位円の内側（$|z| < 1$）にあるとき、そのときに限り、フィルタは BIBO 安定である。
:::

$a^n$ の例は、極が $z = a$ の 1 つだけの場合にあたる。FIR は極をもたない（すべて原点）ので、常に安定だった。

## Butterworth フィルタ

IIR の代表的な設計が **Butterworth フィルタ**である。通過域で振幅ができるだけ平らになる（リプルがない）ように作られている。アナログフィルタの設計を、3 項の双一次変換でデジタルに移して作る。

:::example[4 次 Butterworth の低域通過（f_s = 1000 Hz、遮断 40 Hz）]
| 周波数 | 30 Hz | 40 Hz | 60 Hz | 100 Hz | 200 Hz |
| --- | --- | --- | --- | --- | --- |
| 振幅 | −0.41 dB | −3.0 dB | −14.5 dB | −32.8 dB | −60.8 dB |

極の絶対値は 0.909 と 0.791（それぞれ複素共役の対）で、単位円の内側にあり安定である。
:::

係数は $b$ と $a$ を合わせて 10 個しかない。1 項の FIR は、60 Hz で −50 dB を得るのに 101 個の係数が必要だった。同じ計算量なら、IIR の方がずっと急な遮断を実現できる。

その代わり、遮断はなだらかに始まる。Butterworth では遮断周波数で −3 dB、それより十分上では、周波数が 2 倍（1 オクターブ）になるごとにおよそ「次数 × 6 dB」ずつ落ちていく（4 次なら約 24 dB。上の表の 100 Hz → 200 Hz では 28 dB で、双一次変換のゆがみ（3 項）のぶん少し急になっている）。急な遮断が欲しければ次数を上げるか、通過域や阻止域にリプルを許す設計（Chebyshev、楕円）を使う。

### 位相は線形でない

IIR フィルタは、一般に線形位相をもたない。上の Butterworth の群遅延（成分ごとの遅れ）は

| 周波数 | 1 Hz | 20 Hz | 40 Hz |
| --- | --- | --- | --- |
| 群遅延 | 10.3 ms | 11.8 ms | 14.9 ms |

と、周波数によって違う。遮断周波数に近い成分ほど遅れる。成分ごとに遅れが違うので、波形の形が変わる。この影響と対策は 3 項で扱う。

## 高次の IIR の数値的な問題

IIR を $b$ と $a$ の係数の組で直接計算すると、次数が高いときや、遮断周波数が標本化周波数に比べて極端に低いときに、数値的に壊れることがある。

:::example[1〜4 Hz の帯域通過（f_s = 1000 Hz）]
脳波のデルタ帯域を取り出すつもりで、Butterworth の帯域通過フィルタを $b, a$ の係数で設計し、係数から極を計算し直すと

- 4 次：極の絶対値の最大が 1.008
- 8 次：1.24

と、本来は単位円の内側にあるはずの極が外に出てしまう。8 次の係数で `lfilter` を使うと、インパルス応答が発散して nan になる。
:::

原因は丸め誤差である。遮断周波数が $f_s$ に比べて低いと、極はすべて $z = 1$ のすぐ近くに集まる。高次の多項式の係数は、根のわずかな位置の違いに極端に敏感で、倍精度の丸め誤差でも根が単位円の外に動いてしまう。

対策は、フィルタを**2 次の区間（極 2 つずつ）に分けて縦に並べる**ことである。各区間は低次なので、丸め誤差の影響を受けにくい。scipy では `output='sos'` で設計し、`sosfilt` や `sosfiltfilt` で使う。上の 8 次の帯域通過も、SOS なら安定に計算できる。

実務では、IIR は**常に SOS で設計・実装する**と決めておくのが安全である。
