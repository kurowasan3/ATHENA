import { describe, it, expect } from 'vitest';
import { renderMarkdown } from '../src/lib/content/markdown.mjs';
import { layerize } from '../src/lib/graph.mjs';

describe('講義本文の描画', () => {
  it('固定ブロックを見出し付きの section にする', async () => {
    const { html } = await renderMarkdown(':::definition[膜電位]\n本文 $V$\n:::');
    expect(html).toContain('class="block block-definition"');
    expect(html).toContain('定義');
    expect(html).toContain('膜電位');
    expect(html).toContain('class="katex"');
  });
  it('臨床情報ブロックには教育目的の注意書きが自動で付く', async () => {
    const { html } = await renderMarkdown(':::clinical\n脳卒中の例\n:::');
    expect(html).toContain('診断や治療の助言ではありません');
  });
  it('導出ブロックの各段に番号を付ける', async () => {
    const { html } = await renderMarkdown(':::derivation\n一段目\n\n$$\na=b\n$$\n\n三段目\n:::');
    expect(html).toContain('data-steps="3"');
    expect(html).toContain('data-step="3"');
  });
  it('使えないブロック名はエラーにする', async () => {
    await expect(renderMarkdown(':::theorem\nx\n:::', { source: 't.md' })).rejects.toThrow(/theorem/);
  });
  it('数式の誤りはエラーにする', async () => {
    await expect(renderMarkdown('$\\frac{1}{$', { source: 't.md' })).rejects.toThrow(/t\.md/);
  });
  it('「1:2」のような文字列を誤ってブロック扱いしない', async () => {
    const { html } = await renderMarkdown('比は a:b である');
    expect(html).toContain('a:b');
  });
  it('目次の文字列に MathML の重複が混ざらない', async () => {
    const { toc } = await renderMarkdown('## なぜ $n^4$ なのか');
    expect(toc[0].text).not.toMatch(/n4n/);
    expect(toc[0].html).toContain('katex');
  });
});

describe('依存グラフの層分け', () => {
  it('前提の深さで層に分ける', () => {
    const { layers } = layerize([
      { id: 'a' },
      { id: 'b', prerequisites: ['a'] },
      { id: 'c', prerequisites: ['a', 'b'] },
    ]);
    expect(layers).toEqual([['a'], ['b'], ['c']]);
  });
});
