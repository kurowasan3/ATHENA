#!/usr/bin/env node
// ブラウザと同じシミュレーションのコードを実行し、結果を JSON で標準出力に書く（Python の独立検算用）。
//   node scripts/sim-dump.mjs '{"model":"hh","params":{...},"sample_ms":0.5}'
import { simulateHH, findThresholdHH } from '../src/lib/sim/hh.mjs';
import { simulateLIF } from '../src/lib/sim/lif.mjs';

const req = JSON.parse(process.argv[2] ?? '{}');
// 長い計算では配列が数十万点になるので、Math.min(...a) のような展開は使わない
const min = (a) => a.reduce((x, y) => (y < x ? y : x), Infinity);
const max = (a) => a.reduce((x, y) => (y > x ? y : x), -Infinity);
const argmin = (a) => a.reduce((k, y, i) => (y < a[k] ? i : k), 0);
const argmax = (a) => a.reduce((k, y, i) => (y > a[k] ? i : k), 0);
const sample = req.sample_ms ?? 0.5;
// HH の速度関数そのもの（講義の式との照合用）：{"model":"hh-rates","V":[...]}
if (req.model === 'hh-rates') {
  const { rates } = await import('../src/lib/sim/hh.mjs');
  console.log(JSON.stringify(req.V.map((V) => rates(V))));
  process.exit(0);
}
if (req.model === 'hh-threshold') {
  console.log(JSON.stringify(findThresholdHH(req.params, 0, 100, 0.01)));
  process.exit(0);
}
const r = req.model === 'lif' ? simulateLIF(req.params) : simulateHH(req.params);
if (!r.ok) {
  console.log(JSON.stringify({ ok: false, errors: r.errors }));
  process.exit(0);
}
const { t, V } = r.series;
const ts = [], vs = [];
const dt = t[1] - t[0];
const stride = Math.max(1, Math.round(sample / dt));
for (let i = 0; i < t.length; i += stride) {
  ts.push(t[i]);
  vs.push(V[i]);
}
console.log(JSON.stringify({
  ok: true,
  dt_used: r.params.dt_used ?? r.params.dt,
  t: ts,
  V: vs,
  spikes: req.model === 'lif' ? r.spikes : r.features.spikes.map((s) => ({ time: s.time, peak: s.peak, trough: s.trough })),
  rate_hz: r.features.rate_hz,
  count: r.features.count,
  max_V: r.features.max_V,
  rheobase: req.model === 'lif' ? (r.params.V_th - r.params.E_L) / r.params.R_m : undefined,
  // 0 mV を上回っていた時間（最初の活動電位）、各電流の極値（HH のみ）
  width: req.model === 'lif' ? undefined : (() => {
    let a = null;
    for (let i = 1; i < t.length; i++) {
      if (a === null && V[i - 1] < 0 && V[i] >= 0) a = t[i];
      else if (a !== null && V[i - 1] >= 0 && V[i] < 0) return t[i] - a;
    }
    return null;
  })(),
  I_Na_min: r.series.I_Na ? min(r.series.I_Na) : undefined,
  I_K_max: r.series.I_K ? max(r.series.I_K) : undefined,
  I_L_range: r.series.I_L ? [min(r.series.I_L), max(r.series.I_L)] : undefined,
  ...(req.model === 'lif' ? {} : hhDetail(r)),
}));

// HH の最初の活動電位について、頂点でのゲート変数と電流、Na・K 電流の極値の時刻、Na 電流の極値の列
function hhDetail(r) {
  const s = r.series;
  const sp = r.features.spikes[0];
  if (!sp) return {};
  const ip = Math.round(sp.peak_time / (s.t[1] - s.t[0]));
  const iNa = argmin(s.I_Na), iK = argmax(s.I_K);
  const ext = [];
  for (let i = 1; i < s.t.length - 1; i++) {
    const a = s.I_Na[i - 1], b = s.I_Na[i], c = s.I_Na[i + 1];
    if (Math.abs(b) > 50 && ((b < a && b <= c) || (b > a && b >= c))) ext.push({ t: s.t[i], I_Na: b, V: s.V[i] });
  }
  // 指定した時刻の膜電位とゲート変数（req.at、ms）
  const dt = s.t[1] - s.t[0];
  const at = (req.at ?? []).map((x) => { const i = Math.min(s.t.length - 1, Math.round(x / dt)); return { t: s.t[i], V: s.V[i], m: s.m[i], h: s.h[i], n: s.n[i] }; });
  return {
    at,
    first_peak: { t: s.t[ip], V: s.V[ip], m: s.m[ip], h: s.h[ip], n: s.n[ip], I_Na: s.I_Na[ip], I_K: s.I_K[ip] },
    I_Na_min_t: s.t[iNa],
    I_K_max_t: s.t[iK],
    I_Na_extrema: ext,
  };
}
