---
id: ec.lowpower.02
title: 電力と雑音のトレードオフ
field: ec
level: gr
estimated_minutes: 45
objectives:
  - 目標の入力換算雑音から、必要な電流と電力を計算できる
  - 電極の雑音があるとき、増幅器の雑音を下げる効果が頭打ちになることを示せる
  - 電源電圧を含めた効率（PEF）と、多チャネルでの電力の予算を説明できる
prerequisites: [ec.weak-inversion-design, ec.chopper]
teaches: [ec.power-noise-tradeoff]
references:
  - ref: ref.steyaert-sansen-1987
  - ref: ref.muller-2012
resume: |
  - $I = \mathrm{NEF}^2\cdot\pi U_T\cdot 4kT\cdot\mathrm{BW}/(2v^2)$：NEF 2.2・10 kHz で 1・2・3・4 µV に 32.6・8.14・3.62・2.04 µA。雑音を半分にするには電流 4 倍。
  - 電極の雑音 2.66 µV と 2 乗和すると、増幅器 1・2・3・4 µV で全体 2.84・3.33・4.01・4.80 µV。2 → 1 µV で電力 4 倍、全体は 15 % しか下がらない。
  - PEF = NEF²·V_DD：電源電圧を下げると効率が上がる（NEF 2.2 で 1.0 V なら 4.84、0.5 V なら 2.42）。
problems: [p.ec.lowpower.0002, p.ec.lowpower.0003, p.ec.lowpower.0004]
papers:
  - doi: "10.1109/JSSC.2011.2163552"
    citation: "Muller R, Gambini S, Rabaey JM. A 0.013 mm², 5 µW, DC-coupled neural signal acquisition IC with 0.5 V supply. IEEE Journal of Solid-State Circuits 47: 232–243 (2012)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ec/test_lowpower.py::test_current_for_noise_target
    - checks/ec/test_lowpower.py::test_diminishing_returns_with_electrode_noise
    - checks/ec/test_lowpower.py::test_pef
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ec-ch06.md）。
authoring:
  by: ai-assisted
---

## 雑音の目標から電力を決める

5 章 1 項の NEF の定義を、電流について解くと

$$
I = \mathrm{NEF}^2 \cdot \frac{\pi U_T \cdot 4kT \cdot \mathrm{BW}}{2\,v_{rms}^2}
$$

になる。回路の工夫で決まる NEF と、帯域 BW が決まれば、**目標の雑音 $v_{rms}$ から必要な電流が決まる**。

:::example[雑音の目標と電流（NEF 2.2、帯域 10 kHz、300 K）]
| 入力換算雑音 | 1 µV | 2 µV | 3 µV | 4 µV |
| --- | --- | --- | --- | --- |
| 必要な電流 | 32.6 µA | 8.14 µA | 3.62 µA | 2.04 µA |
| 1000 チャネルの電力（1.0 V） | 32.6 mW | 8.14 mW | 3.62 mW | 2.04 mW |
:::

電流は雑音の 2 乗に反比例するので、雑音を半分にするには 4 倍の電力が要る。神経工学 6 章 3 項で見たように、埋植デバイスで使える電力は数十 mW 程度より小さい。1000 チャネルで 1 µV を目指すと、増幅器だけで電力の予算を使い切ってしまう。

## 電極の雑音があると頭打ちになる

増幅器の雑音をいくら下げても、電極そのものの熱雑音（神経工学 2 章 3 項）や、遠くの細胞の活動（生物学的な背景雑音）は残る。独立な雑音は 2 乗和で合わさるので、

:::example[電極の雑音 2.66 µV と合わせた全体の雑音]
| 増幅器の雑音 | 1 µV | 2 µV | 3 µV | 4 µV |
| --- | --- | --- | --- | --- |
| 全体の雑音 | 2.84 µV | 3.33 µV | 4.01 µV | 4.80 µV |
:::

増幅器の雑音を 2 µV から 1 µV に下げると、電力は 4 倍になるが、全体の雑音は 3.33 µV から 2.84 µV へ 15 % しか下がらない。**増幅器の雑音を、電極などの避けられない雑音と同程度にする**のが、電力の点で合理的な目標になる（神経工学 4 章 1 項と同じ結論）。生物学的な背景雑音が大きければ、増幅器の雑音の目標はさらに緩められる。

## 電源電圧

電力は電流と電源電圧の積なので、電源電圧も下げたい。NEF に電源電圧を組み込んだ指標として、**電力効率係数**

$$
\mathrm{PEF} = \mathrm{NEF}^2 \cdot V_{DD}
$$

が使われる（Muller ら、2012 などで用いられている）。NEF 2.2 なら、1.0 V で 4.84、0.5 V で 2.42。

電源電圧を下げると、

- トランジスタを縦に積めなくなり、利得や信号の振れ幅がとれなくなる
- 電極の直流のずれ（神経工学 4 章 1 項）を扱える範囲が狭くなる

ので、回路の構成の工夫（デジタルの補助を使う、直流のずれをデジタルで補正する）とともに進められてきた。

## まとめ：低消費電力設計の指針

1. 雑音の目標を、電極と生物学的な雑音から決める（増幅器だけを過剰に低雑音にしない）
2. 入力のトランジスタは弱反転（IC ≲ 0.1）で、電流あたりの $g_m$ を最大にする（1 項）
3. 雑音に効かない部分の電流を絞り、NEF を下げる回路の工夫をする（5 章 1 項）
4. 低い周波数では 1/f 雑音を面積かチョッパで抑える（5 章 2・3 項）
5. 電源電圧を下げ、デジタルの処理は遅く低い電圧で動かす
6. 体内でデータを減らし、通信の電力を抑える（神経工学 7 章 2 項）
