---
id: mn.membrane.01
title: イオン濃度勾配とネルンスト電位
field: mn
level: ub
estimated_minutes: 60
objectives:
  - 膜電位の符号の約束（内側の電位 − 外側の電位）を説明できる
  - ボルツマン分布と電気拡散の釣り合いの 2 通りでネルンスト式を導出できる
  - 与えられた濃度と温度から K⁺・Na⁺・Cl⁻・Ca²⁺ の平衡電位を計算できる
prerequisites: [chem.diffusion, phys.boltzmann, phys.electrostatics]
teaches: [mn.ion-gradient, mn.nernst]
references:
  - ref: ref.gerstner-2014
  - ref: ref.hille-ion-channels
resume: |
  - 膜電位 $V = \phi_{\mathrm{in}} - \phi_{\mathrm{out}}$。静止状態では $V<0$。
  - 1 種類のイオンだけが膜を通れるとき、正味の流れが 0 になる電位がネルンスト電位：
    $E = \dfrac{RT}{zF}\ln\dfrac{c_{\mathrm{out}}}{c_{\mathrm{in}}}$
  - 37 °C で $RT/F \approx 26.7$ mV。外液濃度が 10 倍になると $E$ は 1 価イオンで約 61.5 mV 変わる。
  - 哺乳類の例示値：$E_\mathrm{K}\approx -89$ mV、$E_\mathrm{Na}\approx +61$ mV、$E_\mathrm{Cl}\approx -64$ mV。
problems: [p.mn.membrane.0001]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-08
  reviewed_by: reviewer
  checks:
    - checks/mn/test_membrane.py::test_nernst_from_boltzmann
    - checks/mn/test_membrane.py::test_nernst_from_zero_flux
    - checks/mn/test_membrane.py::test_nernst_example_values
    - checks/mn/test_membrane.py::test_nernst_is_linear_in_log_concentration
    - checks/mn/test_membrane.py::test_lecture_numbers_misc
  notes: AI の補助で執筆。自動検算を通過し、2026-12-08 に通読担当が通読した（docs/reviews/mn-ch01.md）。
authoring:
  by: ai-assisted
---

## 膜電位とは何か

神経細胞の細胞膜は厚さ数 nm の脂質二重層で、イオンをほとんど通さない。膜にはイオンを選んで通すチャネルがあり、膜の内外ではイオン濃度が大きく異なる。濃度の非対称と、イオンの種類による通しやすさの違い（選択的透過性）の 2 つがそろって、膜をはさむ電位差が生まれる（どう生まれるかは、この項と次の項で式にする）。

:::definition[膜電位]
細胞内の電位 $\phi_{\mathrm{in}}$ と細胞外の電位 $\phi_{\mathrm{out}}$ の差

$$
V = \phi_{\mathrm{in}} - \phi_{\mathrm{out}}
$$

を膜電位と呼ぶ。細胞外を基準（0 V）にとるのが慣例で、静止状態の神経細胞では $V$ は負になる。
:::

符号の約束は文献によって異なることがある。とくに Hodgkin と Huxley の 1952 年の論文は静止電位からのずれを逆符号で定義しているので、古い文献を読むときは定義を必ず確かめる。

## イオン濃度の非対称

細胞内外の濃度差は、Na⁺/K⁺ ポンプなどの能動輸送が ATP を使って維持している。以下は哺乳類の神経細胞の典型的な**例示値**で、細胞の種類によって値は変わる。

| イオン | 細胞内 [mM] | 細胞外 [mM] |
| --- | --- | --- |
| K⁺ | 140 | 5 |
| Na⁺ | 15 | 145 |
| Cl⁻ | 10 | 110 |
| Ca²⁺ | 0.0001 | 2 |

K⁺ は内側に、Na⁺・Cl⁻・Ca²⁺ は外側に多い。

## ネルンスト電位の導出

膜が 1 種類のイオン（価数 $z$）だけを通すとする。濃度差によってイオンは濃度の低い側へ拡散しようとし、移動した電荷が電位差を作ってその拡散を押し戻す。2 つの効果が釣り合う電位がネルンスト電位である。

:::derivation[ボルツマン分布から]
電位 $\phi$ の場所にある価数 $z$ のイオン 1 mol のポテンシャルエネルギーは $zF\phi$ である（$F$ はファラデー定数）。

熱平衡では、イオンの濃度はボルツマン分布に従う。ここでは溶液を十分に薄い理想溶液とみなし、活量を濃度で置き換える。また、膜の内外でイオンの電位以外の環境（溶媒・温度）は同じとする。

$$
c(\phi) \propto \exp\!\left(-\frac{zF\phi}{RT}\right)
$$

膜の内外で比をとると、比例定数が消える。

$$
\frac{c_{\mathrm{in}}}{c_{\mathrm{out}}} = \exp\!\left(-\frac{zF(\phi_{\mathrm{in}}-\phi_{\mathrm{out}})}{RT}\right)
$$

