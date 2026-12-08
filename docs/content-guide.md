# 教材の書き方

教材の正本は `content/` 以下の Markdown と YAML。push すると CI が形式・参照・数式・自動検算を確かめる。

## ID 規約

一度公開した ID は変えない（学習履歴が ID で記録されるため）。ID は種類をまたいでも重複できない。

| 種類 | 形 | 例 |
| --- | --- | --- |
| 分野 | 8 分野のどれか | `mn` |
| 章 | `<分野>.<名前>` | `mn.hh` |
| 講義 | `<章>.<2 桁>` | `mn.hh.03` |
| 概念 | `<分野または math/phys/chem/info/prog>.<名前>` | `mn.gating` |
| 問題 | `p.<章>.<4 桁>` | `p.mn.hh.0001` |
| 文献 | `ref.<名前>` | `ref.gerstner-2014` |
| データセット | `ds.<名前>` | `ds.eegmmidb` |
| シミュレーション | `sim.<名前>` | `sim.hh` |

ファイルの置き場所も ID と一致させる：講義 `mn.hh.03` は第 3 章のフォルダ `ch03-*/` に `03-*.md` として置く。
章の一覧は `field.yaml` の `chapters` にまとめて書く（章ごとの `chapter.yaml` は作らない）。

## 講義ファイル

先頭情報（`---` で囲んだ YAML）の必須項目：`id`、`title`、`field`、`level`（`ub` 学部基礎 / `ua` 学部専門 / `gr` 大学院 / `rs` 研究）、`estimated_minutes`、`objectives`、`verification`、`authoring`。
任意：`prerequisites`・`teaches`（概念 ID）、`references`、`problems`、`papers`（DOI と書誌）、`simulations`、`resume`（レジュメ）。

本文で使えるブロック：

```markdown
:::definition[膜電位]
…
:::
```

`definition`（定義）・`derivation`（導出）・`example`（具体例）・`experiment`（実験例）・`implementation`（実装）・`established`（確立した知見）・`hypothesis`（仮説）・`open-problem`（未解決問題）・`clinical`（臨床情報。教育目的の注意書きが自動で付く）。

- 導出ブロックの中の段落と数式は、画面で「次の行を表示」で一段ずつ開ける。1 段に 1 つの式変形を書く。
- 数式は `$…$`（行内）と `$$`（別行。前後の行に `$$` だけを書く）。誤りがあるとビルドが止まる。
- 実装ブロックの Python コードは CI でそのまま実行される。結果を `print` すること。
- 確立した知見と仮説・未解決問題を混ぜない。

## 問題ファイル

1 問 = 1 ファイル（`content/problems/<分野>/<章の名前>/pNNNN.yaml`）。必須項目：`id`、`type`（knowledge / calculation / derivation / programming / design）、`difficulty`（1〜5）、`level`、`concepts`、`statement`、`answer`、`solution`、`verification`、`authoring`。任意：`hints`（段階的なヒント）、`rubric`（採点基準）、`lectures`。

`answer.kind` の書き方：

```yaml
# 数値：tolerance（絶対誤差）か rel_tolerance（相対誤差）
answer:
  kind: numeric
  value: -89.06
  tolerance: 0.5
  unit: mV
  accept: ["-89.1", "26.73*ln(5/140)"]   # 正解にすべき書き方
  reject: ["89.06"]                      # 誤答にすべき典型例（符号の誤りなど）

# 数式：変数に範囲内の乱数を代入して値で比べる（等価な書き換えはすべて正解）
answer:
  kind: expression
  expr: "R*T/(z*F)*log(c_out/c_in)"
  variables: { R: [1, 10], T: [1, 10], z: [1, 3], F: [1, 10], c_in: [0.1, 10], c_out: [0.1, 10] }
  accept: ["-R*T/(z*F)*ln(c_in/c_out)"]
  reject: ["R*T/(z*F)*ln(c_in/c_out)"]

# 自己採点（導出・設計）：rubric を必ず書く
answer:
  kind: self-graded
```

解答欄が複数あるときは `answer.parts` に並べ、それぞれに `label` を付ける。

CI が確かめること：

- 受理例はすべて正解、拒否例はすべて不正解と採点器が判定すること
- 数値の正解を `checks/test_problem_answers.py` の `NUMERIC` で独立に計算し直して一致すること（新しい数値問題を足したら、ここに計算式を書く）
- 数式の正解が物理的に正しいこと（`TRUTH` に確かめる関数を書く）と、受理例・拒否例が SymPy でも等価・非等価であること

数式の変数名に `e`、`E`、`pi`、`i`、`tau`、`phi` などの定数名は使えない（`tau_m` のように添字を付ける）。
`a/b c` のように割り算のあとに記号なしの掛け算が続く式は、読み方が分かれるので採点せず、括弧での明示を求める。

## 検証レベルの上げ方

| レベル | 条件（CI が確かめる） |
| --- | --- |
| L0 下書き | なし（公開ビルドに入らない） |
| L1 検算済み | `checks` に 1 つ以上の自動検算、`checked_on`。AI の補助で書いたものは `reviewed_by`（通読した人）も必要 |
| L2 出典照合済み | L1 に加えて `sources`（照合した文献 ID と該当箇所 `loc`） |
| L3 専門家レビュー済み | L2 に加えて `expert_review`（`by` と `date`） |

L0 の講義を L1 にする手順：

1. `npm run dev` で講義を表示し、最初から最後まで読む。式変形を自分で追い、疑問点は直す。
2. 講義に書いた数値・式が `checks/` の検算で確かめられていることを確認する（足りなければ検算を追加する）。
3. 先頭情報を次のように書き換える。

   ```yaml
   verification:
     level: L1
     checks: [...]          # そのまま
     checked_on: 2026-12-10 # 通読した日
     reviewed_by: reviewer       # 通読した人
   ```

4. push すると CI が条件を確かめ、通れば公開サイトに出る。
