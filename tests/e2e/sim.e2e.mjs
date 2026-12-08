#!/usr/bin/env node
// シミュレーション画面をブラウザで操作して確かめる（下書き表示ビルド dist/ に対して実行する）。
//   ATHENA_INCLUDE_DRAFTS=1 npx astro build && node tests/e2e/sim.e2e.mjs
import { startServer, launch } from './harness.mjs';

const { url, close } = await startServer();
const browser = await launch();
const shots = process.env.E2E_SHOTS;
const failures = [];
const check = (cond, msg) => { if (!cond) failures.push(msg); console.log(`${cond ? '✓' : '✗'} ${msg}`); };
const metric = async (page, label) => {
  const items = await page.locator('#sim-metrics > div').all();
  for (const it of items) {
    if ((await it.locator('dt').innerText()).startsWith(label)) return it.locator('dd').innerText();
  }
  return null;
};
// 数値入力欄に値を入れる（input イベントで再計算が走る）
const setParam = async (page, key, value) => {
  const input = page.locator(`input[type="number"][data-key="${key}"]`);
  // 「数値計算」の欄は閉じているので、必要なら開いてから入力する
  if (!(await input.isVisible())) await input.evaluate((el) => { el.closest('details').open = true; });
  await input.fill(String(value));
  await page.waitForTimeout(50);
};
// 結果が更新されるまで待つ（指標の文字列が変わるまで）
const settle = async (page, label, prev) => {
  for (let i = 0; i < 100; i++) {
    const v = await metric(page, label);
    if (v !== null && v !== prev && (await page.locator('#sim-app').getAttribute('aria-busy')) === 'false') return v;
    await page.waitForTimeout(30);
  }
  return metric(page, label);
};

