-- ATHENA Phase 2：解答履歴（設計書 4 章）
-- attempts は解答履歴の正本で、追記だけを行う（更新しない）。
-- 復習予定と理解度は attempts から再計算する派生データなので、テーブルを持たない。

create table if not exists public.attempts (
  id uuid primary key,
  user_id uuid not null references auth.users (id) on delete cascade,
  problem_id text not null check (problem_id ~ '^p\.[a-z]{2,4}\.[a-z][a-z0-9-]*\.[0-9]{4}$'),
  kind text not null check (kind in ('auto', 'self')),
  correct boolean,
  score real not null check (score >= 0 and score <= 1),
  self_rating text check (self_rating in ('easy', 'good', 'hard')),
  hint_level smallint not null default 0 check (hint_level >= 0),
  time_ms integer check (time_ms >= 0),
  answer jsonb,
  created_at timestamptz not null,
  check ((kind = 'auto' and correct is not null) or (kind = 'self' and correct is null))
);

create index if not exists attempts_user_time on public.attempts (user_id, created_at);

alter table public.attempts enable row level security;

create policy "attempts: 本人だけ読める" on public.attempts
  for select using (auth.uid() = user_id);
create policy "attempts: 本人だけ追加できる" on public.attempts
  for insert with check (auth.uid() = user_id);
create policy "attempts: 本人だけ消せる" on public.attempts
  for delete using (auth.uid() = user_id);
-- 更新は許可しない（履歴は追記のみ）

revoke all on public.attempts from anon;
grant select, insert, delete on public.attempts to authenticated;
