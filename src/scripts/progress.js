// 学習履歴の保存と同期。
// - 常に端末内（localStorage）に保存するので、ログインしなくても・オフラインでも使える
// - ログイン中は Supabase の lecture_progress と統合して同期する

import { supabase } from './supabase.js';
import { mergeProgress, fromRows, toRows } from '../lib/progress-merge.mjs';

const KEY = 'athena.progress.v1';
const EVENT = 'athena:progress';

function safeGet() {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '{}') ?? {};
  } catch {
    return {};
  }
}

function safeSet(progress) {
  try {
    localStorage.setItem(KEY, JSON.stringify(progress));
  } catch {
    // 保存できない環境（プライベートブラウズ等）ではこのページの表示中だけ保持する
  }
  window.dispatchEvent(new CustomEvent(EVENT, { detail: progress }));
}

export function getProgress() {
  return safeGet();
}

export function onProgressChange(fn) {
  window.addEventListener(EVENT, (e) => fn(e.detail));
}

function update(id, patch) {
  const all = safeGet();
  const now = new Date().toISOString();
  all[id] = { ...(all[id] ?? { status: 'reading' }), ...patch, updated_at: now };
  safeSet(all);
  scheduleSync();
}

export function markReading(id, lastSection = null) {
  const cur = safeGet()[id];
  if (cur?.status === 'read') {
    if (lastSection && cur.last_section !== lastSection) update(id, { last_section: lastSection });
    return;
  }
  update(id, { status: 'reading', last_section: lastSection ?? cur?.last_section ?? null });
}

export function markRead(id) {
  update(id, { status: 'read', read_at: new Date().toISOString() });
}

export function markUnread(id) {
  update(id, { status: 'reading', read_at: null });
}

let timer;
function scheduleSync() {
  clearTimeout(timer);
  timer = setTimeout(() => { syncProgress().catch(() => {}); }, 1500);
}

/** サーバーと統合する。未設定・未ログイン・オフラインなら何もしない。結果の状態を返す。 */
export async function syncProgress() {
  if (!supabase) return { status: 'not-configured' };
  const { data: { session } } = await supabase.auth.getSession();
  if (!session) return { status: 'signed-out' };
  if (!navigator.onLine) return { status: 'offline' };

  const userId = session.user.id;
  const { data, error } = await supabase
    .from('lecture_progress')
    .select('lecture_id, status, last_section, updated_at, read_at')
    .eq('user_id', userId);
  if (error) return { status: 'error', message: error.message };

  const merged = mergeProgress(safeGet(), fromRows(data));
  const rows = toRows(merged, userId);
  if (rows.length) {
    const { error: upErr } = await supabase.from('lecture_progress').upsert(rows, { onConflict: 'user_id,lecture_id' });
    if (upErr) return { status: 'error', message: upErr.message };
  }
  safeSet(merged);
  try {
    localStorage.setItem('athena.lastSync', new Date().toISOString());
  } catch {}
  return { status: 'synced', count: rows.length };
}

window.addEventListener('online', () => { syncProgress().catch(() => {}); });
