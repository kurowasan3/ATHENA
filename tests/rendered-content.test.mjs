// すべての教材を実際に描画し、Markdown の書き方が記号のまま残っていないことを確かめる。
// （以前、表の拡張が入っておらず、すべての表が「| --- |」のまま公開されていた）
import { describe, it, expect } from 'vitest';
import path from 'node:path';
import { renderMarkdown } from '../src/lib/content/markdown.mjs';
import { loadContent } from '../src/lib/content/load.mjs';

const root = path.resolve(import.meta.dirname, '..');
const { lectures, problems, simDocs } = loadContent(root);

// 描画後の HTML に残っていてはいけない Markdown の記法
const LEFTOVERS = [
  [/\|\s*:?-{3,}:?\s*\|/, '表の区切り行（| --- |）'],
  [/^\s*\|.*\|\s*$/m, '表の行（| a | b |）'],
  [/(^|[^\\])\*\*[^*\s][^*]*\*\*/, '太字の記号（**…**）'],
  [/^\s*#{1,6}\s/m, '見出しの記号（# …）'],
];

function textOnly(html) {
  // 数式（KaTeX の HTML・MathML）とコードは記号を含みうるので除いて調べる
  return html
    .replace(/<span class="katex[\s\S]*?<\/span><\/span><\/span>/g, '')
    .replace(/<math[\s\S]*?<\/math>/g, '')
    .replace(/<pre[\s\S]*?<\/pre>/g, '')
    .replace(/<code[\s\S]*?<\/code>/g, '')
    .replace(/<[^>]+>/g, '\n');
}

async function check(source, markdown) {
  const { html } = await renderMarkdown(markdown, { source });
  const text = textOnly(html);
  for (const [re, label] of LEFTOVERS) expect(re.test(text), `${source}：${label}が記号のまま残っている`).toBe(false);
  return html;
}

describe('教材の描画', () => {
  it('表は <table> として描画される', async () => {
    const html = await check('表', '| a | b |\n| --- | --- |\n| 1 | 2 |');
    expect(html).toMatch(/<table>[\s\S]*<td>1<\/td>/);
  });
  for (const l of lectures) {
    it(`講義 ${l.id}`, async () => {
      const html = await check(l.id, l.body);
      // 本文に表があれば、その数だけ <table> がある
      const tablesInSource = (l.body.match(/^\|\s*:?-{3,}/gm) ?? []).length;
      expect((html.match(/<table>/g) ?? []).length).toBe(tablesInSource);
    });
  }
  for (const d of simDocs) it(`シミュレーション解説 ${d.id}`, () => check(d.id, d.body));
  for (const p of problems) {
    it(`問題 ${p.id}`, async () => {
      await check(`${p.id}（問題文）`, p.statement);
      if (p.solution) await check(`${p.id}（解答）`, p.solution);
    });
  }
});
