---
id: ec.wireless.02
title: 無線電力伝送
field: ec
level: ua
estimated_minutes: 45
objectives:
  - 共振させた 2 つのコイルによる電力伝送の効率を、結合係数と Q 値から導ける
  - 効率を最大にする負荷の値を求められる
  - 周波数・コイルの大きさ・組織による損失の兼ね合いを説明できる
prerequisites: [phys.circuits, ec.frequency-response]
teaches: [ec.wireless-power]
references:
  - ref: ref.jow-ghovanloo-2007
  - ref: ref.horowitz-hill
resume: |
  - 2 つのコイルを同じ周波数で共振させ、2 次側の電流が 1 次側に反射する抵抗 (ωM)²/(R₂ + R_L) で電力を受け渡す。
  - 効率 $\eta = \frac{x}{1 + a + x}\cdot\frac{a}{1 + a}$（$x = k^2Q_1Q_2$、$a = R_L/R_2$）。$a = \sqrt{1 + x}$ で最大 $x/(1 + \sqrt{1 + x})^2$。
  - x = 100 で 0.819、x = 0.04 で 0.0098。x ≫ 1 で約 $1 - 2/\sqrt x$、x ≪ 1 で約 $x/4$。
problems: [p.ec.wireless.0002]
papers:
  - doi: "10.1109/TBCAS.2007.913130"
    citation: "Jow U-M, Ghovanloo M. Design and optimization of printed spiral coils for efficient transcutaneous inductive power transmission. IEEE Transactions on Biomedical Circuits and Systems 1: 193–203 (2007)."
simulations: []
verification:
  level: L1
  checked_on: 2026-12-10
  reviewed_by: reviewer
  checks:
    - checks/ec/test_wireless.py::test_resonant_link_efficiency
    - checks/ec/test_wireless.py::test_link_efficiency_limits
  notes: AI の補助で執筆。自動検算を通過し、2026-12-10 に通読担当が通読した（docs/reviews/ec-ch07.md）。
authoring:
  by: ai-assisted
---

## 共振で結合を強める

神経工学 6 章 2 項で、誘導結合の効率の式を結果だけ示した。ここではそれを導く。

2 つのコイル（自己インダクタンス $L_1$、$L_2$、相互インダクタンス $M = k\sqrt{L_1L_2}$）の結合は、体内のコイルが小さく、距離もあるので弱い（$k$ は 0.01〜0.1 程度）。そのままでは、2 次側に誘起される電圧の大部分がコイル自身のリアクタンスで失われる。そこで、両方のコイルにコンデンサをつないで**同じ周波数で共振**させ、リアクタンスを打ち消す。

共振のとき、各コイルの回路に残るのは損失の抵抗 $R_1$、$R_2$ だけになる。コイルの良さは **Q 値** $Q = \omega L/R$ で表す。

## 効率の導出

:::derivation[共振結合の効率]
2 次側の回路（コイルの損失 $R_2$ と負荷 $R_L$）に流れる電流は、1 次側から見ると、**反射抵抗** $(\omega M)^2/(R_2 + R_L)$ として現れる。1 次側に供給した電力のうち、反射抵抗で消費される割合が 2 次側に渡り、そのうち $R_L/(R_2 + R_L)$ が負荷に届く。

$x = (\omega M)^2/(R_1R_2) = k^2Q_1Q_2$、$a = R_L/R_2$ とおくと

$$
\eta = \frac{x/(1 + a)}{1 + x/(1 + a)} \cdot \frac{a}{1 + a} = \frac{x}{1 + a + x}\cdot\frac{a}{1 + a}
$$

$a$ で微分して 0 とおくと $a = \sqrt{1 + x}$。このとき

$$
\eta_{\max} = \frac{x}{\left(1 + \sqrt{1 + x}\right)^2}
$$
:::

負荷を大きくしすぎると 2 次側に電流が流れず、小さくしすぎると 2 次側のコイルの損失が勝つ。その間に最適な負荷がある。

:::example[効率の目安]
- $x = 100$（たとえば $k = 0.1$、$Q = 100$ ずつ）：$\eta_{\max} = 0.819$。$x \gg 1$ では約 $1 - 2/\sqrt x = 0.8$
- $x = 0.04$（たとえば $k = 0.01$、$Q = 20$ ずつ）：$\eta_{\max} = 0.0098$。$x \ll 1$ では約 $x/4 = 0.01$
:::

$x = k^2Q_1Q_2$ が 1 を大きく超えるかどうかで、効率は桁違いに変わる。結合が弱い（$k$ が小さい）ときは、Q 値を高くして補う。

## 周波数・大きさ・組織

効率を上げるために、

- **周波数を上げる**：$Q = \omega L/R$ は周波数とともに上がる（ただし高い周波数では表皮効果などで $R$ も増える）
- **コイルを大きくする**：$k$ が上がる。体内のコイルの大きさには限りがある
- **位置を合わせる**：$k$ は距離・ずれ・傾きで急に下がる

が考えられるが、周波数を上げると**組織での損失**（電磁場のエネルギーが組織に吸収されて熱になる）が増える。組織に吸収される電力には安全基準（比吸収率 SAR など）があり、神経工学 6 章 3 項の発熱の予算とも合わせて、周波数は数百 kHz〜十数 MHz 程度が使われることが多い（未検証（文献））。

実際の設計では、コイルの形（巻き数、線の幅と間隔）を最適化して Q 値と結合を上げる（Jow と Ghovanloo、2007）。また、コイルの間の距離が変わっても受け取る電力が安定するように、体内側で電圧を整える回路（整流・安定化）や、体外側の出力を調整する帰還を加える。
