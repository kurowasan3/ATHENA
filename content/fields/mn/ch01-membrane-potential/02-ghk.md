---
id: mn.membrane.02
title: GHK 式と静止膜電位
field: mn
level: ub
estimated_minutes: 75
objectives:
  - 定電場近似のもとでネルンスト・プランク式を解き、GHK 電流式を導出できる
  - 正味の電流が 0 になる条件から GHK 電位式を導出できる
  - GHK 電位式がネルンスト式を特別な場合として含むことを示せる
  - 静止膜電位が平衡ではなく定常状態であることを説明できる
prerequisites: [mn.nernst, chem.diffusion]
teaches: [mn.ghk]
references:
  - ref: ref.goldman-1943
  - ref: ref.hodgkin-katz-1949
  - ref: ref.hille-ion-channels
resume: |
  - 定電場近似：膜内の電場を一定とみなす。
  - GHK 電流式（$u = zFV/RT$、$P$ は透過係数）：
    $I = zF\,P\,u\,\dfrac{c_{\mathrm{in}} - c_{\mathrm{out}}e^{-u}}{1-e^{-u}}$
  - K⁺・Na⁺・Cl⁻ の電流の和が 0 になる電位（GHK 電位式）：
    $V = \dfrac{RT}{F}\ln\dfrac{P_\mathrm{K}[\mathrm{K}]_o + P_\mathrm{Na}[\mathrm{Na}]_o + P_\mathrm{Cl}[\mathrm{Cl}]_i}{P_\mathrm{K}[\mathrm{K}]_i + P_\mathrm{Na}[\mathrm{Na}]_i + P_\mathrm{Cl}[\mathrm{Cl}]_o}$
  - 1 種類だけが透過するとネルンスト式に戻る。静止電位は透過係数の重み付きで決まる定常状態。
problems: []
papers:
  - doi: 10.1085/jgp.27.1.37
    citation: "Goldman DE (1943) Potential, impedance, and rectification in membranes. J Gen Physiol 27(1): 37–60"
  - doi: 10.1113/jphysiol.1949.sp004310
    citation: "Hodgkin AL, Katz B (1949) The effect of sodium ions on the electrical activity of the giant axon of the squid. J Physiol 108(1): 37–77"
simulations: []
verification:
  level: L1
  checked_on: 2026-12-08
  reviewed_by: reviewer
  checks:
    - checks/mn/test_membrane.py::test_ghk_current_from_constant_field
    - checks/mn/test_membrane.py::test_ghk_voltage_is_zero_current
    - checks/mn/test_membrane.py::test_ghk_reduces_to_nernst
    - checks/mn/test_membrane.py::test_ghk_squid_example
    - checks/mn/test_membrane.py::test_np_with_constant_field_gives_linear_ode
    - checks/mn/test_membrane.py::test_ghk_current_numeric_for_negative_u
    - checks/mn/test_membrane.py::test_ghk_current_limit_at_zero_voltage
    - checks/mn/test_membrane.py::test_ghk_current_zero_at_nernst_and_rectifies
    - checks/mn/test_membrane.py::test_ghk_chloride_rewrite
    - checks/mn/test_membrane.py::test_ghk_voltage_symbolic
  notes: AI の補助で執筆。自動検算を通過し、2026-12-08 に通読担当が通読した（docs/reviews/mn-ch01.md）。
authoring:
  by: ai-assisted
---

## 静止膜電位は平衡ではない

前の項では、1 種類のイオンだけが膜を通る場合の平衡を考えた。実際の静止膜は K⁺ をよく通し、Na⁺ と Cl⁻ も少し通す。このとき 1 つの電位ですべてのイオンを同時に平衡にすることはできない。

静止状態で成り立っているのは「各イオンの流れは 0 ではないが、電流の合計が 0」という条件である。流れ続けるイオンによって濃度差は少しずつ崩れるが、ポンプがそれを補うので濃度は一定に保たれる。つまり静止膜電位は熱平衡ではなく、エネルギーを使って保たれる定常状態である。

なお、Na⁺/K⁺ ポンプは 1 回の動作で 3 個の Na⁺ を外へ、2 個の K⁺ を内へ運ぶので、それ自体も小さな外向き電流になる。以下の GHK 電位式は、チャネルを通る受動的な電流だけの和を 0 とおいたもので、ポンプの電流は小さいとして無視している。