両辺の対数をとり、$V=\phi_{\mathrm{in}}-\phi_{\mathrm{out}}$ について解く。

$$
E = \frac{RT}{zF}\ln\frac{c_{\mathrm{out}}}{c_{\mathrm{in}}}
$$

これがネルンスト式で、$E$ をそのイオンの平衡電位（反転電位）と呼ぶ。
:::

同じ式は、拡散と電場による流れの釣り合いからも得られる。こちらの見方は次の項の GHK 式につながる。

:::derivation[電気拡散の釣り合いから]
膜を横切る方向を $x$ とする。濃度勾配による拡散（フィックの法則）と電場によるドリフトを合わせた流束はネルンスト・プランク式で表される。

$$
J = -D\left(\frac{dc}{dx} + \frac{zF}{RT}\,c\,\frac{d\phi}{dx}\right)
$$

平衡では $J=0$ なので、かっこの中が 0 になる。$c>0$ で割る。

$$
\frac{d\ln c}{dx} = -\frac{zF}{RT}\frac{d\phi}{dx}
$$

内側（$\phi_{\mathrm{in}}, c_{\mathrm{in}}$）から外側（$\phi_{\mathrm{out}}, c_{\mathrm{out}}$）まで積分する。

$$
\ln\frac{c_{\mathrm{out}}}{c_{\mathrm{in}}} = -\frac{zF}{RT}(\phi_{\mathrm{out}}-\phi_{\mathrm{in}}) = \frac{zF}{RT}V
$$

$V$ について解くと、ボルツマン分布から得た式と一致する。拡散係数 $D$ は結果に現れない。
:::

$D$ が消えることは、ネルンスト電位が膜の通しやすさに依らない熱力学的な量であることを示している。

:::established
ネルンスト電位は、そのイオンだけが膜を通る場合の平衡条件である。チャネルの種類や透過の仕組みには依らない。複数のイオンが同時に通る静止状態は平衡ではなく、ポンプが維持する定常状態である（次の項）。
:::

## 数値の目安

37 °C（310.15 K）では

$$
\frac{RT}{F} \approx 26.7\ \mathrm{mV}
$$

である。上の表の例示値を代入すると次のようになる。

:::example[哺乳類の神経細胞]
- $E_\mathrm{K} = 26.7\,\ln(5/140) \approx -89$ mV
- $E_\mathrm{Na} = 26.7\,\ln(145/15) \approx +61$ mV
- $E_\mathrm{Cl}$：$z=-1$ なので $E_\mathrm{Cl} = -26.7\,\ln(110/10) \approx -64$ mV
- $E_\mathrm{Ca}$：$z=2$ なので $E_\mathrm{Ca} = 13.4\,\ln(2/0.0001) \approx +132$ mV
:::

静止膜電位（およそ −60〜−70 mV）は $E_\mathrm{K}$ に近いが一致しない。この差は、静止状態でも K⁺ 以外のイオンが少し膜を通ることから生じる。

:::experiment[外液の K⁺ 濃度を変える]
外液の K⁺ 濃度 $[\mathrm{K}^+]_{\mathrm{out}}$ を変えて静止膜電位を測る実験を考える。膜が K⁺ だけを通すなら、ネルンスト式から $V$ は $\ln[\mathrm{K}^+]_{\mathrm{out}}$ の一次関数（傾き $RT/F$ の直線）になり、37 °C では 10 倍ごとに

$$
\frac{RT}{F}\ln 10 \approx 61.5\ \mathrm{mV}
$$

変化するはずである。実際の神経細胞では、$[\mathrm{K}^+]_{\mathrm{out}}$ が高いときはこの直線に近く、低いときは直線から外れる。外れ方から、静止状態の Na⁺ の透過を見積もることができる（次の項の GHK 式）。
:::

## 実装

:::implementation[平衡電位の計算]
```python
import numpy as np

R = 8.314462618      # 気体定数 [J/(mol K)]
F = 96485.33212      # ファラデー定数 [C/mol]

def nernst(z, c_out, c_in, temp_c=37.0):
    """ネルンスト電位 [mV]。濃度の単位はそろっていればよい。"""
    T = temp_c + 273.15
    return 1000 * R * T / (z * F) * np.log(c_out / c_in)

ions = {"K+": (1, 5, 140), "Na+": (1, 145, 15), "Cl-": (-1, 110, 10), "Ca2+": (2, 2, 1e-4)}
for name, (z, c_out, c_in) in ions.items():
    print(f"{name:5s} E = {nernst(z, c_out, c_in):7.1f} mV")
```
:::

温度を 6.3 °C（Hodgkin と Huxley が実験したヤリイカ巨大軸索の温度）に変えると、$RT/F$ は約 24.1 mV に下がり、同じ濃度比でも平衡電位の絶対値が小さくなる。
