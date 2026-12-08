// シミュレーション画面の動き：入力 → Web Worker で計算 → uPlot のデータを差し替えて描画。
// - 入力中は最新の条件だけを計算する（計算中に来た古い要求は捨てる）
// - グラフは最初に 1 度だけ作り、以後は setData でデータだけを替える（再描画を最小にする）
import uPlot from 'uplot';
import 'uplot/dist/uPlot.min.css';

const data = JSON.parse(document.getElementById('sim-data').textContent);
const { model, simId, params: SPEC, defaults: DEFAULTS, hhStandardFI, fiAmps } = data;
const root = document.getElementById('sim-app');
const form = document.getElementById('sim-form');
const statusEl = document.getElementById('sim-status');
const metricsEl = document.getElementById('sim-metrics');
const SAVE_KEY = `athena.sim.${simId}.saved`;

const worker = new Worker(new URL('./sim.worker.js', import.meta.url), { type: 'module' });
let seq = 0;
let busy = false;
let pending = false;
const waiters = new Map();
worker.onmessage = (e) => {
  const m = e.data;
  if (m.progress !== undefined) {
    waiters.get(m.id)?.progress?.(m.progress);
    return;
  }
  const w = waiters.get(m.id);
  waiters.delete(m.id);
  w?.resolve(m);
};
function ask(msg, progress) {
  const id = ++seq;
  return new Promise((resolve) => {
    waiters.set(id, { resolve, progress });
    worker.postMessage({ id, model, ...msg });
  });
}

// ---------- 入力 ----------
function readParams() {
  const p = {};
  for (const s of SPEC) {
    const el = form.querySelector(`input[type="number"][data-key="${s.key}"]`);
    p[s.key] = el.value === '' ? NaN : Number(el.value);
  }
  return p;
}
function writeParams(p) {
  for (const s of SPEC) {
    if (p[s.key] === undefined) continue;
    form.querySelectorAll(`[data-key="${s.key}"]`).forEach((el) => { el.value = p[s.key]; });
  }
}
form.addEventListener('input', (e) => {
  const el = e.target;
  if (!el.dataset.key) return;
  // スライダーと数値入力を連動させる
  form.querySelectorAll(`[data-key="${el.dataset.key}"]`).forEach((o) => { if (o !== el) o.value = el.value; });
  schedule();
});

// ---------- 計算の予約（最新の条件だけを計算する） ----------
let frame = 0;
function schedule() {
  cancelAnimationFrame(frame);
  frame = requestAnimationFrame(run);
}
async function run() {
  if (busy) {
    pending = true;
    return;
  }
  busy = true;
  root.setAttribute('aria-busy', 'true');
  const params = readParams();
  const res = await ask({ kind: 'run', params, amps: fiAmps });
  busy = false;
  root.setAttribute('aria-busy', 'false');
  if (pending) {
    pending = false;
    schedule();
  }
  show(res, params);
}

// ---------- グラフ ----------
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const plots = [];
function axisStyle() {
  return { stroke: css('--ink-2'), grid: { stroke: css('--line-2'), width: 1 }, ticks: { stroke: css('--line'), width: 1 }, font: '11px system-ui, sans-serif', labelFont: '12px system-ui, sans-serif' };
}
function makePlot(el, { yLabel, series, height, yRange, xLabel = '時間 [ms]', scatter = false, xKey = 'x' }) {
  const w = Math.max(280, el.clientWidth);
  const opts = {
    width: w,
    height,
    cursor: scatter ? { drag: { x: false, y: false } } : { sync: { key: `sim-${simId}`, setSeries: false }, drag: { x: true, y: false } },
    legend: { live: true },
    scales: { x: { time: false }, y: yRange ? { range: yRange } : { auto: true } },
    axes: [{ ...axisStyle(), label: xLabel, size: 38 }, { ...axisStyle(), label: yLabel, size: 56 }],
    series: [{ label: xKey === 'x' ? 't' : xKey }, ...series.map((s) => ({
      label: s.label, stroke: css(s.color), width: s.width ?? 1.5, dash: s.dash,
      points: s.points ? { show: true, size: 6, fill: css(s.color), stroke: css(s.color) } : { show: false },
      paths: s.points ? () => null : undefined,
      value: (u, v) => (v == null ? '—' : (Math.abs(v) >= 100 ? v.toFixed(1) : v.toFixed(3))),
    }))],
  };
  const u = new uPlot(opts, [[], ...series.map(() => [])], el);
  plots.push({ u, el });
  return u;
}
const ro = new ResizeObserver(() => {
  for (const { u, el } of plots) u.setSize({ width: Math.max(280, el.clientWidth), height: u.height });
});