正味の電流が 0 になる電位を求めるには、各イオンの電流を膜電位の関数として知る必要がある。Goldman（1943）は膜内の電場を一定とみなす近似でこれを求め、Hodgkin と Katz（1949）が神経の静止電位と活動電位の解釈に使った。

## GHK 電流式の導出

:::definition[定電場近似]
厚さ $L$ の膜の中で、電位が直線的に変化すると仮定する。内側を $x=0$、外側を $x=L$ にとると

$$
\phi(x) = V\left(1 - \frac{x}{L}\right), \qquad \frac{d\phi}{dx} = -\frac{V}{L}
$$

となる（外側の電位を 0 とした）。
:::

:::derivation[ネルンスト・プランク式を解く]
外向きの流束を $J$ とすると、ネルンスト・プランク式は

$$
J = -D\left(\frac{dc}{dx} + \frac{zF}{RT}\,c\,\frac{d\phi}{dx}\right)
$$

である。$u = zFV/RT$ とおき、定電場近似を代入する。

$$
\frac{dc}{dx} - \frac{u}{L}\,c = -\frac{J}{D}
$$

定常状態では $J$ は $x$ に依らない定数なので、これは $c(x)$ についての 1 階線形微分方程式である。両辺に $e^{-ux/L}$ をかけると左辺が全微分になる。

$$
\frac{d}{dx}\left(c\,e^{-ux/L}\right) = -\frac{J}{D}\,e^{-ux/L}
$$

膜の両端の濃度は、水溶液側の濃度に分配係数 $\beta$ をかけたものとする：$c(0)=\beta c_{\mathrm{in}}$、$c(L)=\beta c_{\mathrm{out}}$。$0$ から $L$ まで積分する。

$$
\beta c_{\mathrm{out}}e^{-u} - \beta c_{\mathrm{in}} = -\frac{J}{D}\cdot\frac{L}{u}\left(1-e^{-u}\right)
$$

$J$ について解き、透過係数 $P = D\beta/L$ を使って書き直す。

$$
J = P\,u\,\frac{c_{\mathrm{in}} - c_{\mathrm{out}}e^{-u}}{1 - e^{-u}}
$$

電流密度は $I = zFJ$ なので、GHK 電流式

$$
I = zF\,P\,u\,\frac{c_{\mathrm{in}} - c_{\mathrm{out}}e^{-u}}{1 - e^{-u}}
$$

を得る。
:::

$V = 0$（$u = 0$）では分子と分母がともに 0 になるが、極限は有限で、$u/(1-e^{-u}) \to 1$ から $I = zFP\,(c_{\mathrm{in}} - c_{\mathrm{out}})$ となる。膜の両側の電位が等しいので、純粋な拡散の流れだけが残る。

$V = E$（ネルンスト電位）のとき $c_{\mathrm{out}}e^{-u} = c_{\mathrm{in}}$ となり $I=0$ である。また、この電流と電圧の関係は直線ではない。内外の濃度が違うと、電流が流れやすい向きが生じる（整流）。

## GHK 電位式の導出

:::derivation[電流の合計を 0 にする]
K⁺・Na⁺（$z=+1$）と Cl⁻（$z=-1$）を考え、$v = FV/RT$ とおく。

K⁺ と Na⁺ の電流は $u=v$ として

$$
I_\mathrm{K} = F P_\mathrm{K}\, v\, \frac{[\mathrm{K}]_i - [\mathrm{K}]_o e^{-v}}{1-e^{-v}}
$$

（Na⁺ も同じ形）。Cl⁻ は $z=-1$、$u=-v$ なので

$$
I_\mathrm{Cl} = F P_\mathrm{Cl}\, v\, \frac{[\mathrm{Cl}]_i - [\mathrm{Cl}]_o e^{v}}{1-e^{v}}
$$

分子と分母に $-e^{-v}$ をかけて、他の 2 つと分母をそろえる。

$$
I_\mathrm{Cl} = F P_\mathrm{Cl}\, v\, \frac{[\mathrm{Cl}]_o - [\mathrm{Cl}]_i e^{-v}}{1-e^{-v}}
$$

3 つの電流の和を 0 にすると、共通の因子 $Fv/(1-e^{-v})$ が消える。

$$
\begin{aligned}
&P_\mathrm{K}\left([\mathrm{K}]_i - [\mathrm{K}]_o e^{-v}\right) \\
&\quad + P_\mathrm{Na}\left([\mathrm{Na}]_i - [\mathrm{Na}]_o e^{-v}\right) \\
&\quad + P_\mathrm{Cl}\left([\mathrm{Cl}]_o - [\mathrm{Cl}]_i e^{-v}\right) = 0
\end{aligned}
$$

