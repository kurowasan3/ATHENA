# ATHENA

物理学・神経科学・医学・AI・電子工学を統合して学ぶ、ニューロテクノロジーの学習プラットフォーム。
学部基礎から研究レベルまでの講義・演習・論文・シミュレーション・研究開発プロジェクトを 1 つの環境で扱う。

設計は「Phase 0 設計書」に従う。Lemma 系（Lemma・ぶつりば・EUCLEA など）とは別プロジェクトで、Supabase も専用のプロジェクトを使う。

## 現在の状態（Phase 1 完了・Phase 2 実装中）

| 機能 | 状態 |
| --- | --- |
| ダッシュボード・学習ロードマップ・分野別ページ・講義閲覧・教材ライブラリ | 実装済み |
| 講義のブロック記法（定義・導出・具体例など 9 種）・KaTeX の事前描画・検証状態バッジ | 実装済み |
| 教材データの検証（形式・ID 規約・参照切れ・検証レベル・数式）と自動検算 | 実装済み（CI） |
| 学習履歴（端末内保存＋Supabase 同期、メール OTP ログイン、RLS） | 実装済み（Supabase の設定が必要） |
| オフライン閲覧（PWA）・週次バックアップ | 実装済み（バックアップは Secrets の設定が必要） |
| 問題演習（数値・数式の自動採点、導出の自己採点、ヒント、単元別・講義別・難易度別・ランダム・復習・誤答の再出題） | 実装済み |
| 解答履歴（端末内＋Supabase、追記のみ）、復習スケジュール、概念ごとの理解度、苦手単元、次に学ぶ概念の推薦 | 実装済み |
| HH・LIF シミュレーション（操作・グラフ・解説・実験課題・条件の保存と共有、SciPy による独立検算） | 実装済み（解説は L0） |
| プログラミング問題（Pyodide） | 準備中（Phase 2 の後半） |
| 論文収集（Phase 3）、研究開発（Phase 5）、AI チューター（Phase 6） | 準備中 |

AI を使う機能（論文の AI 解説・AI チューター・AI 類題生成）は保留中で、API 費用は発生しない。

## 教材の公開ルール

教材は検証レベルを持つ（`L0` 下書き → `L1` 検算済み → `L2` 出典照合済み → `L3` 専門家レビュー済み）。
**公開ビルドには L1 以上だけが入る。** AI の補助で書いた教材を L1 にするには、自動検算の通過に加えて、人が通読した記録（`verification.reviewed_by`）が必要。

現在の数理神経科学 1〜3 章（8 項）と問題 19 問（うち第 1 章 17 問）はすべて L0 なので、公開サイトにはまだ表示されない。手元では下書きを表示できる（下記）。
シミュレーション画面（`/sim/hh/`・`/sim/lif/`）も、解説と実験課題が L0 なので公開ビルドには入らない。
昇格の手順は [docs/content-guide.md](docs/content-guide.md) を参照。

## 開発

Node.js 22.23 以上、Python 3.12 以上。

```sh
npm install
npm run dev            # 開発サーバー（下書き L0 も表示）http://localhost:4321
npm run validate       # 教材データの検証
npm test               # 単体テスト
npm run build          # 公開ビルド（L1 以上だけ）
npm run build:drafts   # 下書きも含めたビルド（手元確認用。公開しない）

pip install -r checks/requirements.txt
npm run check:math     # 自動検算（SymPy・SciPy）と講義の実装例の実行

npm run build:drafts && npm run e2e   # ブラウザで演習とシミュレーションを確認（Chrome が必要。CHROME_PATH で指定可）
```

## 構成

```text
content/                 教材の正本（Markdown / YAML）
  fields/<分野>/field.yaml       分野と章の構成（8 分野）
  fields/<分野>/concepts.yaml    概念と前提関係
  fields/<分野>/chNN-*/NN-*.md   講義（1 項 = 1 ファイル）
  foundations/concepts.yaml     基礎概念（数学・物理・化学・プログラミング）
  problems/<分野>/<章>/pNNNN.yaml 問題
  references/*.yaml             教材ライブラリ
  sims.yaml                     シミュレーション（状態）
  sims/<id>.md                  シミュレーションの解説・既定条件・実験課題
checks/                  自動検算（pytest）
src/lib/content/         教材の読み込み・検証・描画（ビルドと CI で共用）
src/lib/sim/             HH（RK4）・LIF（区分解析解）の数値計算と単位の表（画面・単体テスト・検算で共用）
src/scripts/sim.worker.js 計算を Web Worker で実行（画面を固めない）。描画は uPlot
src/pages/               画面
supabase/migrations/     データベースの定義（RLS 付き）
docs/                    手順書
```

## 初回の設定

1. GitHub Pages：Settings → Pages → Source を「GitHub Actions」にする。main に push すると `deploy.yml` が配信する。
2. Supabase：[docs/supabase-setup.md](docs/supabase-setup.md) の手順で ATHENA 専用のプロジェクトを作り、`supabase/migrations/` の SQL を古い順にすべて実行し、URL と anon キーをリポジトリの Variables に登録する。
3. バックアップ：Secrets に `SUPABASE_DB_URL` と `BACKUP_PASSPHRASE` を登録すると、毎週月曜の早朝（JST）に暗号化したバックアップを作る。

## シミュレーションの仕様と既知の制約

- **HH モデル**：Hodgkin & Huxley (1952) の式を、静止膜電位を −65 mV とする現代の電位の取り方（膜電位 = 細胞内 − 細胞外、外向き電流を正）で書き直したもの。温度は 6.3 ℃ 固定（反転電位 E_Na = 50、E_K = −77、E_L = −54.387 mV）。空間固定（space clamp）の 1 区画で、軸索上の伝導は扱わない。積分は RK4。刻み幅が安定限界を超える条件では自動で下げて知らせ、40 万ステップを超える条件と発散は拒否する。
- **LIF モデル**：区間ごとの厳密解で計算し、スパイク時刻も補間ではなく厳密に求める。
- **検証**：単体テスト（物理量の次元・符号・収束次数・既知の文献値の再現）、SciPy（LSODA・イベント検出）による独立実装との突き合わせ（`checks/sim/`）、ブラウザでの操作確認（`tests/e2e/sim.e2e.mjs`）。
- 解説・実験課題の考察問題は L0（人による通読が済んでいない）。考察問題は問題データベースには入れていない（採点・履歴の対象外）。
- iPhone・Android の実機では未確認（Chrome のスマホ幅表示で確認）。

