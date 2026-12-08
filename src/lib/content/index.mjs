// Astro のページから使う教材アクセス層。
// ビルド時に 1 度だけ読み込み・検証し、検証エラーがあればビルドを止める。

import { loadContent } from './load.mjs';
import { validateContent } from './validate.mjs';
import { FIELD_IDS, VERIFICATION_LEVELS, chapterOfLecture } from './ids.mjs';

/**
 * 下書き（L0）を含めるか。
 * - 公開ビルド（GitHub Pages）: 含めない
 * - 手元の開発サーバー（npm run dev）と ATHENA_INCLUDE_DRAFTS=1 のビルド: 含める（画面に「下書き」と大きく出す）
 */
export const INCLUDE_DRAFTS = process.env.ATHENA_INCLUDE_DRAFTS === '1' || Boolean(import.meta.env?.DEV);

export function isPublishable(item, includeDrafts = INCLUDE_DRAFTS) {
  const level = VERIFICATION_LEVELS[item?.verification?.level] ?? -1;
  return level >= 1 || (includeDrafts && level === 0);
}

let cache;

export function getSite() {
  if (cache) return cache;
  const root = process.cwd();
  const raw = loadContent(root);
  const errors = validateContent(raw, { root });
  if (errors.length) {
    throw new Error(`教材データの検証で ${errors.length} 件のエラー:\n- ${errors.join('\n- ')}`);
  }

  const fields = FIELD_IDS.map((id) => raw.fields.find((f) => f.id === id));
  // 講義の並び：分野の順 → 章番号 → 講義番号（ID の文字列順ではない）
  const chapterOrder = new Map();
  fields.forEach((f, fi) => f.chapters.forEach((ch) => chapterOrder.set(ch.id, fi * 1000 + ch.number)));
  const lectures = raw.lectures
    .map((l) => ({ ...l, chapter: chapterOfLecture(l.id), published: isPublishable(l) }))
    .sort((a, b) => chapterOrder.get(a.chapter) - chapterOrder.get(b.chapter) || a.id.localeCompare(b.id));
  const problems = raw.problems.map((p) => ({ ...p, published: isPublishable(p) }));

  const byId = {
    field: new Map(fields.map((f) => [f.id, f])),
    chapter: new Map(),
    lecture: new Map(lectures.map((l) => [l.id, l])),
    concept: new Map(raw.concepts.map((c) => [c.id, c])),
    problem: new Map(problems.map((p) => [p.id, p])),
    reference: new Map(raw.references.map((r) => [r.id, r])),
    sim: new Map(raw.sims.map((s) => [s.id, s])),
  };

  for (const f of fields) {
    f.chapters = [...f.chapters].sort((a, b) => a.number - b.number);
    for (const ch of f.chapters) {
      ch.field = f.id;
      ch.lectures = lectures.filter((l) => l.chapter === ch.id);
      ch.publishedLectures = ch.lectures.filter((l) => l.published);
      byId.chapter.set(ch.id, ch);
    }
  }

  // 概念を教える講義（公開分のみ）
  const taughtBy = new Map();
  for (const l of lectures.filter((x) => x.published)) {
    for (const c of l.teaches ?? []) taughtBy.set(c, [...(taughtBy.get(c) ?? []), l.id]);
  }

  cache = {
    fields,
    lectures,
    publishedLectures: lectures.filter((l) => l.published),
    concepts: raw.concepts,
    problems,
    references: raw.references,
    datasets: raw.datasets,
    sims: raw.sims,
    simDocs: raw.simDocs.map((d) => ({ ...d, published: isPublishable(d), model: raw.sims.find((s) => s.id === d.id)?.model })),
    byId,
    taughtBy,
    includeDrafts: INCLUDE_DRAFTS,
  };
  return cache;
}

/** 章の状態: published（公開中の講義あり）/ draft（下書きのみ・手元表示）/ planned（準備中） */
export function chapterStatus(ch) {
  if (ch.lectures.some((l) => l.published && l.verification.level !== 'L0')) return 'published';
  if (ch.lectures.some((l) => l.published)) return 'draft';
  return 'planned';
}
