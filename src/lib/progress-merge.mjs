// 学習履歴（講義の進捗）の統合。端末内（localStorage）とサーバー（Supabase）の記録を
// 講義ごとに updated_at の新しい方で採用する。読了は取り消し操作以外では失わない。

/** @typedef {{ status: 'reading' | 'read', last_section?: string | null, updated_at: string, read_at?: string | null }} Progress */

const STATUS_RANK = { reading: 1, read: 2 };

/**
 * @param {Record<string, Progress>} local
 * @param {Record<string, Progress>} remote
 * @returns {Record<string, Progress>}
 */
export function mergeProgress(local = {}, remote = {}) {
  const out = {};
  for (const id of new Set([...Object.keys(local), ...Object.keys(remote)])) {
    const a = local[id];
    const b = remote[id];
    if (!a || !b) {
      out[id] = { ...(a ?? b) };
      continue;
    }
    const newer = Date.parse(a.updated_at) >= Date.parse(b.updated_at) ? a : b;
    const older = newer === a ? b : a;
    const merged = { ...newer };
    // 古い側だけが読了なら、読了の記録（read_at）を残す。状態は新しい側に従う。
    if (!merged.read_at && older.read_at) merged.read_at = older.read_at;
    out[id] = merged;
  }
  return out;
}

/** サーバーの行（lecture_progress）から端末内の形式へ。 */
export function fromRows(rows = []) {
  const out = {};
  for (const r of rows) {
    if (!STATUS_RANK[r.status]) continue;
    out[r.lecture_id] = {
      status: r.status,
      last_section: r.last_section ?? null,
      updated_at: r.updated_at,
      read_at: r.read_at ?? null,
    };
  }
  return out;
}

/** 端末内の形式からサーバーの行へ。 */
export function toRows(progress = {}, userId) {
  return Object.entries(progress).map(([lecture_id, p]) => ({
    user_id: userId,
    lecture_id,
    status: p.status,
    last_section: p.last_section ?? null,
    updated_at: p.updated_at,
    read_at: p.read_at ?? null,
  }));
}

/** 「続きから読む」に出す講義：読書中のうち最後に更新したもの。なければ null。 */
export function lastReading(progress = {}, publishedIds = []) {
  const allowed = new Set(publishedIds);
  let best = null;
  for (const [id, p] of Object.entries(progress)) {
    if (p.status !== 'reading' || !allowed.has(id)) continue;
    if (!best || Date.parse(p.updated_at) > Date.parse(best[1].updated_at)) best = [id, p];
  }
  return best ? { id: best[0], ...best[1] } : null;
}
