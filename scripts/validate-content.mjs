#!/usr/bin/env node
// 教材データの検証（CI とビルド前に実行）。
// 1. 形式・ID 規約・参照切れ・検証レベル規則を検査する
// 2. すべての講義本文・レジュメ・問題文を実際に描画し、数式（KaTeX）とブロック記法の誤りを検出する

import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadContent, ContentLoadError } from '../src/lib/content/load.mjs';
import { validateContent } from '../src/lib/content/validate.mjs';
import { renderMarkdown } from '../src/lib/content/markdown.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

let content;
try {
  content = loadContent(root);
} catch (e) {
  if (e instanceof ContentLoadError) {
    console.error(`✗ 読み込みエラー: ${e.message}`);
    process.exit(1);
  }
  throw e;
}

const errors = validateContent(content, { root });

for (const l of content.lectures) {
  try {
    await renderMarkdown(l.body, { source: l._file });
    if (l.resume) await renderMarkdown(l.resume, { source: `${l._file}（resume）` });
  } catch (e) {
    errors.push(e.message);
  }
}
for (const d of content.simDocs) {
  const texts = [d.body, d.summary, ...(d.presets ?? []).map((x) => x.desc ?? ''), ...(d.experiments ?? []).flatMap((e) => [e.goal, e.procedure, ...(e.questions ?? []).flatMap((q) => [q.q, q.a])])];
  for (const t of texts) {
    if (typeof t !== 'string' || !t) continue;
    try {
      await renderMarkdown(t, { source: d._file });
    } catch (e) {
      errors.push(e.message);
    }
  }
}
for (const p of content.problems) {
  for (const key of ['statement', 'solution']) {
    if (typeof p[key] !== 'string') continue;
    try {
      await renderMarkdown(p[key], { source: `${p._file}（${key}）` });
    } catch (e) {
      errors.push(e.message);
    }
  }
}

const count = (k) => content[k].length;
const summary = `分野 ${count('fields')}・概念 ${count('concepts')}・講義 ${count('lectures')}・問題 ${count('problems')}・文献 ${count('references')}・データセット ${count('datasets')}・シミュレーション ${count('sims')}`;

if (errors.length) {
  console.error(`✗ 教材データの検証で ${errors.length} 件のエラー（${summary}）`);
  for (const e of errors) console.error(`  - ${e}`);
  process.exit(1);
}

const byLevel = {};
for (const item of [...content.lectures, ...content.problems, ...content.simDocs]) {
  const lv = item.verification.level;
  byLevel[lv] = (byLevel[lv] ?? 0) + 1;
}
console.log(`✓ 教材データの検証に合格（${summary}）`);
console.log(`  講義・問題・シミュレーション解説の検証レベル: ${Object.entries(byLevel).sort().map(([k, v]) => `${k}=${v}`).join(', ')}（L1 未満は公開ビルドに含めない）`);
