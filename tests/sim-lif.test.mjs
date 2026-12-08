import { describe, it, expect } from 'vitest';
import { simulateLIF, validateLIF, lifRate, lifRheobase, lifFICurve, withSpikeMarks, LIF_DEFAULTS } from '../src/lib/sim/lif.mjs';

const run = (p = {}) => {
  const r = simulateLIF({ ...LIF_DEFAULTS, ...p });
  if (!r.ok) throw new Error(r.errors.join(' / '));
  return r;
};

describe('閾値下の応答は解析解と一致', () => {
  it('V(t) = E_L + R I (1 − e^{−(t−t_on)/τ})', () => {
    const p = { ...LIF_DEFAULTS, I_amp: 1, t_on: 0, t_dur: 200, V_th: -40 }; // R I = 10 mV < 25 mV
    const r = run(p);
    expect(r.spikes.length).toBe(0);
    r.series.t.forEach((t, i) => {
      const exact = p.E_L + p.R_m * p.I_amp * (1 - Math.exp(-t / p.tau_m));
      expect(Math.abs(r.series.V[i] - exact)).toBeLessThan(1e-9);
    });
  });
});

describe('スパイク時刻と発火頻度', () => {
  it('最初のスパイク時刻は解析的な到達時刻と一致（時間刻みに依らない）', () => {
    const p = { ...LIF_DEFAULTS, I_amp: 2, t_on: 20 };
    const Vinf = p.E_L + p.R_m * p.I_amp;
    const expected = p.t_on + p.tau_m * Math.log((p.E_L - Vinf) / (p.V_th - Vinf));
    for (const dt of [1, 0.1, 0.01]) {
      expect(run({ ...p, dt }).spikes[0]).toBeCloseTo(expected, 10);
    }
  });
  it('一定電流での発火頻度は解析解（不応期を含む）と一致', () => {
    for (const I of [1.6, 2, 3, 5, 10]) {
      const r = run({ I_amp: I, t_on: 0, t_dur: 2000, t_max: 2000, dt: 1 });
      expect(r.features.rate_hz).toBeCloseTo(lifRate(I, r.params), 6);
    }
  });
  it('レオベース未満では発火しない', () => {
    const rb = lifRheobase(LIF_DEFAULTS);
    expect(rb).toBeCloseTo(1.5, 12);
    expect(run({ I_amp: rb - 1e-6 }).spikes.length).toBe(0);
    expect(lifRate(rb - 1e-6, LIF_DEFAULTS)).toBe(0);
  });
  it('発火頻度は 1/t_ref を超えない', () => {
    for (const t_ref of [1, 2, 5]) {
      const p = { ...LIF_DEFAULTS, t_ref };
      expect(lifRate(1e3, p)).toBeLessThan(1000 / t_ref);
      const r = run({ I_amp: 20, t_ref, t_on: 0, t_dur: 500, t_max: 500 });
      expect(r.features.rate_hz).toBeLessThan(1000 / t_ref);
    }
  });
  it('不応期の間は膜電位がリセット電位に保たれる', () => {
    const r = run({ I_amp: 5, t_ref: 5, dt: 0.05 });
    const ts = r.spikes[0];
    r.series.t.forEach((t, i) => {
      if (t > ts + 1e-9 && t < ts + 5 - 1e-9) expect(r.series.V[i]).toBe(LIF_DEFAULTS.V_reset);
    });
  });
  it('f-I 曲線はレオベースで 0 から立ち上がり、単調に増える', () => {
    const c = lifFICurve(LIF_DEFAULTS, [0, 1, 1.5, 1.51, 2, 4, 8]);
    expect(c[0].rate_hz).toBe(0);
    expect(c[2].rate_hz).toBe(0);
    expect(c[3].rate_hz).toBeGreaterThan(0);
    expect(c[3].rate_hz).toBeLessThan(20); // レオベース直上では低い頻度から連続的に始まる（クラス I）
    for (let i = 4; i < c.length; i++) expect(c[i].rate_hz).toBeGreaterThan(c[i - 1].rate_hz);
  });
});

describe('入力検証', () => {
  it('不正なパラメータを拒否する', () => {
    for (const b of [{ tau_m: 0 }, { R_m: -1 }, { V_reset: -40, V_th: -50 }, { t_ref: -1 }, { I_amp: NaN }, { dt: 0 }]) {
      expect(validateLIF({ ...LIF_DEFAULTS, ...b }).ok, JSON.stringify(b)).toBe(false);
    }
  });
  it('静止電位が閾値以上なら注意を出し、入力なしでも発火し続ける', () => {
    const v = validateLIF({ ...LIF_DEFAULTS, E_L: -45, V_th: -50 });
    expect(v.ok).toBe(true);
    expect(v.notices.join()).toMatch(/発火し続ける/);
    const r = run({ E_L: -45, V_th: -50, I_amp: 0, t_max: 100 });
    expect(r.spikes.length).toBeGreaterThan(3);
  });
});

describe('描画用の系列', () => {
  it('スパイク時刻に縦線の点を挿入し、時刻は単調に並ぶ', () => {
    const r = run({ I_amp: 3 });
    const m = withSpikeMarks(r.series, r.spikes, r.params);
    expect(m.t.length).toBe(r.series.t.length + 3 * r.spikes.length);
    for (let i = 1; i < m.t.length; i++) expect(m.t[i]).toBeGreaterThanOrEqual(m.t[i - 1]);
    expect(Math.max(...m.V)).toBe(20);
  });
});
