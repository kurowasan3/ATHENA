// 復習スケジュール・理解度・次の学習の推薦。すべて解答履歴（attempts）から計算する派生データで、
// 計算方法を変えても履歴は失われない（設計書 4 章）。ブラウザとテストで同じコードを使う。

const DAY = 24 * 60 * 60 * 1000;
export const RETRY_AFTER_MS = 10 * 60 * 1000; // 誤答した問題は 10 分後から再出題の対象
export const MASTERY_THRESHOLD = 0.7;
const HALF_LIFE_DAYS = 30;

/**
 * 1 回の解答の質（SM-2 の 0〜5）。
 * - 不正解：0
 * - 正解（ヒントを使った）：3、正解：4、正解して自己評価が「簡単」：5
 * - 自己採点：採点基準を満たした割合が 1 なら 4、半分以上なら 3、それ未満は 0
 */
export function qualityOf(a) {
  if (a.kind === 'self') {
    if (a.score >= 0.999) return a.self_rating === 'easy' ? 5 : 4;
    return a.score >= 0.5 ? 3 : 0;
  }
  if (!a.correct) return 0;
  if ((a.hint_level ?? 0) > 0) return 3;
  return a.self_rating === 'easy' ? 5 : 4;
}

/** 1 問の解答履歴（古い順）から、次の復習予定を計算する（SM-2 を簡略化）。 */
export function scheduleOf(attempts) {
  let reps = 0;
  let interval = 0;
  let ease = 2.5;
  let lapses = 0;
  let last = null;
  for (const a of attempts) {
    const q = qualityOf(a);
    const t = Date.parse(a.created_at);
    if (q < 3) {
      reps = 0;
      interval = 0;
      lapses++;
    } else {
      reps++;
      interval = reps === 1 ? 1 : reps === 2 ? 3 : Math.round(interval * ease);
    }
    ease = Math.max(1.3, ease + 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02));
    last = { t, q };
  }
  if (!last) return null;
  const due = last.q < 3 ? last.t + RETRY_AFTER_MS : last.t + interval * DAY;
  return { reps, interval_days: interval, ease, lapses, last_quality: last.q, due_at: new Date(due).toISOString() };
}

/** 問題ごとに解答履歴を分ける（古い順）。 */
export function groupByProblem(attempts) {
  const m = new Map();
  for (const a of [...attempts].sort((x, y) => Date.parse(x.created_at) - Date.parse(y.created_at))) {
    if (!m.has(a.problem_id)) m.set(a.problem_id, []);
    m.get(a.problem_id).push(a);
  }
  return m;
}

/** 復習の予定が来ている問題（期限の古い順）。availableIds にない問題（非公開になった等）は除く。 */
export function dueReviews(attempts, availableIds, now = Date.now()) {
  const ok = new Set(availableIds);
  const out = [];
  for (const [pid, list] of groupByProblem(attempts)) {
    if (!ok.has(pid)) continue;
    const s = scheduleOf(list);
    if (s && Date.parse(s.due_at) <= now) out.push({ problem_id: pid, ...s });
  }
  return out.sort((a, b) => Date.parse(a.due_at) - Date.parse(b.due_at));
}

/** 最後の解答が誤答（または自己採点で不十分）の問題。 */
export function wrongProblems(attempts, availableIds) {
  const ok = new Set(availableIds);
  const out = [];
  for (const [pid, list] of groupByProblem(attempts)) {
    if (ok.has(pid) && qualityOf(list.at(-1)) < 3) out.push(pid);
  }
  return out;
}

/**
 * 概念ごとの理解度の推定。解答の得点を最近ほど重く数えるベータ分布の平均。
 * 証拠が少ないほど 0.5 に近い。n は重み付きの解答数。
 */
export function masteryByConcept(attempts, problemsById, now = Date.now()) {
  const acc = new Map();
  for (const a of attempts) {
    const p = problemsById.get(a.problem_id);
    if (!p) continue;
    const ageDays = Math.max(0, (now - Date.parse(a.created_at)) / DAY);
    const w = Math.pow(0.5, ageDays / HALF_LIFE_DAYS);
    const s = a.kind === 'self' ? a.score : a.correct ? 1 : 0;
    for (const c of p.concepts) {
      const cur = acc.get(c) ?? { a: 1, b: 1, n: 0, attempts: 0 };
      cur.a += w * s;
      cur.b += w * (1 - s);
      cur.n += w;
      cur.attempts++;
      acc.set(c, cur);
    }
  }
  const out = new Map();
  for (const [c, v] of acc) out.set(c, { mean: v.a / (v.a + v.b), n: v.n, attempts: v.attempts });
  return out;
}

/** 概念を「身についた」とみなすか。理解度が基準以上で、2 回以上解いていること。 */
export function isLearned(m) {
  return Boolean(m) && m.mean >= MASTERY_THRESHOLD && m.attempts >= 2;
}

/**
 * 次に学ぶ概念の推薦。
 * 候補：講義が公開されていて、まだ身についていない概念のうち、同じ分野の前提概念がすべて身についているもの。
 * 基礎概念（math. など）は既習とみなす。後に続く概念が多いもの（先に学ぶと多くが開ける）を優先する。
 * 前提の判定には、講義の読了だけで問題がまだない概念も「読了」として数える。
 */
export function recommendNext({ concepts, taughtBy, mastery, progress, problemsByConcept, limit = 3 }) {
  const byId = new Map(concepts.map((c) => [c.id, c]));
  const isFoundation = (id) => !byId.has(id) || ['math', 'phys', 'chem', 'info', 'prog'].includes(id.split('.')[0]);
  const readAll = (id) => (taughtBy[id] ?? []).length > 0 && taughtBy[id].every((l) => progress[l]?.status === 'read');
  const done = (id) => isFoundation(id) || isLearned(mastery.get(id)) || ((problemsByConcept[id] ?? 0) === 0 && readAll(id));

  const dependents = new Map();
  for (const c of concepts) for (const p of c.prerequisites ?? []) dependents.set(p, [...(dependents.get(p) ?? []), c.id]);
  const downstream = (id, seen = new Set()) => {
    for (const d of dependents.get(id) ?? []) if (!seen.has(d)) { seen.add(d); downstream(d, seen); }
    return seen.size;
  };

  return concepts
    .filter((c) => !isFoundation(c.id) && (taughtBy[c.id] ?? []).length > 0 && !done(c.id))
    .filter((c) => (c.prerequisites ?? []).every(done))
    .map((c) => {
      const m = mastery.get(c.id);
      const reason = !m ? 'まだ解いていない' : `理解度 ${Math.round(m.mean * 100)}%（基準 ${MASTERY_THRESHOLD * 100}%）`;
      return { id: c.id, title: c.title, lecture: taughtBy[c.id][0], unlocks: downstream(c.id), reason };
    })
    .sort((a, b) => b.unlocks - a.unlocks || a.id.localeCompare(b.id))
    .slice(0, limit);
}

/** 単元（章）ごとの集計：解いた問題数、最新の解答での正答率。 */
export function statsByChapter(attempts, problemsById, chapterOf) {
  const out = new Map();
  for (const [pid, list] of groupByProblem(attempts)) {
    const p = problemsById.get(pid);
    if (!p) continue;
    const ch = chapterOf(pid);
    const cur = out.get(ch) ?? { solved: 0, correctLatest: 0, attempts: 0 };
    cur.solved++;
    cur.attempts += list.length;
    if (qualityOf(list.at(-1)) >= 3) cur.correctLatest++;
    out.set(ch, cur);
  }
  return out;
}
