-- ATHENA Phase 1：学習履歴の基盤（Phase 0 設計書 4 章）
-- ATHENA 専用の Supabase プロジェクトで実行する（Lemma 系のプロジェクトとは別）。
-- 利用者データは行単位セキュリティ（RLS）で本人だけが読み書きできる。

-- ---------------------------------------------------------------
-- profiles：利用者の設定（Supabase Auth のユーザーと 1 対 1）
-- ---------------------------------------------------------------
create table if not exists public.profiles (
  user_id uuid primary key references auth.users (id) on delete cascade,
  display_name text,
  study_level text check (study_level in ('ub', 'ua', 'gr', 'rs')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table public.profiles enable row level security;

create policy "profiles: 本人だけ読める" on public.profiles
  for select using (auth.uid() = user_id);
create policy "profiles: 本人だけ作れる" on public.profiles
  for insert with check (auth.uid() = user_id);
create policy "profiles: 本人だけ更新できる" on public.profiles
  for update using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- 新規登録時に profiles の行を自動で作る
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
begin
  insert into public.profiles (user_id) values (new.id) on conflict do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- ---------------------------------------------------------------
-- lecture_progress：講義ごとの読書状態
-- lecture_id は教材リポジトリの講義 ID（例 mn.hh.03）。一度公開した ID は変えない。
-- ---------------------------------------------------------------
create table if not exists public.lecture_progress (
  user_id uuid not null references auth.users (id) on delete cascade,
  lecture_id text not null check (lecture_id ~ '^[a-z]{2,4}\.[a-z][a-z0-9-]*\.[0-9]{2}$'),
  status text not null check (status in ('reading', 'read')),
  last_section text,
  read_at timestamptz,
  updated_at timestamptz not null default now(),
  primary key (user_id, lecture_id)
);

alter table public.lecture_progress enable row level security;

create policy "lecture_progress: 本人だけ読める" on public.lecture_progress
  for select using (auth.uid() = user_id);
create policy "lecture_progress: 本人だけ作れる" on public.lecture_progress
  for insert with check (auth.uid() = user_id);
create policy "lecture_progress: 本人だけ更新できる" on public.lecture_progress
  for update using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "lecture_progress: 本人だけ消せる" on public.lecture_progress
  for delete using (auth.uid() = user_id);

-- 古い記録で新しい記録を上書きしない（複数端末からの同期の競合対策）
create or replace function public.keep_newer_progress()
returns trigger
language plpgsql
as $$
begin
  if new.updated_at < old.updated_at then
    return old;
  end if;
  return new;
end;
$$;

drop trigger if exists lecture_progress_keep_newer on public.lecture_progress;
create trigger lecture_progress_keep_newer
  before update on public.lecture_progress
  for each row execute function public.keep_newer_progress();

-- 匿名ロールには何も許可しない（RLS に加えて明示）
revoke all on public.profiles from anon;
revoke all on public.lecture_progress from anon;
grant select, insert, update on public.profiles to authenticated;
grant select, insert, update, delete on public.lecture_progress to authenticated;
