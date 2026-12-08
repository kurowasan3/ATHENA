#!/usr/bin/env node
// ブラウザと同じシミュレーションのコードを実行し、結果を JSON で標準出力に書く（Python の独立検算用）。
//   node scripts/sim-dump.mjs '{"model":"hh","params":{...},"sample_ms":0.5}'
import { simulateHH, findThresholdHH } from '../src/lib/sim/hh.mjs';
import { simulateLIF } from '../src/lib/sim/lif.mjs';

const req = JSON.parse(process.argv[2] ?? '{}');
const sample = req.sample_ms ?? 0.5;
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
  I_Na_min: r.series.I_Na ? Math.min(...r.series.I_Na) : undefined,
  I_K_max: r.series.I_K ? Math.max(...r.series.I_K) : undefined,
  I_L_range: r.series.I_L ? [Math.min(...r.series.I_L), Math.max(...r.series.I_L)] : undefined,
}));
