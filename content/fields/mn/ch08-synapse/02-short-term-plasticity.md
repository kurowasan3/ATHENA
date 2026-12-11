---
id: mn.synapse.02
title: 短期シナプス可塑性
field: mn
level: gr
estimated_minutes: 50
objectives:
  - 短期抑圧と短期促通を、伝達物質の資源と放出確率の変化として説明できる
  - Tsodyks–Markram 型のモデルを書き、規則的なスパイク列への定常応答を導ける
  - 抑圧のあるシナプスでは、発火頻度の情報が飽和することを式で示せる
prerequisites: [mn.synapse-model]
teaches: [mn.short-term-plasticity]
references:
  - ref: ref.tsodyks-markram-1997
  - ref: ref.dayan-abbott-2001
  - ref: ref.gerstner-2014
resume: |
  - 資源 $x$（放出可能な伝達物質の割合）がスパイクごとに $Ux$ だけ使われ、時定数 $\tau_\mathrm{rec}$ で 1 に回復する。
  - 規則的な頻度 $r$ での定常：$x_\mathrm{ss} = (1 - e^{-\Delta/\tau})/(1 - (1 - U)e^{-\Delta/\tau})$（$\Delta = 1/r$）。
  - $U = 0.5$、$\tau_\mathrm{rec} = 800$ ms：20 Hz で 2 発目は 0.53 倍、定常は 0.11 倍。
  - 1 秒あたりに伝わる量 $rUx_\mathrm{ss}$ は $1/\tau_\mathrm{rec}$ に飽和する（20 Hz で 1.14、100 Hz で 1.23、上限 1.25）。
  - 促通は放出確率 $u$ がスパイクごとに上がり、時定数 $\tau_f$ で戻ることで表す。
problems: [p.mn.synapse.0003]
papers: []
simulations: []
verification:
  level: L1
  checked_on: 2026-12-09
  reviewed_by: reviewer
  checks:
    - checks/mn/test_synapse.py::test_depression_steady_state_formula
    - checks/mn/test_synapse.py::test_depression_transmitted_rate_saturates
    - checks/mn/test_synapse.py::test_facilitation_train
  notes: AI の補助で執筆。自動検算を通過し、2026-12-09 に通読担当が通読した（docs/reviews/mn-ch08.md）。
authoring:
  by: ai-assisted
---

## シナプスの強さは一定ではない

1 項では、1 本のスパイクがいつも同じ大きさのコンダクタンスを生むとした。実際のシナプスでは、スパイクが続けて届くと応答の大きさが変わる。

- **短期抑圧**：続けて届くと、2 発目以降の応答が小さくなる。大脳皮質の錐体細胞どうしのシナプスに多い。
- **短期促通**：続けて届くと、2 発目以降の応答が大きくなる。錐体細胞から一部の抑制性細胞へのシナプスなどで見られる。

どちらも数十 ms〜数秒で元に戻る。長期増強（LTP）のように何時間も続く変化とは区別して、**短期可塑性**と呼ぶ。

主な原因はシナプス前の終末にある。

- 抑圧：放出できる状態にある伝達物質（シナプス小胞）が使われて減り、補充されるまで時間がかかる。
- 促通：スパイクで終末に入った Ca²⁺ が残っていると、次のスパイクで放出される確率が上がる。

## 抑圧のモデル

Tsodyks と Markram（1997）にならい、放出できる資源の割合を $x$（0〜1）で表す。

:::definition[短期抑圧のモデル]
スパイクとスパイクのあいだ、$x$ は時定数 $\tau_\mathrm{rec}$ で 1 に回復する。

$$
\frac{dx}{dt} = \frac{1 - x}{\tau_\mathrm{rec}}
$$

スパイクが届くと、そのときの資源のうち割合 $U$ が放出される。

- 応答の大きさは $U x$ に比例する（$x$ はスパイク直前の値）。
- 放出のあと $x \to x - Ux$。
:::

$U$ は 1 本のスパイクで資源のどれだけを使うかを表し、放出確率と関係する。$U$ が大きいほど、1 発目の応答は大きいが、そのぶん早く使い尽くして抑圧が強くなる。

### 規則的なスパイク列への応答

間隔 $\Delta = 1/r$ で規則的にスパイクが届くとする。1 発目の直前は $x = 1$ で、応答は $U$ に比例する。

:::derivation[2 発目と定常状態]
1 発目の直後 $x = 1 - U$。$\Delta$ だけ回復すると

$$
x_2 = 1 - U\, e^{-\Delta/\tau_\mathrm{rec}}
$$

になる。2 発目の応答は 1 発目の $x_2$ 倍である。

定常状態では、スパイク直前の値 $x_\mathrm{ss}$ が毎回同じになる。放出で $(1 - U)x_\mathrm{ss}$ になり、$\Delta$ の回復で $x_\mathrm{ss}$ に戻るので

$$
x_\mathrm{ss} = 1 - \big(1 - (1 - U)x_\mathrm{ss}\big)\, e^{-\Delta/\tau_\mathrm{rec}}
$$

これを解いて

$$
x_\mathrm{ss} = \frac{1 - e^{-\Delta/\tau_\mathrm{rec}}}{1 - (1 - U)\, e^{-\Delta/\tau_\mathrm{rec}}}
$$

となる。
:::

