# 通読メモ：数理神経科学 第 5 章「簡約モデルと相平面解析」（講義 3 項、新規執筆）

状態：L1（2026-12-10 に通読担当が通読）

2026-12-09 執筆。本文の数値はすべて `checks/mn/test_reduced.py`（11 件）で計算したもの。問題は未作成（あとでまとめて作る）。

## 検算の対応

| 講義 | 主張 | 検算 |
| --- | --- | --- |
| 01 | FHN のヌルクライン、固定点はつねに 1 つ（直線の傾き 1/b > 3 次関数の最大の傾き 1）、I = 0 の固定点 (−1.1994, −0.6243)、流れの向き | `test_fhn_nullclines_and_unique_fixed_point`・`test_fhn_flow_directions` |
| 02 | 固有値とトレース・行列式、I = 0 は安定な焦点（tr −0.503、det 0.108、−0.251 ± 0.212i）、Hopf 電流 0.331・1.419、振れ幅 約 3.8 | `test_trace_determinant_classification`・`test_fhn_rest_is_stable_focus`・`test_fhn_hopf_currents` |
| 02 | 見かけの閾値 Δv ≈ 0.556、境目から 1e-4〜1e-8 で中間の応答（−0.2〜1.5） | `test_fhn_quasi_threshold` |
| 03 | HH の h + n は 0.78〜0.91、簡約モデルの発火間隔 約 12 ms・頂点 約 47 mV（元は 14.7 ms・40 mV） | `test_hh_reduction_h_plus_n` |
| 03 | ML の固定点（Hopf の組 1 つ、SNIC の組 3 つ）、Hopf 93.86 μA/cm²、双安定（91.3 から 約 10 Hz）、SNIC 39.96 μA/cm² と平方根の法則 | `test_ml_rest_points`・`test_ml_hopf_onset_finite_frequency`・`test_ml_snic_onset_zero_frequency` |
| 03 | HH の Hopf 9.78 μA/cm²、8 μA/cm² で双安定 | `test_hh_hopf_and_bistability` |

Morris–Lecar のパラメータは、Rinzel と Ermentrout が公開している XPP のファイルと照合した。HH の簡約 h = 0.8 − n も同じファイルの置き方。

## 書いている途中で検算が直したこと

- 見かけの閾値を「約 0.57」と見込んでいたが、計算では 0.5555。
- 「Hopf 分岐で静止状態が安定性を失った瞬間に、有限の頻度で発火が始まる」と書いていたが、HH モデルも Morris–Lecar の Hopf の組も、静止状態が安定なうちから反復発火が共存する（双安定）。説明を直した。HH の 3 章の「6.26 μA/cm² で始まる」との関係も書いた。
- Morris–Lecar の反復発火が現れる電流を、二分法の結果を見る前に 91.9 と書いていた。正しくは 91.3。

## 人が判断する箇所

1. 03 の双安定の説明が、学部上級向けとして 9 章の予告の範囲にとどまっているか。
2. 01 の FitzHugh（1961）・南雲ら（1962）、03 の Morris–Lecar（1981）の歴史的な記述（文献、未照合）。

## 演習（問題 5 問、L0、2026-12-11 追加）

問題は `content/problems/mn/reduced/`。数値の正解は `checks/problem_answers/mn.py` で独立に計算し直している。

| 問題 | 解答 | 講義 | 内容 | 検算 |
| --- | --- | --- | --- | --- |
| 0001 | 数値 | mn.reduced.01 | FitzHugh–Nagumo モデル $dv/dt = v - v^3/3 - w + I$、$dw/dt = \varepsilon(v + a - bw)$ で、$a = 0.7$、$b = 0.8$、$I = 0.2$ とする。 | 正解を再計算 |
| 0002 | 数値 | mn.reduced.02 | FitzHugh–Nagumo モデルで $a = 0.7$、$b = 0.8$ とし、講義と違って $\varepsilon = 0.1$ とする。 | 正解を再計算 |
| 0003 | 選択 | mn.reduced.02 | 問題 0001 の固定点（$I = 0.2$、$\varepsilon = 0.08$、$v = -1.069$）で、ヤコビ行列のトレースは $-0.208$、行列式は $0.089$ になる。 | 正解の番号を確認 |
| 0004 | 数値 | mn.reduced.03 | SNIC 分岐で反復発火が始まるニューロンでは、分岐点の近くで発火頻度が $f \propto \sqrt{I - I_\mathrm{SN}}$ に従う。 | 正解を再計算 |
| 0005 | 自己採点 | mn.reduced.03 | あるニューロンに一定の電流を入れる実験で、反復発火の始まり方を調べたい。 | 採点基準あり |

通読で見てほしい点：

- 0005 は Hopf と SNIC の区別の実験の考え方を問う自己採点。採点基準の粒度が適切か。
