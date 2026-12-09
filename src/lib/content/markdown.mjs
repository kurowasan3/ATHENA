// 講義本文・レジュメ・問題文を HTML にする。数式は KaTeX でビルド時に描画する。
// 固定ブロック（:::definition など）は section 要素に変換し、種類ごとの見出しを付ける。

import { unified } from 'unified';
import remarkParse from 'remark-parse';
import remarkGfm from 'remark-gfm';
import remarkDirective from 'remark-directive';
import remarkMath from 'remark-math';
import remarkRehype from 'remark-rehype';
import rehypeKatex from 'rehype-katex';
import rehypeStringify from 'rehype-stringify';
import { visit, SKIP } from 'unist-util-visit';
import { toString as hastToString } from 'hast-util-to-string';
import { toHtml } from 'hast-util-to-html';
import { BLOCK_KINDS } from './ids.mjs';

const CLINICAL_NOTE = 'この情報は教育目的のものであり、診断や治療の助言ではありません。個別の判断は医師に相談してください。';

/** remark-directive の結果を固定ブロックへ変換する。使えない名前はビルドエラーにする。 */
function remarkAthenaBlocks() {
  return (tree, file) => {
    visit(tree, (node, index, parent) => {
      if (node.type === 'containerDirective') {
        const kind = node.name;
        if (!(kind in BLOCK_KINDS)) {
          file.fail(`ブロック「${kind}」は使えない（使えるもの: ${Object.keys(BLOCK_KINDS).join(', ')}）`, node);
        }
        let labelChildren = [];
        if (node.children[0]?.data?.directiveLabel) labelChildren = node.children.shift().children;
        const header = {
          type: 'paragraph',
          data: { hName: 'header', hProperties: { className: ['block-head'] } },
          children: [
            { type: 'strong', data: { hProperties: { className: ['block-kind'] } }, children: [{ type: 'text', value: BLOCK_KINDS[kind] }] },
            ...(labelChildren.length ? [{ type: 'text', value: '　' }, { type: 'emphasis', data: { hName: 'span', hProperties: { className: ['block-title'] } }, children: labelChildren }] : []),
          ],
        };
        const body = { type: 'blockBody', data: { hName: 'div', hProperties: { className: ['block-body'] } }, children: node.children };
        const children = [header, body];
        if (kind === 'clinical') {
          children.push({
            type: 'paragraph',
            data: { hProperties: { className: ['block-note'] } },
            children: [{ type: 'text', value: CLINICAL_NOTE }],
          });
        }
        node.data = { hName: 'section', hProperties: { className: ['block', `block-${kind}`], dataBlock: kind } };
        node.children = children;
        return;
      }
      // 意図しない :name / ::name は元の文字列に戻す（例「比 a:b」が誤って解釈されるのを防ぐ）
      if ((node.type === 'textDirective' || node.type === 'leafDirective') && parent && index != null) {
        const colons = node.type === 'textDirective' ? ':' : '::';
        const replacement = [{ type: 'text', value: colons + node.name }];
        if (node.children?.length) replacement.push({ type: 'text', value: '[' }, ...node.children, { type: 'text', value: ']' });
        const wrapped = node.type === 'leafDirective' ? [{ type: 'paragraph', children: replacement }] : replacement;
        parent.children.splice(index, 1, ...wrapped);
        return [SKIP, index];
      }
    });
  };
}

/** h2・h3 に id を振り、目次を file.data.toc に入れる。 */
function rehypeToc() {
  return (tree, file) => {
    const toc = [];
    let n = 0;
    visit(tree, 'element', (node) => {
      if (node.tagName !== 'h2' && node.tagName !== 'h3') return;
      n++;
      const id = `sec-${n}`;
      node.properties = { ...node.properties, id };
      // text は数式の MathML 部分を除いた読み上げ用、html は KaTeX 描画済みの見出し（目次で表示する）
      const visible = { ...node, children: node.children.map(stripMathml) };
      toc.push({ id, depth: node.tagName === 'h2' ? 2 : 3, text: hastToString(visible), html: toHtml(node.children) });
    });
    file.data.toc = toc;
  };
}

function stripMathml(node) {
  if (node.type !== 'element') return node;
  if (node.properties?.className?.includes('katex-mathml')) return { type: 'text', value: '' };
  return { ...node, children: (node.children ?? []).map(stripMathml) };
}

/** rehype-katex は数式の誤りを赤字で埋め込むだけなので、ここで検出してビルドを止める。 */
function rehypeFailOnMathError() {
  return (tree, file) => {
    visit(tree, 'element', (node) => {
      if (node.properties?.className?.includes('katex-error')) {
        file.fail(`数式の誤り: ${node.properties.title ?? hastToString(node)}`, node);
      }
    });
  };
}

/** 導出ブロックの各段（段落・数式）に印を付ける。表示側の JS が「次の行を表示」に使う。 */
function rehypeDerivationSteps() {
  return (tree) => {
    visit(tree, 'element', (node) => {
      if (node.tagName !== 'section' || !node.properties?.className?.includes('block-derivation')) return;
      const body = node.children.find((c) => c.tagName === 'div' && c.properties?.className?.includes('block-body'));
      if (!body) return;
      let step = 0;
      for (const child of body.children) {
        if (child.type !== 'element') continue;
        step++;
        child.properties = { ...child.properties, dataStep: String(step) };
      }
      node.properties.dataSteps = String(step);
    });
  };
}

function processor() {
  return unified()
    .use(remarkParse)
    .use(remarkGfm) // 表（| a | b |）。これがないと表が記号のまま表示される
    .use(remarkDirective)
    .use(remarkMath)
    .use(remarkAthenaBlocks)
    .use(remarkRehype)
    .use(rehypeKatex, { strict: 'ignore', output: 'htmlAndMathml' })
    .use(rehypeFailOnMathError)
    .use(rehypeDerivationSteps)
    .use(rehypeToc)
    .use(rehypeStringify);
}

/** Markdown を HTML と目次にする。数式の誤りやブロック名の誤りは例外になる。 */
export async function renderMarkdown(markdown, { source = '' } = {}) {
  try {
    const file = await processor().process(markdown ?? '');
    return { html: String(file), toc: file.data.toc ?? [] };
  } catch (e) {
    throw new Error(`${source}: Markdown の描画に失敗: ${e.message}`);
  }
}
