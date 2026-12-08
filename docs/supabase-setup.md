# Supabase の設定（ATHENA 専用プロジェクト）

ATHENA は Lemma 系とは**別の Supabase プロジェクト**を使う。接続先は環境変数で切り替えるので、コードに URL やキーは書かない。

## 1. プロジェクトを作る

1. Supabase のダッシュボードで新しいプロジェクトを作る（名前の例：`athena`）。
   無料プランで作れるプロジェクト数には上限があるので、作る前に空きを確認する。空きがなければ、使っていないプロジェクトを一時停止するか、有料プランを検討する。
2. リージョンは利用する場所に近いところ（東京など）を選ぶ。

## 2. テーブルと RLS を作る

SQL Editor で `supabase/migrations/` の SQL をファイル名の古い順にすべて実行する（Supabase CLI を使う場合は `supabase db push`）。

作られるもの：

- `profiles`：利用者の設定。新規登録時に自動で 1 行作られる。
- `lecture_progress`：講義ごとの読書状態。古い記録で新しい記録を上書きしないトリガー付き。
- `attempts`：解答履歴の正本。追記と削除だけができ、更新はできない。復習予定と理解度はここから毎回計算する。
- すべて行単位セキュリティ（RLS）が有効で、本人の行だけを読み書きできる。匿名ロールには権限がない。

## 3. メール OTP（6 桁のコード）でログインできるようにする

ATHENA のログイン画面は、メールに届く 6 桁のコードを入力する方式を使う（リダイレクト URL の設定が不要で、PWA でも使いやすいため）。

1. Authentication → Providers → Email が有効になっていることを確認する。
2. Authentication → Email Templates の「Magic Link」テンプレートに、コードを表示する `{{ .Token }}` を入れる。例：

   ```html
   <h2>ATHENA のログインコード</h2>
   <p>次のコードを入力してください：<strong>{{ .Token }}</strong></p>
   <p>心当たりがなければ、このメールは無視してください。</p>
   ```

3. Authentication → URL Configuration の Site URL に、公開サイトの URL（例 `https://kurowasan3.github.io/ATHENA/`）を設定する。

Supabase 標準のメール送信は送信数の上限が小さい。利用者が増えたら独自の SMTP を設定する。

## 4. 接続先を渡す

Project Settings → API で次の 2 つを確認する。

| 名前 | 値 | 置き場所 |
| --- | --- | --- |
| `PUBLIC_SUPABASE_URL` | Project URL | GitHub の Variables、手元では `.env` |
| `PUBLIC_SUPABASE_ANON_KEY` | anon public キー | GitHub の Variables、手元では `.env` |

- GitHub：Settings → Secrets and variables → Actions → **Variables** に登録する（anon キーは公開してよい鍵なので Secrets でなくてよい）。
- 手元：`.env.example` を `.env` にコピーして値を入れる（`.env` は Git に入らない）。
- **service_role キーは絶対にサイトに入れない。** RLS を無視できる鍵である。

未設定でもサイトは動き、学習履歴は端末内だけに保存される。

## 5. バックアップ（任意）

Secrets に次の 2 つを登録すると、`.github/workflows/backup.yml` が毎週、利用者データを暗号化して書き出す（90 日保存）。

- `SUPABASE_DB_URL`：Project Settings → Database → Connection string（URI）。パスワードを含むので必ず Secrets に置く。
- `BACKUP_PASSPHRASE`：暗号化用の長いパスフレーズ。失うと復元できないので、パスワード管理ソフトなどに保管する。

復元するときは、Actions の成果物をダウンロードして次のように復号し、SQL Editor か `psql` で流し込む。

```sh
gpg --decrypt athena-userdata-YYYYMMDD.sql.gpg > athena-userdata.sql
```

認証情報（`auth` スキーマ）はこのバックアップに含まれない。利用者が再登録すると、同じメールアドレスでも別のユーザー ID になる点に注意する。
