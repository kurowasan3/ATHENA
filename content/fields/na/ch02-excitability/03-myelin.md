---
id: na.excitability.03
title: 髄鞘と跳躍伝導
field: na
level: ub
estimated_minutes: 40
objectives:
  - 髄鞘とランビエ絞輪の構造を説明できる
  - 髄鞘が長さ定数を延ばし、絞輪の間の受動的な減衰を小さくすることを計算できる
  - 跳躍伝導の速さを、絞輪の間隔と遅れから見積もれる
prerequisites: [na.conduction, na.glia]
teaches: [na.myelin-saltatory]
references:
  - ref: ref.rushton-1951
  - ref: ref.kandel-principles
resume: |
  - 髄鞘：オリゴデンドロサイト（中枢）・シュワン細胞（末梢）が膜を何重にも巻いた絶縁層。ランビエ絞輪にだけ Na⁺ チャネルが集まる。
  - 膜抵抗が 50 倍になると λ は √50 倍：直径 10 µm で 2.24 mm → 15.8 mm。絞輪の間隔 1 mm での受動的な減衰（直流）は 0.94 倍。
  - 跳躍伝導の速さ ≈ 絞輪の間隔 / 1 絞輪あたりの遅れ：1 mm / 20 µs = 50 m/s。有髄線維の速さは直径にほぼ比例（Rushton、1951）。
problems: [p.na.excitability.0004]
papers:
  - doi: "10.1113/jphysiol.1951.sp004655"
    citation: "Rushton WAH. A theory of the effects of fibre size in medullated nerve. Journal of Physiology 115: 101–122 (1951)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/na/test_excitability.py::test_myelin_length_constant_and_attenuation
    - checks/na/test_excitability.py::test_saltatory_speed
    - checks/na/test_excitability.py::test_unmyelinated_vs_myelinated_speed
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/na-ch02.md）。
authoring:
  by: ai-assisted
---

## 髄鞘の構造

1 章 2 項で見たように、髄鞘はグリア細胞が膜を何重にも巻いたもので、軸索を電気的に絶縁する。髄鞘は軸索全体を覆うのではなく、一定の間隔で途切れ、そこを**ランビエ絞輪**という。絞輪には電位依存性の Na⁺ チャネルが密に集まり、髄鞘に覆われた部分（**髄節**）にはほとんどない。

## 長さ定数が延びる

髄鞘は膜抵抗を大きく、膜容量を小さくする。膜抵抗が $N$ 倍になると、2 項の式から長さ定数は $\sqrt N$ 倍になる。

:::example[髄鞘による長さ定数の延び]
直径 10 µm の軸索で、髄鞘が膜抵抗を 50 倍にすると、長さ定数は 2.24 mm から **15.8 mm** に延びる。絞輪の間隔を 1 mm とすると、ある絞輪の電位が次の絞輪に受動的に伝わるときの減衰（直流での見積もり）は $e^{-1/15.8} = 0.94$ 倍にすぎない。
:::

絞輪で再生された活動電位は、ほとんど減衰せずに次の絞輪へ届き、閾値を大きく超えて次の活動電位を起こす。しかも膜容量が小さいので、充電が速い。こうして活動電位は、絞輪から絞輪へ**跳ぶように**伝わる（**跳躍伝導**）。実際には、交流の成分（速い立ち上がり）の減衰は直流より大きく、複数先の絞輪まで電流が届くことで、伝導に余裕（安全率）がもたらされている。

## 跳躍伝導の速さ

伝導速度は、おおよそ「絞輪の間隔 ÷ 1 つの絞輪あたりの遅れ」になる。

:::example[跳躍伝導の速さの見積もり]
絞輪の間隔 1 mm、1 つの絞輪で活動電位が再生されるまでの遅れを 20 µs とすると、$1\ \text{mm}/20\ \mu\text{s} = 50$ m/s。（値は説明のための目安）
:::

絞輪の間隔は軸索の直径にほぼ比例し、Rushton（1951）は、有髄線維の伝導速度が**直径に比例**することを理論的に示した。経験的には 1 µm あたり 6 m/s 程度とされることが多い（未検証（文献））。2 項の無髄（$\sqrt d$ に比例）と比べると、細い軸索でも速く伝えられる。

| | 無髄 | 有髄 |
| --- | --- | --- |
| 速さの直径への依存 | $\sqrt d$ | $d$ |
| 60 m/s に要る直径（2 項の仮定と 6 m/s/µm） | 約 3.6 mm | 約 10 µm |

## 神経工学との関わり

- 末梢神経の電気刺激（ne 5 章）では、**太い有髄線維ほど閾値が低い**ことが知られている。太い線維は絞輪の間隔が広く、細胞外の電位の差（活性化関数）を大きく受けるためと説明される（未検証（文献））。
- 髄鞘の障害（脱髄）では、絞輪の間の減衰が大きくなり、伝導が遅れたり途切れたりする。
