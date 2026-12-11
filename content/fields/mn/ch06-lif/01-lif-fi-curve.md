---
id: mn.lif.01
title: LIF モデルと f-I 曲線
field: mn
level: ua
estimated_minutes: 55
objectives:
  - LIF モデルを、受動膜の式に「閾値とリセット」を足したものとして説明できる
  - 一定電流のときの発火間隔を解析的に求め、f-I 曲線を描ける
  - レオベースの近くと強い電流のときの f-I 曲線の形を、式から読み取れる
prerequisites: [mn.passive-membrane]
teaches: [mn.lif-model, mn.fi-curve]
references:
  - ref: ref.gerstner-2014
  - ref: ref.dayan-abbott-2001
resume: |
  - LIF：$\tau_m\,dV/dt = -(V - E_L) + R_\mathrm{in} I$。$V$ が $V_\mathrm{th}$ に達したらスパイクとし、$V_\mathrm{reset}$ に戻して $t_\mathrm{ref}$ だけ止める。
  - 発火間隔 $T = t_\mathrm{ref} + \tau_m \ln\dfrac{V_\infty - V_\mathrm{reset}}{V_\infty - V_\mathrm{th}}$（$V_\infty = E_L + R_\mathrm{in} I$）。レオベースは $I_\mathrm{rh} = (V_\mathrm{th} - E_L)/R_\mathrm{in}$。
  - 既定値（$\tau_m = 10$ ms、$R_\mathrm{in} = 10$ MΩ、閾値まで 15 mV、$t_\mathrm{ref} = 2$ ms）で $I_\mathrm{rh} = 1.5$ nA、2 nA で約 63.0 Hz。
  - レオベースの直上では頻度が対数的にしか 0 に近づかず、傾きは無限大。強い電流では $1/t_\mathrm{ref}$ に飽和する。
problems: [p.mn.lif.0001, p.mn.lif.0002, p.mn.lif.0005]
papers: []
simulations: [sim.lif]
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_lif.py::test_isi_formula_symbolic
    - checks/mn/test_lif.py::test_rheobase_and_reference_rates
    - checks/mn/test_lif.py::test_logarithmic_onset_near_rheobase
    - checks/mn/test_lif.py::test_high_current_asymptotes
    - checks/mn/test_lif.py::test_tref_matters_at_high_rates_only
    - checks/mn/test_lif.py::test_reset_above_rest_shortens_isi
    - checks/mn/test_lif.py::test_fi_slope_at_2nA
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch06.md）。
authoring:
  by: ai-assisted
---

## なぜ活動電位の形を捨てるのか

HH モデル（3 章）は活動電位の形を正確に再現する。しかし多くの問題では、知りたいのは「いつスパイクが出たか」だけである。神経細胞どうしは、スパイクの時刻を通して情報をやりとりするからだ。数千個の細胞からなる回路を調べるとき、1 個ずつ 4 変数の HH を解くのは重い。

そこで活動電位そのものは計算せず、「膜電位がある値に達したらスパイクが出た」と決めてしまう。閾値に達するまでの膜は、2 章の受動膜として扱う。これが **LIF（leaky integrate-and-fire）モデル**である。「漏れ（leaky）のある積分器が、閾値で発火する（integrate-and-fire）」という意味の名前だ。

:::definition[LIF モデル]
$V < V_\mathrm{th}$ のあいだ

$$
\tau_m \frac{dV}{dt} = -(V - E_L) + R_\mathrm{in}\, I(t)
$$

に従い、$V$ が閾値 $V_\mathrm{th}$ に達した時刻をスパイクとする。その直後に $V$ を $V_\mathrm{reset}$ に戻し、不応期 $t_\mathrm{ref}$ のあいだそのまま保つ。

$\tau_m$ は膜時定数、$R_\mathrm{in}$ は入力抵抗、$E_L$ は静止膜電位である。
:::

閾値より下の式は、2 章の受動膜の式そのものである。新しいのは「閾値・リセット・不応期」という 3 つの規則だけで、これが活動電位の代わりをする。

この章では、公開中の LIF シミュレーションと同じ値を既定値として使う。

| 記号 | 値 | 意味 |
| --- | --- | --- |
| $\tau_m$ | 10 ms | 膜時定数 |
| $R_\mathrm{in}$ | 10 MΩ | 入力抵抗 |
| $E_L$ | −65 mV | 静止膜電位 |
| $V_\mathrm{th}$ | −50 mV | 閾値 |
| $V_\mathrm{reset}$ | −65 mV | リセット電位（$E_L$ と同じ） |
| $t_\mathrm{ref}$ | 2 ms | 不応期 |

