---
id: mat.electrochem.02
title: 電気二重層
field: mat
level: ub
estimated_minutes: 40
objectives:
  - 電気二重層の構造（ヘルムホルツ層と拡散層）を説明できる
  - デバイ長を計算し、体液の中では二重層が nm 程度の薄さであることを示せる
  - 二重層の容量を見積もり、電極の等価回路の値と結びつけられる
prerequisites: [mat.electrode-reaction, phys.electrostatics]
teaches: [mat.double-layer]
references:
  - ref: ref.bard-faulkner
resume: |
  - 金属表面の電荷に引き寄せられたイオンが、表面に密着した層（ヘルムホルツ層）と、熱運動で広がった層（拡散層）をつくる。
  - デバイ長 $\lambda_D = \sqrt{\varepsilon kT/(2nq^2)}$：0.15 mol/L で 0.80 nm、0.001 mol/L で 9.8 nm。
  - 容量：ヘルムホルツ層（比誘電率 6、0.3 nm）17.7 µF/cm²、拡散層 86.8 µF/cm²、直列で 14.7 µF/cm²。ne 2 章で使った 20 µF/cm² と同じ程度。
problems: [p.mat.electrochem.0003]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/mat/test_electrochem.py::test_debye_length
    - checks/mat/test_electrochem.py::test_stern_capacitance
    - checks/mat/test_electrochem.py::test_linearized_poisson_boltzmann
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/mat-ch01.md）。
authoring:
  by: ai-assisted
---

## 界面にできる層

金属の電極に電荷があると、電解液の中の反対の電荷のイオンが引き寄せられ、界面に正負の電荷の層ができる。これが**電気二重層**で、ne 2 章の等価回路の二重層容量 $C_{dl}$ の正体である。その構造は、2 つの部分に分けて考える（グイ—チャップマン—シュテルンのモデル）。

1. **ヘルムホルツ層**：表面に密着したイオン（水和した水分子に囲まれている）の層。厚さは水分子 1〜2 個分（0.3〜0.5 nm 程度）
2. **拡散層**：その外側で、静電気の引力と熱運動がつり合い、イオンの濃度が表面から離れるにつれて次第に平均に戻る層

## デバイ長

拡散層の厚さの目安が**デバイ長**である。

:::derivation[デバイ長]
電位 $\phi$ のところのイオンの濃度はボルツマン分布 $n e^{\mp q\phi/kT}$ に従う。電位が小さいとして線形化すると、ポアソン方程式は

$$
\frac{d^2\phi}{dx^2} = \frac{\phi}{\lambda_D^2}, \qquad \lambda_D = \sqrt{\frac{\varepsilon kT}{2nq^2}}
$$

（1:1 の電解質、$n$ は各イオンの数密度）となり、解は $\phi = \phi_0 e^{-x/\lambda_D}$。電位は表面から $\lambda_D$ ごとに $1/e$ に減る。
:::

:::example[デバイ長（37 ℃、比誘電率 78.5）]
| 塩の濃度 | デバイ長 |
| --- | --- |
| 0.15 mol/L（体液の目安） | 0.80 nm |
| 0.001 mol/L | 9.8 nm |
:::

体液のようにイオンの多い液体では、表面の電荷は 1 nm 以内で遮蔽される。電極の電場は組織の奥までは届かない。これは、ne 1 章の神経細胞の電位が組織の中を伝わる話（体積導体の、ゆっくり変わる電位）とは別の現象で、界面の nm の範囲の話である。

## 二重層の容量

ヘルムホルツ層は、薄い誘電体を挟んだ平行平板のコンデンサとみなせ、拡散層も容量として働く。両者は**直列**につながる。

:::example[二重層の容量の見積もり]
- ヘルムホルツ層：比誘電率 6（表面の水は電場で向きがそろい、誘電率が下がるとされる）、厚さ 0.3 nm として $\varepsilon/d = 17.7$ µF/cm²
- 拡散層：表面の電荷が 0 の電位（ゼロ電荷電位）の付近で $\varepsilon/\lambda_D = 86.8$ µF/cm²（0.15 mol/L）
- 直列：$1/(1/17.7 + 1/86.8) = 14.7$ µF/cm²

（ヘルムホルツ層の誘電率と厚さは目安、未検証（文献））
:::

塩の濃度が高い体液では拡散層の容量が大きいので、**小さい方のヘルムホルツ層が全体を決める**。ne 2 章で平らな金属の二重層容量として使った 20 µF/cm² は、この見積もりと同じ程度である。

この容量は「平らな面」あたりの値なので、表面を粗くしたり多孔質にしたりして実効的な表面積を増やせば、見かけの面積あたりの容量を何倍にもできる（2 章の導電性高分子、6 章の表面処理）。ただし、細かい孔の奥の表面は、電解液の抵抗を通してしかつながらないので、高い周波数や短いパルスでは全部の面積が使われるとは限らない。
