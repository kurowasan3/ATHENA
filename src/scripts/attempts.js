// 解答履歴（attempts）の保存と同期。履歴は追記のみで、ID（UUID）で重複を除いて統合する。
// 常に端末内に保存し、ログイン中は Supabase の attempts と双方向に同期する。

import { supabase } from './supabase.js';

const KEY = 'athena.attempts.v1';
const EVENT = 'athena:attempts';

function read() {
  try {
    const v = JSON.parse(localStorage.getItem(KEY) ?? '[]');
    return Array.isArray(v) ? v : [];
  } catch {
    return [];
  }
}

function write(list) {
  try {
    localStorage.setItem(KEY, JSON.stringify(list));
  } catch {}
  window.dispatchEvent(new CustomEvent(EVENT, { detail: list }));
}

export function getAttempts() {
  return read();
}

export function onAttemptsChange(fn) {
  window.addEventListener(EVENT, (e) => fn(e.detail));
}

function uuid() {
  if (crypto.randomUUID) return crypto.randomUUID();
  const b = crypto.getRandomValues(new Uint8Array(16));
  b[6] = (b[6] & 0x0f) | 0x40;
  b[8] = (b[8] & 0x3f) | 0x80;
  const h = [...b].map((x) => x.toString(16).padStart(2, '0')).join('');
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}

/** 解答を 1 件記録する。 */
export function recordAttempt({ problem_id, kind, correct = null, score, self_rating = null, hint_level = 0, time_ms = null, answer = null }) {
  const a = {
    id: uuid(),
    problem_id,
    kind,
    correct: kind === 'self' ? null : Boolean(correct),
    score: kind === 'self' ? score : correct ? 1 : 0,
    self_rating,
    hint_level,
    time_ms,
    answer,
    created_at: new Date().toISOString(),
    synced: false,
  };
  write([...read(), a]);
  syncAttempts().catch(() => {});
  return a;
}

/** 直前の解答に自己評価（簡単・普通・難しい）を付ける。同期前の記録だけ変更できる。 */
export function rateLastAttempt(id, self_rating) {
  const list = read();
  const a = list.find((x) => x.id === id);
  if (a && !a.synced) {
    a.self_rating = self_rating;
    write(list);
  }
}

let syncing = null;
export function syncAttempts() {
  syncing ??= doSync().finally(() => { syncing = null; });
  return syncing;
}

async function doSync() {
  if (!supabase) return { status: 'not-configured' };
  const { data: { session } } = await supabase.auth.getSession();
  if (!session) return { status: 'signed-out' };
  if (!navigator.onLine) return { status: 'offline' };
  // 自己評価を付ける時間を残すため、記録から 5 秒たったものだけ送る
  const cutoff = Date.now() - 5000;
  const local = read();
  const pending = local.filter((a) => !a.synced && Date.parse(a.created_at) < cutoff);
  if (pending.length) {
    const rows = pending.map(({ synced, ...a }) => ({ ...a, user_id: session.user.id }));
    const { error } = await supabase.from('attempts').upsert(rows, { onConflict: 'id', ignoreDuplicates: true });
    if (error) return { status: 'error', message: error.message };
  }
  const { data, error } = await supabase
    .from('attempts')
    .select('id, problem_id, kind, correct, score, self_rating, hint_level, time_ms, answer, created_at')
    .eq('user_id', session.user.id)
    .order('created_at');
  if (error) return { status: 'error', message: error.message };
  const sent = new Set(pending.map((a) => a.id));
  const byId = new Map(read().map((a) => [a.id, sent.has(a.id) ? { ...a, synced: true } : a]));
  for (const r of data) byId.set(r.id, { ...r, synced: true });
  write([...byId.values()].sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at)));
  return { status: 'synced', count: data.length };
}

window.addEventListener('online', () => { syncAttempts().catch(() => {}); });
