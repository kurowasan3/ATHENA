// 演習画面・学習記録・ダッシュボードに埋め込む問題データをビルド時に作る（公開対象の問題だけ）。
import { renderMarkdown } from './content/markdown.mjs';
import { partsOf } from './grader.mjs';
import { chapterOfProblem } from './content/ids.mjs';

const inline = async (md, source) => (await renderMarkdown(md, { source })).html.replace(/^<p>|<\/p>\s*$/g, '');

/** 公開対象の問題を、採点に必要な情報と描画済みの HTML にまとめる。 */
export async function buildPracticeData(site) {
  const out = [];
  for (const p of site.problems.filter((x) => x.published)) {
    const chapter = site.byId.chapter.get(chapterOfProblem(p.id));
    const field = site.byId.field.get(chapter.field);
    const parts = await Promise.all(
      partsOf(p.answer).map(async (spec) => {
        const { accept, reject, ...rest } = spec;
        return { ...rest, labelHtml: spec.label ? await inline(spec.label, p._file) : '' };
      }),
    );
    out.push({
      id: p.id,
      type: p.type,
      difficulty: p.difficulty,
      level: p.level,
      chapter: chapter.id,
      chapterLabel: `${field.short} 第 ${chapter.number} 章 ${chapter.title}`,
      concepts: p.concepts,
      lectures: (p.lectures ?? []).filter((l) => site.byId.lecture.get(l)?.published).map((l) => ({ id: l, title: site.byId.lecture.get(l).title })),
      verification: p.verification.level,
      answer: p.answer.parts ? { parts } : parts[0],
      statementHtml: (await renderMarkdown(p.statement, { source: p._file })).html,
      solutionHtml: (await renderMarkdown(p.solution, { source: p._file })).html,
      hintsHtml: await Promise.all((p.hints ?? []).map((h) => inline(h, p._file))),
      rubricHtml: await Promise.all((p.rubric ?? []).map((r) => inline(r, p._file))),
    });
  }
  return out;
}

/** ダッシュボードと学習記録で使う、軽い要約データ。 */
export function buildSummaryData(site) {
  const problems = site.problems.filter((p) => p.published);
  const problemsByConcept = {};
  for (const p of problems) for (const c of p.concepts) problemsByConcept[c] = (problemsByConcept[c] ?? 0) + 1;
  const taughtBy = Object.fromEntries([...site.taughtBy.entries()]);
  return {
    problems: problems.map((p) => ({ id: p.id, chapter: chapterOfProblem(p.id), concepts: p.concepts, type: p.type, difficulty: p.difficulty })),
    chapters: site.fields.flatMap((f) => f.chapters.map((c) => ({ id: c.id, label: `${f.short} 第 ${c.number} 章 ${c.title}` }))),
    concepts: site.concepts.map((c) => ({ id: c.id, title: c.title, prerequisites: c.prerequisites ?? [] })),
    taughtBy,
    problemsByConcept,
  };
}
