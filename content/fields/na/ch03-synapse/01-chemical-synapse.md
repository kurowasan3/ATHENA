---
id: na.synapse.01
title: 化学シナプス
field: na
level: ub
estimated_minutes: 45
objectives:
  - 化学シナプスでの伝達の流れ（活動電位 → Ca²⁺ 流入 → 小胞の放出 → 受容体）を説明できる
  - 伝達物質が小胞単位で確率的に放出されること（量子仮説）を、二項モデルで表せる
  - 放出が Ca²⁺ 濃度に強く依存することを説明できる
prerequisites: [na.resting-potential-channels, math.probability]
teaches: [na.chemical-synapse]
references:
  - ref: ref.del-castillo-katz-1954
  - ref: ref.kandel-principles
resume: |
  - 活動電位が終末に届く → 電位依存性 Ca²⁺ チャネルが開く → Ca²⁺ が小胞の膜融合を引き起こす → 伝達物質が間隙に放出 → 後膜の受容体に結合。
  - 量子仮説：伝達物質は小胞 1 個分（量子）ずつ放出される。n = 10、p = 0.3、q = 0.5 mV の二項モデルで、平均 1.5 mV、標準偏差 0.72 mV、失敗 2.8 %。
  - 放出は Ca²⁺ 濃度のおよそ 4 乗に比例するとされ、Ca²⁺ が半分で 1/16。
problems: [p.na.synapse.0001, p.na.synapse.0002, p.na.synapse.0003]
papers:
  - doi: "10.1113/jphysiol.1954.sp005129"
    citation: "del Castillo J, Katz B. Quantal components of the end-plate potential. Journal of Physiology 124: 560–573 (1954)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/na/test_chemical_synapse.py::test_quantal_binomial
    - checks/na/test_chemical_synapse.py::test_quantal_parameters_from_moments
    - checks/na/test_chemical_synapse.py::test_calcium_cooperativity
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/na-ch03.md）。
authoring:
  by: ai-assisted
---

## 伝達の流れ

ニューロンどうしは、主に**化学シナプス**で情報を伝える。前の細胞（シナプス前）の軸索終末と、後の細胞（シナプス後）の膜の間には 20 nm 程度の**シナプス間隙**があり、電気信号は直接は渡らない。

1. 活動電位が軸索終末に届く
2. 終末の**電位依存性 Ca²⁺ チャネル**が開き、Ca²⁺ が流れ込む
3. Ca²⁺ が引き金になり、伝達物質を詰めた**シナプス小胞**が膜と融合して、中身を間隙に放出する（開口放出）
4. 伝達物質が間隙を拡散し、後膜の**受容体**に結合する
5. 受容体の働きで後膜の電位が変わる（2 項）
6. 伝達物質は分解されるか、取り込まれて除かれる（3 項）

この過程には 1 ms 程度の遅れ（シナプス遅延）がある。mn 8 章のシナプスのモデルは、この 4〜6 を数式で表したものである。

## 量子的な放出

del Castillo と Katz（1954）は、神経筋接合部で、後膜の電位変化が一定の大きさの単位（**量子**）の整数倍になることを見つけた。この単位が小胞 1 個分の伝達物質に当たる。

これを最も簡単に表すのが**二項モデル**である。シナプスに $n$ 個の放出部位があり、活動電位 1 回ごとに、各部位が独立に確率 $p$ で小胞を 1 個放出し、小胞 1 個が後膜に大きさ $q$ の電位変化を起こすとする。

:::example[二項モデル]
$n = 10$、$p = 0.3$、$q = 0.5$ mV なら

- 平均：$npq = 1.5$ mV
- 標準偏差：$q\sqrt{np(1-p)} = 0.72$ mV
- 失敗（1 個も放出されない）の確率：$(1-p)^n = 0.028$

10 万回のシミュレーションでも、平均 1.50 mV・標準偏差 0.73 mV・失敗 0.028 になる。
:::

同じ活動電位でも、シナプスの応答は毎回ばらつく。中枢のシナプスでは $p$ が小さいものも多く、伝達が失敗することも珍しくない。平均と分散を測れば、$n$・$p$・$q$ の一部を推定できる（たとえば $q$ と $n$ が既知なら $p = 1 - v/(mq)$）。この「シナプスは確率的」という性質が、mn 7 章のスパイク列のばらつきの一因にもなる。

## Ca²⁺ への強い依存

放出の確率は、終末に流れ込む Ca²⁺ の量に強く依存する。神経筋接合部などでの古典的な測定では、放出量は細胞外の Ca²⁺ 濃度のおよそ **4 乗**に比例するとされる（未検証（文献））。小胞の膜融合を起こすセンサーたんぱく質に、複数の Ca²⁺ が結合する必要があるためと考えられている。

:::example[Ca²⁺ 濃度と放出]
4 乗に比例するなら、Ca²⁺ が半分で放出は 1/16、2 倍で 16 倍。
:::

この急な依存性のため、終末の Ca²⁺ のわずかな変化（直前の活動の残り、調節性の入力）で、放出の確率は大きく変わる。mn 8 章 2 項の短期可塑性（促通と抑圧）は、この性質と小胞の枯渇から生じる。
