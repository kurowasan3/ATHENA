#!/usr/bin/env node
// 講義ページをスマホ幅で開き、表示の崩れを確かめる（下書き表示ビルド dist/ に対して実行する）。
// - 公開中（L1 以上）の講義と、STRICT に挙げた章の講義は、問題があれば失敗にする
// - それ以外の下書きは、問題を一覧に出すだけにする（あとで直す対象）
// あわせて、第 1 章の単位付きの数値解答が演習画面で正しく採点されることを確かめる。
import { startServer, launch } from './harness.mjs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import fs from 'node:fs';
import { loadContent } from '../../src/lib/content/load.mjs';

const STRICT = ['mn.membrane.'];
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const { lectures } = loadContent(root);
const { url, close } = await startServer();
const browser = await launch();
const failures = [];
const check = (cond, msg) => { if (!cond) failures.push(msg); console.log(`${cond ? '✓' : '✗'} ${msg}`); };

try {
  for (const l of lectures) {
    // このビルドに含まれていない講義（公開ビルドの L0）は飛ばす
    if (!fs.existsSync(path.join(root, 'dist', 'lectures', l.id, 'index.html'))) continue;
    const strict = l.verification.level !== 'L0' || STRICT.some((p) => l.id.startsWith(p));
    const page = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(`${url}/lectures/${l.id}/`);
    await page.waitForTimeout(150);
    const r = await page.evaluate(() => {
      document.querySelectorAll('details').forEach((d) => { d.open = true; });
      const W = document.documentElement.clientWidth;
      return {
        docOverflow: document.documentElement.scrollWidth - W,
        wideEquations: [...document.querySelectorAll('.katex-display')].filter((d) => d.scrollWidth > d.clientWidth + 2).length,
        katexErrors: document.querySelectorAll('.katex-error').length,
      };
    });
    const ok = r.docOverflow <= 1 && r.wideEquations === 0 && r.katexErrors === 0 && errors.length === 0;
    const detail = `横はみ出し ${r.docOverflow} px・幅を超える式 ${r.wideEquations}・数式エラー ${r.katexErrors}・JS エラー ${errors.length}`;
    if (strict) check(ok, `${l.id}（スマホ幅）：${detail}`);
    else if (!ok) console.log(`  （参考・下書き）${l.id}：${detail}`);
    await page.close();
  }

  // 単位付きの数値解答（μF/cm²）を演習画面で採点する
  const page = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  await page.goto(`${url}/practice?lecture=mn.membrane.03&start=1`);
  await page.waitForSelector('#card .statement');
  for (let i = 0; i < 10; i++) {
    if ((await page.locator('#card .statement').innerText()).includes('比誘電率 2.1')) break;
    await page.click('#skip-btn');
    await page.waitForTimeout(100);
  }
  const found = (await page.locator('#card .statement').innerText()).includes('比誘電率 2.1');
  check(found, '比膜容量の問題（p.mn.membrane.0013）に進める');
  if (found) {
    await page.locator('#in-0').fill('0.62 μF/cm²');
    await page.click('#answer-form button[type="submit"]');
    await page.waitForSelector('#feedback .result');
    check((await page.locator('#feedback .result').innerText()).includes('正解'), '単位付きの解答「0.62 μF/cm²」を正解と判定する');
  }
} finally {
  await browser.close();
  close();
}

if (failures.length) {
  console.error(`\n✗ ${failures.length} 件の確認に失敗`);
  process.exit(1);
}
console.log('\n✓ 講義ページの表示を確認した');
