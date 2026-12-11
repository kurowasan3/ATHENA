---
id: ne.implant.03
title: 発熱
field: ne
level: gr
estimated_minutes: 45
objectives:
  - 埋植デバイスの消費電力が組織の温度を上げる仕組みを、熱伝導の式で説明できる
  - 球形の熱源のまわりの温度上昇を、血流がない場合とある場合（ペンズの式）で計算できる
  - 温度上昇の許容値から、デバイスの大きさと使える電力の関係を見積もれる
prerequisites: [math.diffusion-pde, ne.wireless-power-data]
teaches: [ne.implant-heating]
references:
  - ref: ref.pennes-1948
  - ref: ref.kim-2007-thermal
resume: |
  - 消費した電力はすべて熱になる。半径 a の球が P を出すと、表面の温度上昇は P/(4πk a)（血流なし、k = 0.5 W/m/K）。10 mW で a = 2・5 mm なら 0.80・0.32 ℃。
  - 1 ℃ に抑えるなら、a = 2・5 mm で 12.6・31.4 mW まで。小さいデバイスほど使える電力が少ない。
  - 血流（ペンズの式、特性長 3.88 mm）があると P/(4πk a(1 + a/L)) に下がり、10 mW で 0.53・0.14 ℃。
  - 組織の温度上昇は 1 ℃ 程度以下に抑えるのがよく使われる目安。
problems: [p.ne.implant.0003]
papers:
  - doi: "10.1109/TNSRE.2007.908429"
    citation: "Kim S, Tathireddy P, Normann RA, Solzbacher F. Thermal impact of an active 3-D microelectrode array implanted in the brain. IEEE Transactions on Neural Systems and Rehabilitation Engineering 15: 493–501 (2007)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ne/test_implant.py::test_sphere_temperature_rise_no_perfusion
    - checks/ne/test_implant.py::test_sphere_solution_satisfies_laplace
    - checks/ne/test_implant.py::test_perfusion_reduces_rise
    - checks/ne/test_implant.py::test_spike_count_data_rate_and_perfusion_units
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ne-ch06.md）。
authoring:
  by: ai-assisted
---

## 電力は熱になる

体内のデバイスが消費した電力（増幅器、ADC、処理、通信、2 項の給電での損失）は、最終的にすべて熱になり、周りの組織を温める。脳の組織は温度の変化に敏感で、わずかな温度上昇でも神経活動が変わったり、長く続けば組織が傷ついたりするおそれがある。埋植デバイスの設計では、組織の温度上昇を **1 ℃ 程度以下**に抑えることがよく目安にされる（根拠となる基準や研究は文献により異なる、未検証（文献））。

## 熱伝導だけの場合

組織の中に、半径 $a$ の球形のデバイスがあり、一定の電力 $P$ を熱として出し続けるとする。まず血流を無視し、熱伝導だけを考える。

:::derivation[球のまわりの温度]
定常状態では、温度上昇 $T(r)$ は球対称のラプラス方程式

$$
\frac{1}{r^2}\frac{d}{dr}\left(r^2 \frac{dT}{dr}\right) = 0
$$

を満たし、遠くで 0 になる解は $T = A/r$。球の表面から出る熱流の総量が $P$ になるように $A$ を決めると（$-k\,dT/dr \times 4\pi r^2 = P$）

$$
T(r) = \frac{P}{4\pi k r}
$$

表面での温度上昇は $P/(4\pi k a)$。
:::

1 章 1 項の点電流源の電位 $I/(4\pi\sigma r)$ とまったく同じ形である（電流 ↔ 熱流、導電率 ↔ 熱伝導率）。

:::example[温度上昇と使える電力]
組織の熱伝導率を $k = 0.5$ W/m/K とする（未検証（文献））。

| 球の半径 | 10 mW での温度上昇 | 1 ℃ に抑える電力 |
| --- | --- | --- |
| 2 mm | 0.80 ℃ | 12.6 mW |
| 5 mm | 0.32 ℃ | 31.4 mW |
:::

使える電力は半径に比例するので、**デバイスを小さくするほど使える電力が減る**。熱が小さな表面から集中して出るからである。

## 血流の効果

実際の脳には血流があり、温まった組織の熱を運び去る。これを熱の「吸い込み」として加えたのが、ペンズの生体伝熱方程式である（Pennes、1948）。

:::derivation[血流がある場合]
血流による熱の除去を、温度上昇に比例する項 $w\rho c\, T$（$w$ は単位体積あたりの血流量、$\rho c$ は血液の体積熱容量）で表すと、定常状態で

$$
k\nabla^2 T = w\rho c\, T
$$

特性長 $L = \sqrt{k/(w\rho c)}$ を使うと、球対称の解は $T = A e^{-r/L}/r$。表面の熱流が $P$ になるように $A$ を決めると、表面の温度上昇は

$$
T(a) = \frac{P}{4\pi k a\,(1 + a/L)}
$$
:::

:::example[血流による温度上昇の低下]
$w = 0.0083$ s⁻¹（脳の血流量の目安として、100 g あたり毎分 50 mL 程度に相当する値）、$\rho c = 4 \times 10^6$ J/m³/K とすると、特性長 $L = 3.88$ mm。10 mW で

| 球の半径 | 血流なし | 血流あり |
| --- | --- | --- |
| 2 mm | 0.80 ℃ | 0.53 ℃ |
| 5 mm | 0.32 ℃ | 0.14 ℃ |

（血流量と熱容量の値は目安、未検証（文献））
:::

血流は、特性長より遠くへの熱の広がりを抑え、温度上昇を下げる。特性長より大きなデバイスほど効果が大きい。

## 実際の評価

実際のデバイスは球ではなく、熱は電極の配線や頭蓋骨にも流れる。デバイスの中でも、消費の大きい部分（無線の送信回路など）に熱が集中する。また、2 項の無線給電では、組織そのものが電磁場を吸収して発熱する分も加わる。実際の評価には、デバイスの形と組織の性質を入れた数値計算と、動物実験での温度の測定（Kim ら、2007 など）が使われる。

いずれにしても、温度上昇の制約は、チャネル数・処理・通信に使える**電力の予算**として、7 章のシステム設計を縛ることになる。
