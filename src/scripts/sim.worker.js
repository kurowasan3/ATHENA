// シミュレーションの計算を画面の描画と別のスレッドで行う（操作中も画面が固まらないようにする）。
import { simulateHH, decimate, sweepHH, findThresholdHH } from '../lib/sim/hh.mjs';
import { simulateLIF, withSpikeMarks, lifFICurve, lifRheobase } from '../lib/sim/lif.mjs';

const plain = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, Array.from(v)]));

self.onmessage = (e) => {
  const { id, model, kind, params, amps } = e.data;
  const started = performance.now();
  try {
    let result;
    if (model === 'hh' && kind === 'run') {
      const r = simulateHH(params);
      result = r.ok || r.series
        ? { ok: r.ok, errors: r.errors, notices: r.notices, params: r.params, features: r.features, series: r.series ? decimate(r.series) : null }
        : { ok: false, errors: r.errors, notices: r.notices };
    } else if (model === 'hh' && kind === 'sweep') {
      result = { ok: true, sweep: sweepHH(params, amps, (f) => self.postMessage({ id, progress: f })) };
    } else if (model === 'hh' && kind === 'threshold') {
      result = { ok: true, threshold: findThresholdHH(params, 0, 100, 0.01) };
    } else if (model === 'lif' && kind === 'run') {
      const r = simulateLIF(params);
      result = r.ok
        ? { ok: true, errors: [], notices: r.notices, params: r.params, features: r.features, spikes: r.spikes, series: plain(withSpikeMarks(r.series, r.spikes, r.params)), fi: lifFICurve(r.params, [...new Set([...(amps ?? []), r.params.I_amp])].sort((a, b) => a - b)), rheobase: lifRheobase(r.params) }
        : { ok: false, errors: r.errors, notices: r.notices };
    } else {
      result = { ok: false, errors: [`不明な要求：${model}/${kind}`] };
    }
    self.postMessage({ id, done: true, ms: performance.now() - started, ...result });
  } catch (err) {
    self.postMessage({ id, done: true, ok: false, errors: [`計算中のエラー：${err.message}`] });
  }
};