:::example[U = 0.5、τ_rec = 800 ms]
20 Hz（$\Delta = 50$ ms）では、2 発目の応答は 1 発目の 0.53 倍になる。スパイクが続くと応答は小さくなり続け、定常では 1 発目の約 0.11 倍に落ち着く。

頻度ごとの定常の応答（1 発目に対する比）：

| 頻度 | 1 Hz | 10 Hz | 20 Hz | 40 Hz |
| --- | --- | --- | --- | --- |
| 定常の応答 | 0.83 | 0.21 | 0.11 | 0.060 |

$\tau_\mathrm{rec}$ が長いので、1 Hz でも資源は完全には回復しきらない。
:::

### 発火頻度の情報は飽和する

シナプス後細胞が受け取る量を、1 秒あたりの応答の合計 $r\, U x_\mathrm{ss}$ で見てみる。

:::derivation[高頻度の極限]
$r$ が大きく $\Delta/\tau_\mathrm{rec}$ が小さいとき、$e^{-\Delta/\tau} \approx 1 - \Delta/\tau$ として

$$
x_\mathrm{ss} \approx \frac{\Delta/\tau_\mathrm{rec}}{U}, \qquad r\, U x_\mathrm{ss} \approx \frac{1}{\tau_\mathrm{rec}}
$$

となる。
:::

頻度を上げても、1 秒あたりに伝わる量は $1/\tau_\mathrm{rec}$ で頭打ちになる。上の例では 10 Hz で 1.05、20 Hz で 1.14、100 Hz で 1.23（単位は 1 発目の応答の大きさ /s）で、上限は 1.25 である。

資源の回復が追いつかないので、高い頻度ではスパイク 1 本あたりの応答が頻度に反比例して小さくなる。その結果、定常状態での発火頻度の違いはほとんど伝わらない。一方、頻度が急に変わった直後は、資源がまだ残っているので大きな応答が出る。

Tsodyks と Markram は、この性質から次のように論じた。抑圧が強いシナプスは、定常の発火頻度よりも「頻度の変化」や「多数の前細胞が同時に発火したこと」を伝える。抑圧が弱いシナプスは、発火頻度そのものを伝える。どちらになるかは、放出確率 $U$ によって決まる。

## 促通のモデル

促通は、放出の割合そのものがスパイクごとに上がることで表す。$U$ を変数 $u$ に置き換える。

:::definition[促通を含むモデル]
- スパイクとスパイクのあいだ、$u$ は時定数 $\tau_f$ で基準値 $U$ に戻る。
- スパイクが届くと、応答は $u x$ に比例し、資源は $x \to x - ux$。
- そのあと $u \to u + U(1 - u)$ と放出の割合が上がる。
:::

$u$ と $x$ のどちらの値を応答に使うか（増える前か後か）には、文献によって流儀の違いがある。ここでは「増える前の $u$」を使う流儀をとり、1 発目の応答が $U$ に比例するようにした。

:::example[促通が優勢なシナプス]
$U = 0.1$、$\tau_f = 500$ ms、$\tau_\mathrm{rec} = 100$ ms、20 Hz の規則的な列を入れると、応答（1 発目に対する比）は

| 何発目 | 1 | 2 | 3 | 4 | 5 | 定常 |
| --- | --- | --- | --- | --- | --- | --- |
| 応答 | 1.00 | 1.70 | 2.13 | 2.37 | 2.51 | 2.94 |

となる。$U$ が小さいので資源はあまり減らず、放出の割合が上がる効果が勝つ。
:::

$U$ が大きく $\tau_\mathrm{rec}$ が長いシナプスは抑圧型に、$U$ が小さく $\tau_f$ が長いシナプスは促通型になる。同じ 1 本の軸索から出ていても、相手の細胞の種類によってシナプスの性質が違うことがある。

## 何の役に立つのか

短期可塑性は、シナプスを入力の時間的なパターンに対するフィルターに変える。

- 抑圧型：最初のスパイクや頻度の急な上昇を強く伝え、続く一定の入力を弱める。高域通過型のフィルターに近い。
- 促通型：単発のスパイクは弱く、続けて届くスパイクを強く伝える。バースト発火の検出器として働きうる。

回路のレベルでは、抑圧型のシナプスは強い入力への応答を自動的に抑え、活動の暴走を防ぐ働きもすると考えられている。どの性質がどの回路で何に使われているかは、現在も研究が続いている。

:::implementation[スパイク列への応答を計算する]
```python
import numpy as np

def responses(U, tau_f, tau_rec, rate, n=10):
    """規則的なスパイク列への応答 u·x（1 発目は U）。"""
    D = 1000.0 / rate                      # 間隔 [ms]
    u, x, out = U, 1.0, []
    for _ in range(n):
        out.append(u * x)
        x -= u * x                          # 資源の消費
        x = 1 - (1 - x) * np.exp(-D / tau_rec)
        u_after = u + U * (1 - u)           # 放出の割合の増加
        u = U + (u_after - U) * np.exp(-D / tau_f) if tau_f > 0 else U
    return np.array(out)

dep = responses(0.5, 0, 800, 20)
fac = responses(0.1, 500, 100, 20)
print("抑圧:", np.round(dep / dep[0], 2))
print("促通:", np.round(fac / fac[0], 2))
```
:::