const small = matchMedia('(max-width: 860px)').matches;
const H = small ? 150 : 180;
let P = {};
function buildPlots() {
  for (const { u } of plots) u.destroy();
  plots.length = 0;
  const box = (id) => document.getElementById(id);
  if (model === 'hh') {
    P.V = makePlot(box('plot-v'), { yLabel: '膜電位 V [mV]', height: H + 40, series: [{ label: 'V', color: '--sim-v', width: 2 }] });
    P.I = makePlot(box('plot-i'), { yLabel: '電流密度 [μA/cm²]', height: H, series: [{ label: 'I_Na', color: '--sim-na' }, { label: 'I_K', color: '--sim-k' }, { label: 'I_L', color: '--sim-l' }] });
    P.G = makePlot(box('plot-g'), { yLabel: 'ゲート変数（0〜1）', height: H, yRange: [0, 1], series: [{ label: 'm', color: '--sim-m' }, { label: 'h', color: '--sim-h' }, { label: 'n', color: '--sim-n' }] });
    P.S = makePlot(box('plot-s'), { yLabel: 'I_ext [μA/cm²]', height: H, series: [{ label: 'I_ext', color: '--sim-stim' }] });
    P.FI = makePlot(box('plot-fi'), { yLabel: '発火頻度 [Hz]', xLabel: '刺激電流 [μA/cm²]', height: H, scatter: true, xKey: 'I', series: [{ label: '発火頻度', color: '--sim-v', points: true }] });
  } else {
    P.V = makePlot(box('plot-v'), { yLabel: '膜電位 V [mV]', height: H + 40, series: [{ label: 'V', color: '--sim-v', width: 2 }, { label: 'V_th', color: '--sim-th', dash: [5, 4], width: 1 }, { label: 'V_reset', color: '--sim-l', dash: [2, 4], width: 1 }] });
    P.S = makePlot(box('plot-s'), { yLabel: 'I [nA]', height: Math.round(H * 0.8), series: [{ label: 'I', color: '--sim-stim' }] });
    P.FI = makePlot(box('plot-fi'), { yLabel: '発火頻度 [Hz]', xLabel: '入力電流 [nA]', height: H + 20, scatter: true, xKey: 'I', series: [{ label: 'LIF（解析解）', color: '--sim-v', width: 2 }, { label: '今の条件', color: '--sim-na', points: true }] });
    if (hhStandardFI) {
      P.CMP = makePlot(box('plot-cmp'), { yLabel: '発火頻度 [Hz]', xLabel: '刺激電流 [μA/cm²]', height: H, scatter: true, xKey: 'I', series: [{ label: 'HH（標準パラメータ）', color: '--sim-k', points: true }] });
      P.CMP.setData([hhStandardFI.map((d) => d.I_amp), hhStandardFI.map((d) => d.rate_hz ?? 0)]);
    }
  }
  plots.forEach(({ el }) => ro.observe(el));
  if (lastShown) show(lastShown.res, lastShown.params);
}

