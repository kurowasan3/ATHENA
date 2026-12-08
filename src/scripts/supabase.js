// Supabase クライアント。ATHENA 専用の Supabase プロジェクトの URL と anon キーを
// 環境変数 PUBLIC_SUPABASE_URL / PUBLIC_SUPABASE_ANON_KEY で渡す（Lemma 系とは別プロジェクト）。
// anon キーは公開してよい鍵で、データの保護は Postgres の行単位セキュリティ（RLS）が担う。
// 未設定のときは null を返し、学習履歴は端末内だけに保存する。

import { createClient } from '@supabase/supabase-js';

const url = import.meta.env.PUBLIC_SUPABASE_URL;
const anonKey = import.meta.env.PUBLIC_SUPABASE_ANON_KEY;

export const supabase = url && anonKey
  ? createClient(url, anonKey, {
      auth: { persistSession: true, autoRefreshToken: true, storageKey: 'athena.auth' },
    })
  : null;

export const isSyncConfigured = Boolean(supabase);