try {
  // ---------------- HH（PC） ----------------
  const page = await browser.newPage({ viewport: { width: 1360, height: 900 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(`${url}/sim/hh/`);
  await page.waitForSelector('#sim-metrics > div');
  let n = await settle(page, '活動電位の数', null);
  check(n === '3 回', `既定条件（10 μA/cm²・40 ms）で活動電位 3 回（${n}）`);
  check(await page.locator('#plot-v canvas, #plot-i canvas, #plot-g canvas, #plot-s canvas').count() === 4, '膜電位・電流・ゲート変数・刺激の 4 つのグラフを描く');
  check((await page.locator('#plot-v').innerText()).includes('膜電位 V [mV]') || (await page.locator('#plot-v .u-axis').count()) > 0, '軸に単位付きのラベルがある');
  if (shots) await page.screenshot({ path: `${shots}/sim-hh-pc.png`, fullPage: false });

  await setParam(page, 'g_Na', 40);
  n = await settle(page, '活動電位の数', n);
  const peak = await metric(page, '頂点');
  check(n === '1 回' && parseFloat(peak) < 15, `最大 Na コンダクタンス 40 で 1 回・頂点が下がる（${n}・${peak}）`);

  // 不正な値は拒否して理由を出す
  await setParam(page, 'C_m', 0);
  await page.waitForTimeout(300);
  const st = await page.locator('#sim-status').innerText();
  check(st.includes('膜容量') && st.includes('範囲'), `不正な膜容量を拒否して理由を出す（${st.split('\n')[0]}）`);

  // 不安定な刻み幅は自動で下げる
  await setParam(page, 'C_m', 1);
  await setParam(page, 'g_Na', 300);
  await setParam(page, 'dt', 0.05);
  await page.waitForTimeout(400);
  check((await page.locator('#sim-status').innerText()).includes('不安定'), '不安定な刻み幅を自動で下げて知らせる');

  // 初期値に戻す
  await page.click('#reset');
  n = await settle(page, '活動電位の数', null);
  check(n === '3 回' && (await page.locator('input[type="number"][data-key="g_Na"]').inputValue()) === '120', '初期値に戻す');

  // 実験 1 の条件を読み込み、閾値を探す
  await page.click('#exp-threshold [data-preset]');
  await page.waitForTimeout(300);
  check((await page.locator('input[type="number"][data-key="t_dur"]').inputValue()) === '1', '実験課題の条件を読み込む');
  await page.click('#run-threshold');
  await page.waitForFunction(() => /約 \d/.test(document.getElementById('threshold-status').textContent), null, { timeout: 15000 });
  const th = await page.locator('#threshold-status').innerText();
  check(th.includes('6.92'), `1 ms の刺激の閾値が約 6.92 μA/cm²（${th}）`);

  // 実験 4：長い刺激で f-I を計算
  await page.click('#exp-fi [data-preset]');
  await page.fill('#sweep-lo', '5');
  await page.fill('#sweep-hi', '8');
  await page.fill('#sweep-step', '0.5');
  await page.click('#run-sweep');
  await page.waitForFunction(() => document.getElementById('sweep-status').textContent.includes('点を'), null, { timeout: 30000 });
  const sw = await page.locator('#sweep-status').innerText();
  check(sw.includes('6.5 μA/cm²'), `反復発火が 6.5 μA/cm² で始まる（${sw.slice(0, 60)}…）`);

  // 条件の保存と復元
  await page.click('#reset');
  await setParam(page, 'g_K', 18);
  await page.locator('details:has(#save-name) > summary').click();
  await page.fill('#save-name', 'gK を 18 に');
  await page.click('#save');
  await page.reload();
  await page.waitForSelector('#sim-metrics > div');
  check((await page.locator('input[type="number"][data-key="g_K"]').inputValue()) === '36', '再読み込みでは初期値から始まる');
  await page.locator('details:has(#save-name) > summary').click();
  await page.click('#saved-list [data-load="0"]');
  await page.waitForTimeout(300);
  check((await page.locator('input[type="number"][data-key="g_K"]').inputValue()) === '18', '保存した条件を読み込む');

  // URL で条件を共有
  await page.click('#share');
  await page.waitForTimeout(200);
  check(page.url().includes('g_K=18'), `条件を URL に入れる（${page.url().split('?')[1]}）`);
  const shared = await browser.newPage();
  await shared.goto(page.url());
  await shared.waitForSelector('#sim-metrics > div');
  check((await shared.locator('input[type="number"][data-key="g_K"]').inputValue()) === '18', 'URL から条件を復元する');
  await shared.close();

  // ブラウザの負荷：上限（40 万ステップ）の計算中も画面が固まらないこと
  await page.click('#reset');
  await setParam(page, 't_max', 1000);
  await setParam(page, 't_dur', 990);
  // 計算中もメインスレッドのタイマーが動くか（計算を Worker に任せている確認）
  await page.evaluate(() => { window.__ticks = 0; window.__tick = setInterval(() => window.__ticks++, 16); });
  const t0 = Date.now();
  await setParam(page, 'dt', 0.0025);
  await page.waitForFunction(() => /400,000/.test(document.getElementById('sim-metrics').textContent), null, { timeout: 30000 });
  const ticks = await page.evaluate(() => { clearInterval(window.__tick); return window.__ticks; });
  const calc = await metric(page, '計算時間');
  const steps = (await metric(page, '使った時間刻み')) ?? '';
  if (!steps) console.log('  status:', await page.locator('#sim-status').innerText(), '| metrics:', await page.locator('#sim-metrics').innerText());
  check(steps.includes('400,000'), `上限の 40 万ステップを計算する（${steps}）`);
  check(parseFloat(calc) < 5000, `上限の計算が 5 秒以内（${calc}、全体 ${Date.now() - t0} ms）`);
  check(ticks > 3, `計算中も画面のタイマーが動き続ける（${ticks} 回）`);
  check(errors.length === 0, `HH 画面の JavaScript エラーなし${errors.length ? '：' + errors.join(' / ') : ''}`);

  // ---------------- HH（スマホ） ----------------
  const m = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  await m.goto(`${url}/sim/hh/`);
  await m.waitForSelector('#sim-metrics > div');
  await m.waitForTimeout(500);
  const widths = await m.evaluate(() => [...document.querySelectorAll('.uplot')].map((e) => e.getBoundingClientRect().right));
  check(widths.length >= 4 && widths.every((r) => r <= 390 + 1), `スマホ幅でグラフが画面からはみ出さない（右端 ${Math.max(...widths).toFixed(0)} px）`);
  const docW = await m.evaluate(() => document.documentElement.scrollWidth);
  check(docW <= 391, `ページ全体に横スクロールが出ない（${docW} px）`);
  if (shots) {
    await m.screenshot({ path: `${shots}/sim-hh-mobile.png`, fullPage: false });
    await m.locator('#plot-v').scrollIntoViewIfNeeded();
    await m.screenshot({ path: `${shots}/sim-hh-mobile-plots.png`, fullPage: false });
  }

  // ---------------- LIF ----------------
  const l = await browser.newPage({ viewport: { width: 1360, height: 900 } });
  l.on('pageerror', (e) => errors.push(e.message));
  await l.goto(`${url}/sim/lif/`);
  await l.waitForSelector('#sim-metrics > div');
  let r = await settle(l, '発火頻度（解析解）', null);
  check(r === '63.0 Hz', `既定条件で解析解の発火頻度 63.0 Hz（${r}）`);
  const sim = await metric(l, '発火頻度（計算）');
  check(Math.abs(parseFloat(sim) - 63.0) < 0.1, `計算した発火頻度が解析解と一致（${sim}）`);
  await setParam(l, 'I_amp', 1.49);
  r = await settle(l, 'スパイクの数', null);
  check(r === '0 回', `レオベース直下（1.49 nA）では発火しない（${r}）`);
  await setParam(l, 'I_amp', 5);
  await setParam(l, 't_ref', 5);
  r = await settle(l, '発火頻度（解析解）', null);
  check(r === '116.7 Hz', `不応期 5 ms・5 nA で 116.7 Hz（${r}）`);
  await setParam(l, 'V_reset', -40);
  await l.waitForTimeout(300);
  check((await l.locator('#sim-status').innerText()).includes('リセット電位は閾値電位より低く'), 'リセット電位が閾値以上の条件を拒否する');
  check(await l.locator('#plot-cmp canvas').count() === 1, 'HH モデルとの比較の f-I 曲線を描く');
  if (shots) await l.screenshot({ path: `${shots}/sim-lif-pc.png`, fullPage: false });
  check(errors.length === 0, `LIF 画面の JavaScript エラーなし${errors.length ? '：' + errors.join(' / ') : ''}`);
} finally {
  await browser.close();
  close();
}

if (failures.length) {
  console.error(`\n✗ ${failures.length} 件の確認に失敗`);
  process.exit(1);
}
console.log('\n✓ シミュレーション画面を確認した');