// ---------- 結果の表示 ----------
let lastShown = null;
const fmt = (x, d = 1) => (x == null || !Number.isFinite(x) ? '—' : x.toFixed(d));
function show(res, params) {
  lastShown = { res, params };
  const msgs = [...(res.errors ?? []).map((e) => `<li class="err">${e}</li>`), ...(res.notices ?? []).map((n) => `<li>${n}</li>`)];
  statusEl.innerHTML = msgs.length ? `<ul>${msgs.join('')}</ul>` : '';
  form.querySelectorAll('input').forEach((el) => el.removeAttribute('aria-invalid'));
  if (!res.series) {
    metricsEl.innerHTML = '<p class="muted small">条件を直すと結果を表示する。</p>';
    return;
  }
  const s = res.series;
  if (model === 'hh') {
    P.V.setData([s.t, s.V]);
    P.I.setData([s.t, s.I_Na, s.I_K, s.I_L]);
    P.G.setData([s.t, s.m, s.h, s.n]);
    P.S.setData([s.t, s.I_stim]);
    const f = res.features;
    const sp = f.spikes[0];
    metricsEl.innerHTML = [
      ['活動電位の数', `${f.count} 回`],
      ['最初の発火', sp ? `${fmt(sp.time, 2)} ms` : '—'],
      ['頂点', sp ? `${fmt(sp.peak, 1)} mV` : '—'],
      ['後過分極の最小値', sp?.trough != null ? `${fmt(sp.trough, 1)} mV` : '—'],
      ['発火頻度（刺激の後半）', f.rate_hz ? `${fmt(f.rate_hz, 1)} Hz` : '—'],
      ['膜電位の範囲', `${fmt(f.min_V, 1)} 〜 ${fmt(f.max_V, 1)} mV`],
      ['使った時間刻み', `${res.params.dt_used} ms（${res.params.steps.toLocaleString()} ステップ）`],
      ['計算時間', `${fmt(res.ms, 0)} ms`],
    ].map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('');
  } else {
    const th = s.t.map(() => res.params.V_th);
    const rs = s.t.map(() => res.params.V_reset);
    P.V.setData([s.t, s.V, th, rs]);
    P.S.setData([s.t, s.I]);
    const fi = res.fi;
    P.FI.setData([fi.map((d) => d.I_amp), fi.map((d) => d.rate_hz), fi.map((d) => (Math.abs(d.I_amp - res.params.I_amp) < 1e-9 ? res.features.rate_hz ?? 0 : null))]);
    const f = res.features;
    metricsEl.innerHTML = [
      ['スパイクの数', `${f.count} 回`],
      ['最初のスパイク', f.first_spike != null ? `${fmt(f.first_spike, 2)} ms` : '—'],
      ['発火頻度（計算）', f.rate_hz ? `${fmt(f.rate_hz, 1)} Hz` : '—'],
      ['発火頻度（解析解）', `${fmt(f.analytic_rate_hz, 1)} Hz`],
      ['レオベース（発火が始まる電流）', `${fmt(res.rheobase, 3)} nA`],
      ['不応期による上限', res.params.t_ref > 0 ? `${fmt(1000 / res.params.t_ref, 0)} Hz` : 'なし'],
      ['計算時間', `${fmt(res.ms, 0)} ms`],
    ].map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('');
  }
}

// ---------- HH の道具：f-I 掃引・閾値探索 ----------
document.getElementById('run-sweep')?.addEventListener('click', async (e) => {
  const btn = e.currentTarget;
  const out = document.getElementById('sweep-status');
  const lo = Number(document.getElementById('sweep-lo').value);
  const hi = Number(document.getElementById('sweep-hi').value);
  const step = Number(document.getElementById('sweep-step').value);
  if (!(hi > lo) || !(step > 0) || (hi - lo) / step > 80) {
    out.textContent = '範囲と刻みを確かめる（点の数は 80 以下）';
    return;
  }
  const amps = [];
  for (let x = lo; x <= hi + 1e-9; x += step) amps.push(Math.round(x * 1000) / 1000);
  btn.disabled = true;
  const params = readParams();
  const res = await ask({ kind: 'sweep', params, amps }, (f) => { out.textContent = `計算中… ${Math.round(f * 100)}%`; });
  btn.disabled = false;
  if (!res.ok) {
    out.textContent = res.errors?.join(' / ');
    return;
  }
  P.FI.setData([res.sweep.map((d) => d.I_amp), res.sweep.map((d) => d.rate_hz ?? 0)]);
  const firing = res.sweep.filter((d) => d.rate_hz);
  out.textContent = `${amps.length} 点を ${Math.round(res.ms)} ms で計算した。${firing.length ? `反復発火が始まる最小の電流（この刻みで）：${firing[0].I_amp} μA/cm²、そのときの頻度 ${firing[0].rate_hz.toFixed(1)} Hz` : 'この範囲では反復発火しない'}（刺激の持続時間は今の設定を使う）`;
});

