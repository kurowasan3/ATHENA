#!/usr/bin/env node
// 演習の一連の流れをブラウザで確かめる（下書き表示ビルド dist/ に対して実行する）。
//   ATHENA_INCLUDE_DRAFTS=1 npx astro build && node tests/e2e/practice.e2e.mjs
// 環境変数 CHROME_PATH で Chrome の場所を指定できる（既定は /usr/bin/google-chrome）。
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../dist');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
const server = http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  let file = path.join(root, p);
  if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, 'index.html');
  if (!fs.existsSync(file)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] ?? 'application/octet-stream' });
  fs.createReadStream(file).pipe(res);
});
await new Promise((r) => server.listen(0, r));
const url = `http://localhost:${server.address().port}`;

const shots = process.env.E2E_SHOTS;
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', args: ['--no-sandbox'] });
const failures = [];
const check = (cond, msg) => { if (!cond) failures.push(msg); console.log(`${cond ? '✓' : '✗'} ${msg}`); };

try {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));

  // 1. 講義から演習へ（講義別・すぐ開始）
  await page.goto(`${url}/practice?lecture=mn.membrane.01&start=1`);
  await page.waitForSelector('#card .statement');
  check(await page.locator('#session-head').innerText().then((t) => t.includes('1 /')), '講義別の演習が始まる');

  // 1 問目（やさしい順）：数値問題に誤答 → 不正解として記録
  const first = await page.locator('#card .statement').innerText();
  const input = page.locator('#in-0');
  await input.fill('12345');
  await page.click('#answer-form button[type="submit"]');
  await page.waitForSelector('#feedback .result');
  check((await page.locator('#feedback .result').innerText()).includes('不正解'), `誤答を不正解と判定する（${first.slice(0, 20)}…）`);
  check(await page.locator('#feedback .solution').isVisible(), '採点後に解説が出る');
  if (shots) await page.screenshot({ path: `${shots}/practice-wrong.png`, fullPage: true });

  // 2 問目へ：式の問題を探して、等価な別表記で正解する
  const attempts1 = await page.evaluate(() => JSON.parse(localStorage.getItem('athena.attempts.v1') || '[]'));
  check(attempts1.length === 1 && attempts1[0].correct === false, '誤答が端末内に記録される');

  // 2. 式の問題（p.mn.membrane.0006）を単元別で探す
  await page.goto(`${url}/practice?mode=chapter&chapter=mn.membrane`);
  await page.selectOption('select[name="count"]', '999');
  await page.click('#setup button[type="submit"]');
  await page.waitForSelector('#card .statement');
  for (let k = 0; k < 20; k++) {
    if (await page.locator('#pv-0').count()) break;
    await page.click('#skip-btn');
    await page.waitForTimeout(50);
  }
  const stmt = await page.locator('#card .statement').innerText();
  check(await page.locator('#pv-0').count() === 1, `式の入力欄がある問題に進める（${stmt.slice(0, 24)}…）`);
  // あいまいな書き方は採点せずに理由を出す
  await page.locator('#in-0').fill('R T/(z F) ln(c_out/c_in)');
  await page.click('#answer-form button[type="submit"]');
  await page.waitForTimeout(100);
  check((await page.locator('#feedback').innerText()).includes('記録しない'), 'あいまいな式は採点・記録しない');
  // 正しい別表記
  await page.locator('#in-0').fill('-R*T/(z*F)*ln(c_in/c_out)');
  await page.waitForFunction(() => document.querySelector('#pv-0 .katex'), null, { timeout: 5000 }).catch(() => {});
  check(await page.locator('#pv-0 .katex').count() > 0, '入力した式が KaTeX で表示される');
  if (shots) await page.screenshot({ path: `${shots}/practice-expression.png`, fullPage: true });
  await page.click('#answer-form button[type="submit"]');
  await page.waitForSelector('#feedback .result');
  check((await page.locator('#feedback .result').innerText()).startsWith('正解'), '等価な別表記を正解と判定する');
  await page.click('[data-rate="easy"]');

  // 3. 自己採点の問題（p.mn.membrane.0012）
  await page.click('[data-next]');
  for (let k = 0; k < 20; k++) {
    if (await page.locator('textarea#in-0').count()) break;
    await page.click('#skip-btn');
    await page.waitForTimeout(50);
  }
  check(await page.locator('textarea#in-0').count() === 1, '自己採点の問題に進める');
  await page.click('#answer-form button[type="submit"]');
  await page.waitForSelector('.rubric input');
  const boxes = page.locator('.rubric input');
  await boxes.nth(0).check();
  await boxes.nth(1).check();
  await page.click('#self-save');
  await page.waitForSelector('#feedback .result');
  check((await page.locator('#feedback .result').innerText()).includes('2 / 3'), '自己採点を記録する');

  const attempts = await page.evaluate(() => JSON.parse(localStorage.getItem('athena.attempts.v1') || '[]'));
  check(attempts.length === 3, `解答が 3 件記録される（${attempts.length} 件）`);
  check(attempts.some((a) => a.kind === 'self' && Math.abs(a.score - 2 / 3) < 1e-9), '自己採点の得点が記録される');
  check(attempts.some((a) => a.self_rating === 'easy'), '手応えの自己評価が記録される');

  // 4. 誤答は 10 分後に再出題。時計を進めて復習とダッシュボードに出ることを確かめる
  await page.evaluate(() => {
    const list = JSON.parse(localStorage.getItem('athena.attempts.v1'));
    for (const a of list) a.created_at = new Date(Date.parse(a.created_at) - 2 * 864e5).toISOString();
    localStorage.setItem('athena.attempts.v1', JSON.stringify(list));
  });
  await page.goto(`${url}/practice`);
  const due = Number(await page.locator('#due-count').innerText());
  const wrong = Number(await page.locator('#wrong-count').innerText());
  check(due === 3, `2 日後には 3 問とも復習予定に出る（${due}）`);
  check(wrong === 1, `誤答の再出題が 1 問（${wrong}）`);

  await page.goto(`${url}/`);
  await page.waitForSelector('#review .stat');
  check((await page.locator('#review .stat').innerText()) === '3', 'ダッシュボードに復習予定が出る');
  check(await page.locator('#next li').count() > 0, 'ダッシュボードに「次に学ぶこと」が出る');
  if (shots) await page.screenshot({ path: `${shots}/dashboard.png`, fullPage: true });

  await page.goto(`${url}/stats`);
  await page.waitForSelector('#by-chapter table');
  check((await page.locator('#s-total').innerText()) === '3', '学習記録に解答回数が出る');
  check(await page.locator('#mastery table tr').count() > 1, '概念ごとの理解度が出る');
  if (shots) await page.screenshot({ path: `${shots}/stats.png`, fullPage: true });

  check(errors.length === 0, `ページの JavaScript エラーなし${errors.length ? '：' + errors.join(' / ') : ''}`);
} finally {
  await browser.close();
  server.close();
}

if (failures.length) {
  console.error(`\n✗ ${failures.length} 件の確認に失敗`);
  process.exit(1);
}
console.log('\n✓ 演習の一連の流れを確認した');