単位は MΩ × nA = mV になるので、$R_\mathrm{in} I$ はそのまま「定常状態で何 mV 上がるか」を表す。

## 一定電流のときの発火間隔

電流 $I$ が一定なら、閾値より下では線形の 1 階微分方程式なので、解析的に解ける。

:::derivation[発火間隔の公式]
$V_\infty = E_L + R_\mathrm{in} I$ とおくと、$V(0) = V_\mathrm{reset}$ から出発した解は

$$
V(t) = V_\infty + (V_\mathrm{reset} - V_\infty)\, e^{-t/\tau_m}
$$

である。$V$ は $V_\infty$ に向かって指数関数的に近づく。

- $V_\infty \le V_\mathrm{th}$ なら、$V$ は閾値に届かず、発火しない。
- $V_\infty > V_\mathrm{th}$ なら、$V(t^\ast) = V_\mathrm{th}$ を解いて

$$
t^\ast = \tau_m \ln \frac{V_\infty - V_\mathrm{reset}}{V_\infty - V_\mathrm{th}}
$$

で閾値に達する。

スパイクのあと不応期 $t_\mathrm{ref}$ を経て、また $V_\mathrm{reset}$ から同じことが繰り返される。したがって発火間隔と発火頻度は

$$
T(I) = t_\mathrm{ref} + \tau_m \ln \frac{V_\infty - V_\mathrm{reset}}{V_\infty - V_\mathrm{th}}, \qquad f(I) = \frac{1}{T(I)}
$$

となる。
:::

発火が始まる境目は $V_\infty = V_\mathrm{th}$、つまり

$$
I_\mathrm{rh} = \frac{V_\mathrm{th} - E_L}{R_\mathrm{in}}
$$

である。これを**レオベース**（基電流）という。既定値では $15\ \mathrm{mV} / 10\ \mathrm{M\Omega} = 1.5$ nA になる。

:::example[既定値での発火頻度]
2 nA では $V_\infty = -45$ mV。閾値までの距離は 5 mV、リセット電位からは 20 mV なので

$$
T = 2 + 10 \ln\frac{20}{5} = 2 + 13.86 = 15.86\ \mathrm{ms}
$$

で、発火頻度は約 63.0 Hz になる。同じ式から、いくつかの電流での値は次のとおり。

| 電流 | 1.6 nA | 2 nA | 3 nA | 5 nA | 20 nA |
| --- | --- | --- | --- | --- | --- |
| 発火頻度 | 33.6 Hz | 63.0 Hz | 112.0 Hz | 179.6 Hz | 約 360 Hz |
:::

入力電流と発火頻度の関係 $f(I)$ を **f-I 曲線**という。実験でも、細胞に段階的に電流を注入して f-I 曲線を測ることが多い。LIF の f-I 曲線は、上の式 1 本で全体が決まる。

## レオベースの近く：対数的な立ち上がり

レオベースのすぐ上では、$V_\infty$ が閾値をわずかに越えるだけなので、閾値にたどり着くまでに長い時間がかかる。どのくらい長いかを式で見る。

:::derivation[レオベース直上の発火頻度]
話を簡単にするため $t_\mathrm{ref} = 0$、$V_\mathrm{reset} = E_L$ とする。$I = I_\mathrm{rh}(1 + e)$（$e$ は小さな正の数）とおくと、$V_\infty - E_L = (V_\mathrm{th} - E_L)(1 + e)$ なので

$$
f = \frac{1}{\tau_m \ln\dfrac{1 + e}{e}} \approx \frac{1}{\tau_m \ln(1/e)}
$$

となる。
:::

$e \to 0$ で $f \to 0$ だが、近づき方は $1/\ln(1/e)$ と非常に遅い。既定値（$\tau_m = 10$ ms）で計算すると次のようになる。

- レオベースより 1 % 強い電流：約 21.7 Hz
- 0.01 % 強い電流：まだ約 10.9 Hz

f-I 曲線の傾き $df/dI$ は、レオベースで無限大になる。

5 章で見たように、発火が頻度 0 から連続に始まる細胞はクラス I に分類される。この意味で LIF もクラス I である。ただし、典型的なクラス I のモデル（SNIC 分岐をもつ Morris–Lecar など）では、立ち上がりは $\sqrt{I - I_\mathrm{rh}}$ の形をとる。LIF の対数的な立ち上がりはこれとは違い、閾値とリセットという人工的な規則から生じる。実際の細胞の f-I 曲線をレオベースの近くまで LIF で再現しようとすると、この違いが表に出る。

