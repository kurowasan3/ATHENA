#!/usr/bin/env node
// スマホ幅（390 px）で、講義ページの中の幅を超える数式と、画面からはみ出す要素を列挙する（下書きビルド dist/ に対して使う）。
// 使い方: node scripts/find-wide-math.mjs mn.synapse.01 [mn.synapse.02 ...]
import { startServer, launch } from '../tests/e2e/harness.mjs';

const ids = process.argv.slice(2);
const { url, close } = await startServer();
const browser = await launch();
try {
  for (const id of ids) {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
    await page.goto(`${url}/lectures/${id}/`);
    await page.waitForTimeout(150);
    const wide = await page.evaluate(() => {
      document.querySelectorAll('details').forEach((d) => { d.open = true; });
      return [...document.querySelectorAll('.katex-display')]
        .filter((d) => d.scrollWidth > d.clientWidth + 2)
        .map((d) => ({ over: d.scrollWidth - d.clientWidth, tex: d.querySelector('annotation')?.textContent?.slice(0, 160) }));
    });
    const over = await page.evaluate(() => {
      const W = document.documentElement.clientWidth;
      const sticks = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.right > W + 1; };
      return [...document.querySelectorAll('body *')]
        .filter((e) => !e.closest('.katex-mathml, .katex-display') && sticks(e) && !(e.parentElement && sticks(e.parentElement)))
        .slice(0, 5)
        .map((e) => ({ tag: e.tagName, cls: e.className?.toString?.() ?? '', right: Math.round(e.getBoundingClientRect().right - W), text: (e.textContent || '').slice(0, 80) }));
    });
    console.log(id, wide.length ? wide : 'なし', over.length ? over : '');
    await page.close();
  }
} finally {
  await browser.close();
  await close();
}
