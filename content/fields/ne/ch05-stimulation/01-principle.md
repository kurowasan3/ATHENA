---
id: ne.stimulation.01
title: 電気刺激の原理
field: ne
level: gr
estimated_minutes: 50
objectives:
  - 細胞外の電流が軸索を興奮させる仕組みを、活性化関数（電位の 2 階微分）で説明できる
  - 陰極刺激で電極の真下が脱分極し、両側が過分極する理由を計算で示せる
  - 強さ—時間曲線（基電流・時値）から、パルス幅と必要な電荷・エネルギーの関係を導ける
prerequisites: [ne.volume-conduction, mn.cable-equation]
teaches: [ne.stimulation-principle]
references:
  - ref: ref.rattay-1989
  - ref: ref.merrill-2005
resume: |
  - 細胞外電位 φ_e が軸索に沿って曲がっているところで、膜を内向き・外向きの電流が流れる。駆動の強さは活性化関数 $\partial^2\phi_e/\partial x^2$。
  - 点電流源（高さ h）では $(2x^2 - h^2)/(x^2 + h^2)^{5/2}$：真下で $-1/h^3$、符号の反転は $x = \pm h/\sqrt2$、反対符号の山は中央の 0.202 倍。陰極（負の電流）なら真下が脱分極、両側が過分極。
  - ワイスの式 $I = I_{rh}(1 + \tau_{ch}/PW)$（τ_ch = 200 µs）：電荷はパルスが短いほど小さく（下限 $I_{rh}\tau_{ch}$）、エネルギーは PW = τ_ch で最小。
problems: [p.ne.stimulation.0001, p.ne.stimulation.0002]
papers:
  - doi: "10.1109/10.32099"
    citation: "Rattay F. Analysis of models for extracellular fiber stimulation. IEEE Transactions on Biomedical Engineering 36: 676–682 (1989)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ne/test_stimulation.py::test_activating_function_shape
    - checks/ne/test_stimulation.py::test_activating_function_scales_with_distance
    - checks/ne/test_stimulation.py::test_strength_duration
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ne-ch05.md）。
authoring:
  by: ai-assisted
---

## 記録の逆

1〜4 章では、神経の電流がつくる電位を電極で測った。**電気刺激**はその逆で、電極から電流を流して組織の中に電位をつくり、神経細胞を興奮させる。人工内耳、脳深部刺激（DBS）、脊髄刺激、網膜刺激などで臨床に使われ、BCI では感覚のフィードバック（触った感覚を体性感覚野の刺激で返す）に使われる。

## 細胞外電位はどう軸索を興奮させるか

組織の中に電位 $\phi_e(x)$ ができても、軸索の膜電位 $V_m = \phi_i - \phi_e$ がすぐに変わるわけではない。軸索の内側は電気的につながっているので、細胞外の電位が軸索に沿って**一様**なら、内側も一緒に動いて膜電位は変わらない。膜電位を変えるのは、細胞外電位の**場所による違い**、それも曲がり方である。

:::derivation[活性化関数]
mn 2 章のケーブル方程式に細胞外電位を加えると、膜電位の式に

$$
\frac{\partial^2 \phi_e}{\partial x^2}
$$

に比例する項が、膜を流れる電流の源として現れる。これを**活性化関数**という（Rattay、1989）。活性化関数が正のところでは膜が脱分極し、負のところでは過分極する（定数の係数と符号の約束は文献によって異なる）。
:::

### 点電流源の場合

軸索から高さ $h$ のところにある点電極から電流 $I$ を流すと、軸索に沿った電位は 1 章の式から $\phi_e(x) = I/(4\pi\sigma\sqrt{x^2 + h^2})$。2 階微分は

$$
\frac{\partial^2 \phi_e}{\partial x^2} = \frac{I}{4\pi\sigma}\cdot\frac{2x^2 - h^2}{(x^2 + h^2)^{5/2}}
$$

で、

- 真下（$x = 0$）で $-I/(4\pi\sigma h^3)$
- $x = \pm h/\sqrt 2$ で符号が反転
- $x = \pm(\sqrt 6/2)h$ で反対符号の山（大きさは中央の $8\sqrt{10}/125 \approx 0.202$ 倍）

**陰極刺激**（電極から電流を吸い込む、$I < 0$）なら、真下の活性化関数は正になり、膜が脱分極して興奮が始まる。両側では過分極が起きる（仮想陽極）。陽極刺激では逆に、真下が過分極し、両側の弱い脱分極で興奮させることになるので、一般に陰極刺激の方が少ない電流で済む。

中央の値は $1/h^3$ に比例するので、距離が 2 倍になると活性化関数は 1/8 になる。電極に近い軸索ほど、ずっと低い電流で興奮する。電流を上げると、興奮する範囲が広がる。

## 強さ—時間曲線

刺激の閾値は、電流の大きさだけでなく、パルスの長さ（パルス幅 PW）にもよる。短いパルスでは、膜の容量が充電される前に電流が終わってしまうので、大きな電流が要る。経験的に

:::definition[強さ—時間曲線（ワイスの式）]
$$
I_{th} = I_{rh}\left(1 + \frac{\tau_{ch}}{PW}\right)
$$

$I_{rh}$ は無限に長いパルスでの閾値（**基電流**）、$\tau_{ch}$ は閾値が基電流の 2 倍になるパルス幅（**時値**）。
:::

で表されることが多い。

:::example[パルス幅と電荷・エネルギー]
$\tau_{ch} = 200$ µs として、基電流 $I_{rh}$ を単位に

| パルス幅（µs） | 50 | 100 | 200 | 500 | 1000 |
| --- | --- | --- | --- | --- | --- |
| 閾値電流（$I_{rh}$） | 5.0 | 3.0 | 2.0 | 1.4 | 1.2 |
| 電荷（$I_{rh}$·µs） | 250 | 300 | 400 | 700 | 1200 |
| エネルギー（$I_{rh}^2$·µs、抵抗を 1 として） | 1250 | 900 | 800 | 980 | 1440 |
:::

閾値の電荷 $Q = I_{th} \cdot PW = I_{rh}(PW + \tau_{ch})$ は、**パルスが短いほど小さく**、下限 $I_{rh}\tau_{ch}$ に近づく。一方、抵抗で消費されるエネルギー $I^2 \cdot PW$ は、$PW = \tau_{ch}$ で最小になる。2 項で見るように、電極の安全性は主に**電荷**で制限されるので、短いパルスが有利になる。電池の寿命（エネルギー）を重視するなら、時値に近いパルス幅がよい。