## 強い電流：直線と飽和

電流を強くすると、閾値までの時間 $t^\ast$ は短くなっていく。

:::derivation[強い電流での漸近形]
$t_\mathrm{ref} = 0$、$V_\mathrm{reset} = E_L$、$\Delta V = V_\mathrm{th} - E_L$ とする。$x = 1/I$ の小さいところで展開すると

$$
f = \frac{1}{\tau_m \ln\dfrac{R_\mathrm{in} I}{R_\mathrm{in} I - \Delta V}} \approx \frac{R_\mathrm{in} I}{\tau_m\, \Delta V} - \frac{1}{2\tau_m}
$$

となる。
:::

不応期がなければ、f-I 曲線は強い電流で直線に近づく。このとき膜はほとんど「漏れ」を感じず、電流を積分するだけの素子として振る舞う。

実際には不応期があるので、発火間隔は $t_\mathrm{ref}$ より短くなれない。発火頻度は $1/t_\mathrm{ref}$ で頭打ちになる。既定値では上限 500 Hz で、20 nA で約 360 Hz、100 nA で約 465 Hz となる。

不応期の効果は、発火間隔が $t_\mathrm{ref}$ と同じくらいまで短くなって初めて大きくなる。

| 電流 | 不応期なし | $t_\mathrm{ref} = 2$ ms |
| --- | --- | --- |
| 2 nA | 72.1 Hz | 63.0 Hz |
| 20 nA | 約 1283 Hz | 約 360 Hz |

## パラメータを変えると何が変わるか

f-I 曲線の公式から、各パラメータの役割を読み取れる。

- **レオベース**を決めるのは、閾値までの距離 $V_\mathrm{th} - E_L$ と入力抵抗 $R_\mathrm{in}$ だけである。膜時定数 $\tau_m$ にも $V_\mathrm{reset}$ にもよらない。
- **膜時定数** $\tau_m$ は時間の尺度を決める。発火間隔のうち不応期を除いた部分 $t^\ast$ は $\tau_m$ に比例する。
- **リセット電位**を上げると、閾値まで戻る距離が短くなり、発火は速くなる。$V_\mathrm{reset} = -55$ mV にすると、レオベースは 1.5 nA のまま、2 nA での発火頻度は 63.0 Hz から 112.0 Hz に上がる。

2 nA で f-I 曲線の傾きを数値で求めると、約 59.6 Hz/nA になる。入力が 0.1 nA 変わると、発火頻度は約 6 Hz 変わる勘定である。

:::implementation[f-I 曲線を描く]
```python
import numpy as np

tau, R, EL, Vth, Vr, tref = 10.0, 10.0, -65.0, -50.0, -65.0, 2.0

def rate(I):
    """一定電流 I [nA] での発火頻度 [Hz]。"""
    vinf = EL + R * I
    if vinf <= Vth:
        return 0.0
    T = tref + tau * np.log((vinf - Vr) / (vinf - Vth))
    return 1000.0 / T

for I in [1.4, 1.6, 2.0, 3.0, 5.0]:
    print(f"{I:4.1f} nA -> {rate(I):6.1f} Hz")
```
:::

シミュレーションでは、入力電流を少しずつ変えて発火頻度を数え、この公式の値と比べられる。レオベースのすぐ上では、刺激時間内にスパイクが 1 本も出ないこともある。発火間隔が刺激時間より長くなるからで、公式と食い違って見えるときは、まず刺激時間を確かめるとよい。

## LIF が捨てたもの

LIF は「閾値より下は受動膜」と割り切ったモデルである。そのため、次のような性質は再現しない。

- **活動電位の形と幅**：スパイクは時刻だけの出来事として扱う。
- **閾値のゆらぎ**：実際の細胞の閾値は、直前の膜電位の動きや Na⁺ チャネルの不活性化の状態で変わる（3 章）。LIF の閾値は固定である。
- **発火頻度の適応**：一定電流を流し続けても、LIF の発火間隔は一定のままである。実際の多くの細胞では、間隔がしだいに延びる（2 項）。
- **共鳴やバースト発火**：閾値より下に振動の仕組みがないので、これらは出ない。

こうした性質が必要なときは、指数関数型 IF（閾値付近の Na⁺ 電流の立ち上がりを指数関数で表す）や、次の項で扱う適応電流つきのモデルに拡張する。それでも LIF は、解析的に扱えること、多数の細胞を軽く計算できることから、回路のモデルの出発点として広く使われている。