document.getElementById('run-threshold')?.addEventListener('click', async (e) => {
  const btn = e.currentTarget;
  const out = document.getElementById('threshold-status');
  btn.disabled = true;
  out.textContent = '探索中…';
  const res = await ask({ kind: 'threshold', params: readParams() });
  btn.disabled = false;
  const th = res.threshold;
  out.textContent = th?.ok
    ? `今の刺激の開始時刻・持続時間で、活動電位が起こる最小の電流は約 ${th.threshold.toFixed(2)} μA/cm²（二分法、精度 0.01）`
    : `見つからなかった：${th?.note ?? res.errors?.join(' / ')}`;
});

// ---------- 初期値・条件の保存・共有 ----------
document.getElementById('reset')?.addEventListener('click', () => {
  writeParams(DEFAULTS);
  schedule();
});

function loadSaved() {
  try {
    return JSON.parse(localStorage.getItem(SAVE_KEY) ?? '[]');
  } catch {
    return [];
  }
}
function storeSaved(list) {
  try {
    localStorage.setItem(SAVE_KEY, JSON.stringify(list));
  } catch {}
}
function renderSaved() {
  const el = document.getElementById('saved-list');
  const list = loadSaved();
  el.innerHTML = list.length
    ? list.map((s, i) => `<li><button type="button" data-load="${i}">${s.name.replace(/[&<>"']/g, '')}</button> <button type="button" class="small" data-del="${i}" aria-label="${s.name.replace(/[&<>"']/g, '')} を削除">削除</button></li>`).join('')
    : '<li class="muted small">保存した条件はまだない。</li>';
}
document.getElementById('save')?.addEventListener('click', () => {
  const nameEl = document.getElementById('save-name');
  const name = (nameEl.value || '').trim() || `条件 ${new Date().toLocaleString('ja-JP')}`;
  const list = loadSaved().filter((s) => s.name !== name);
  list.unshift({ name, params: readParams(), saved_at: new Date().toISOString() });
  storeSaved(list.slice(0, 30));
  nameEl.value = '';
  renderSaved();
});
document.getElementById('saved-list')?.addEventListener('click', (e) => {
  const t = e.target.closest('button');
  if (!t) return;
  const list = loadSaved();
  if (t.dataset.load !== undefined) {
    writeParams(list[Number(t.dataset.load)].params);
    schedule();
  } else if (t.dataset.del !== undefined) {
    list.splice(Number(t.dataset.del), 1);
    storeSaved(list);
    renderSaved();
  }
});
document.getElementById('share')?.addEventListener('click', async () => {
  const p = readParams();
  const q = new URLSearchParams();
  for (const s of SPEC) if (p[s.key] !== DEFAULTS[s.key]) q.set(s.key, String(p[s.key]));
  const url = `${location.origin}${location.pathname}${q.toString() ? '?' + q : ''}`;
  history.replaceState(null, '', url);
  const out = document.getElementById('share-status');
  try {
    await navigator.clipboard.writeText(url);
    out.textContent = 'この条件の URL をコピーした。';
  } catch {
    out.textContent = `この条件の URL：${url}`;
  }
});

// 実験課題の「条件を読み込む」
document.querySelectorAll('[data-preset]').forEach((b) => b.addEventListener('click', () => {
  writeParams({ ...DEFAULTS, ...JSON.parse(b.dataset.preset) });
  schedule();
  root.scrollIntoView({ behavior: 'smooth', block: 'start' });
}));

// ---------- 起動 ----------
const fromUrl = {};
const q = new URLSearchParams(location.search);
for (const s of SPEC) if (q.has(s.key)) fromUrl[s.key] = Number(q.get(s.key));
writeParams({ ...DEFAULTS, ...fromUrl });
renderSaved();
buildPlots();
new MutationObserver(() => buildPlots()).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
schedule();