$e^{-v}$ について解き、対数をとる。

$$
V = \frac{RT}{F}\ln\frac{P_\mathrm{K}[\mathrm{K}]_o + P_\mathrm{Na}[\mathrm{Na}]_o + P_\mathrm{Cl}[\mathrm{Cl}]_i}{P_\mathrm{K}[\mathrm{K}]_i + P_\mathrm{Na}[\mathrm{Na}]_i + P_\mathrm{Cl}[\mathrm{Cl}]_o}
$$

これが GHK 電位式である。陰イオンの Cl⁻ だけ、内外の濃度が分子と分母で入れ替わる。
:::

$P_\mathrm{Na} = P_\mathrm{Cl} = 0$ とすると、右辺は $\frac{RT}{F}\ln([\mathrm{K}]_o/[\mathrm{K}]_i) = E_\mathrm{K}$ になり、ネルンスト式に戻る。一般には、静止膜電位は透過係数の大きいイオンの平衡電位に近づく。

:::example[ヤリイカ巨大軸索]
透過係数の比を、Hodgkin と Katz（1949）が静止状態について示した $P_\mathrm{K}:P_\mathrm{Na}:P_\mathrm{Cl} = 1:0.04:0.45$ とする。濃度は例示値として、K⁺ が内 400・外 20、Na⁺ が内 50・外 440、Cl⁻ が内 40・外 560（いずれも mM）を使う。6.3 °C では $RT/F \approx 24.1$ mV なので

$$
\begin{aligned}
V &= 24.1\,\ln\frac{20 + 0.04\times 440 + 0.45\times 40}{400 + 0.04\times 50 + 0.45\times 560} \\
&\approx -59\ \mathrm{mV}
\end{aligned}
$$

となる。同じ条件で $E_\mathrm{K} \approx -72$ mV なので、Na⁺ と Cl⁻ のわずかな透過によって静止電位が $E_\mathrm{K}$ から十数 mV 上がることがわかる。

3 章の Hodgkin–Huxley モデルは $E_\mathrm{K} = -77$ mV を使う。これは Hodgkin と Huxley が測定から決めた値で、ここで使った例示の濃度から計算した値とは少し違う。
:::

:::experiment[活動電位の頂点と外液 Na⁺]
Hodgkin と Katz（1949）は、外液の Na⁺ 濃度を下げると活動電位の頂点が下がることを示した。GHK 電位式の見方では、興奮時に $P_\mathrm{Na}$ が一時的に $P_\mathrm{K}$ を大きく上回り、膜電位が $E_\mathrm{Na}$ に近づくと解釈できる。この「ナトリウム仮説」は、3 章の電位固定実験で直接確かめられる。
:::

:::established
GHK 式は定電場と、イオンどうしが互いに影響しないこと（独立性）を仮定した近似である。Goldman 自身、人工膜のデータとの一致は桁が合う程度にとどまる一方、ヤリイカ巨大軸索の膜電位のデータとはよく一致すると述べている。静止電位の濃度依存性をよく説明するため、透過係数の比を見積もる標準的な道具として使われている。
:::

## 実装

:::implementation[GHK 電位式]
```python
import numpy as np

R, F = 8.314462618, 96485.33212

def ghk_voltage(p, c_in, c_out, temp_c):
    """GHK 電位 [mV]。p, c_in, c_out は "K", "Na", "Cl" をキーとする辞書。"""
    rt_f = 1000 * R * (temp_c + 273.15) / F
    num = p["K"] * c_out["K"] + p["Na"] * c_out["Na"] + p["Cl"] * c_in["Cl"]
    den = p["K"] * c_in["K"] + p["Na"] * c_in["Na"] + p["Cl"] * c_out["Cl"]
    return rt_f * np.log(num / den)

p = {"K": 1.0, "Na": 0.04, "Cl": 0.45}
c_in = {"K": 400, "Na": 50, "Cl": 40}
c_out = {"K": 20, "Na": 440, "Cl": 560}
print(f"静止電位 {ghk_voltage(p, c_in, c_out, 6.3):.1f} mV")

# Na+ の透過を大きくすると E_Na に近づく
p_active = {"K": 1.0, "Na": 20.0, "Cl": 0.45}
print(f"P_Na を増やした場合 {ghk_voltage(p_active, c_in, c_out, 6.3):.1f} mV")
```
:::
