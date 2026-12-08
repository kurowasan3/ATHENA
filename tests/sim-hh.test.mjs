// HH モデルの数値的な正しさ（グラフが出るかではなく、モデルとして正しいか）を確かめる。
import { describe, it, expect } from 'vitest';
import { rates, steadyState, currents, simulateHH, validateHH, stableDt, decimate, findThresholdHH, sweepHH, vtrap, HH_DEFAULTS, E_NA, E_K } from '../src/lib/sim/hh.mjs';

const run = (p = {}) => {
  const r = simulateHH({ ...HH_DEFAULTS, ...p });
  if (!r.ok) throw new Error(r.errors.join(' / '));
  return r;
};
const at = (r, time) => Math.round(time / r.params.dt_used);

describe('速度関数とゲート変数', () => {
  it('除去可能な特異点で連続（α_n(−55) = 0.1、α_m(−40) = 1）', () => {
    expect(rates(-55).an).toBeCloseTo(0.1, 12);
    expect(rates(-40).am).toBeCloseTo(1, 12);
    expect(rates(-40 + 1e-7).am).toBeCloseTo(1, 6);
    expect(vtrap(1e-9, 10)).toBeCloseTo(10, 8);
  });
  it('静止電位 −65 mV での定常値と時定数が講義の表と一致', () => {
    const s = steadyState(-65);
    expect(s.m).toBeCloseTo(0.053, 3);
    expect(s.h).toBeCloseTo(0.596, 3);
    expect(s.n).toBeCloseTo(0.318, 3);
    expect(s.tau_m).toBeCloseTo(0.24, 2);
    expect(s.tau_h).toBeCloseTo(8.5, 1);
    expect(s.tau_n).toBeCloseTo(5.5, 1);
  });
  it('定常値は −100〜+60 mV のどこでも 0〜1 に収まる', () => {
    for (let V = -100; V <= 60; V += 0.5) {
      const s = steadyState(V);
      for (const x of [s.m, s.h, s.n]) expect(x >= 0 && x <= 1).toBe(true);
    }
  });
});

describe('符号規約（外向き電流を正）', () => {
  it('静止状態ではイオン電流の和がほぼ 0', () => {
    const s = steadyState(-65);
    const c = currents(-65, s.m, s.h, s.n, HH_DEFAULTS);
    expect(Math.abs(c.I_Na + c.I_K + c.I_L)).toBeLessThan(1e-2);
    expect(c.I_Na).toBeLessThan(0); // Na⁺ は静止時も内向き
    expect(c.I_K).toBeGreaterThan(0); // K⁺ は外向き
  });
  it('活動電位の立ち上がりで I_Na は内向き（負）、再分極で I_K は外向き（正）', () => {
    const r = run({ I_amp: 10, t_on: 5, t_dur: 1, t_max: 30 });
    const sp = r.features.spikes[0];
    expect(sp).toBeTruthy();
    const up = at(r, sp.time); // 0 mV を上向きに横切る時刻
    expect(r.series.I_Na[up]).toBeLessThan(-100);
    const down = at(r, sp.peak_time + 1.0); // 頂点の 1 ms 後（再分極中）
    expect(r.series.V[down]).toBeLessThan(sp.peak);
    expect(r.series.I_K[down]).toBeGreaterThan(50);
    // 頂点は E_Na に近づくが超えない
    expect(sp.peak).toBeLessThan(E_NA);
    // 後過分極は静止電位より下がるが E_K は下回らない
    expect(sp.trough).toBeLessThan(-65);
    expect(sp.trough).toBeGreaterThan(E_K);
  });
  it('刺激がなければ −65 mV にとどまる', () => {
    const r = run({ I_amp: 0, t_max: 200 });
    for (const V of r.series.V) expect(Math.abs(V + 65)).toBeLessThan(0.01);
  });
});

describe('文献（Python 参照実装）と同じ挙動', () => {
  // 参照値：checks/hh_reference.py（SciPy, rtol 1e-8）。講義 mn.hh.03 の数値実験と同じ条件
  const longStep = (I) => run({ I_amp: I, t_on: 10, t_dur: 490, t_max: 500 });
  it('2 μA/cm² では発火せず、5 μA/cm² では 1 回だけ発火', () => {
    expect(longStep(2).features.count).toBe(0);
    expect(longStep(5).features.count).toBe(1);
  });
  it('6.5 μA/cm² から反復発火が有限の頻度（約 55 Hz）で始まる（クラス II 興奮性）', () => {
    expect(longStep(6).features.count).toBeLessThanOrEqual(2);
    const r = longStep(6.5);
    expect(r.features.count).toBeGreaterThan(20);
    expect(r.features.rate_hz).toBeGreaterThan(50);
    expect(r.features.rate_hz).toBeLessThan(60);
  });
  it('10 μA/cm² で約 68 Hz、頂点は約 +40 mV', () => {
    const r = longStep(10);
    expect(Math.round(r.features.rate_hz)).toBeGreaterThanOrEqual(67);
    expect(Math.round(r.features.rate_hz)).toBeLessThanOrEqual(69);
    expect(r.features.max_V).toBeGreaterThan(39);
    expect(r.features.max_V).toBeLessThan(41.5);
  });
});

describe('時間刻みに対する収束（RK4 は 4 次）', () => {
  it('刻み幅を半分にするごとに誤差が大きく減る', () => {
    const base = { I_amp: 10, t_on: 5, t_dur: 1, t_max: 20 };
    const ref = run({ ...base, dt: 0.0005 });
    const err = (dt) => {
      const r = run({ ...base, dt });
      const a = r.features.spikes[0];
      const b = ref.features.spikes[0];
      return Math.abs(a.time - b.time) + Math.abs(a.peak - b.peak);
    };
    const e1 = err(0.01), e2 = err(0.005), e3 = err(0.0025);
    expect(e1).toBeLessThan(0.05);
    expect(e2).toBeLessThan(e1);
    expect(e3).toBeLessThan(e2);
  });
  it('既定の刻み幅（0.01 ms）で、スパイク時刻の誤差は 0.01 ms 未満', () => {
    const base = { I_amp: 10, t_on: 10, t_dur: 40, t_max: 60 };
    const a = run(base).features.spikes.map((s) => s.time);
    const b = run({ ...base, dt: 0.001 }).features.spikes.map((s) => s.time);
    expect(a.length).toBe(b.length);
    a.forEach((x, i) => expect(Math.abs(x - b[i])).toBeLessThan(0.01));
  });
});

describe('安定性と入力検証', () => {
  it('不安定になる刻み幅は自動で下げて知らせる', () => {
    const v = validateHH({ ...HH_DEFAULTS, g_Na: 300, dt: 0.05 });
    expect(v.ok).toBe(true);
    expect(v.params.dt_used).toBeLessThanOrEqual(stableDt(v.params));
    expect(v.notices.join()).toMatch(/不安定/);
    const r = run({ g_Na: 300, dt: 0.05, t_max: 50 });
    expect(r.ok).toBe(true);
  });
  it('不正なパラメータを拒否する', () => {
    const bad = [{ C_m: 0 }, { C_m: -1 }, { g_Na: -5 }, { dt: 0 }, { dt: 1 }, { t_max: 1e6 }, { I_amp: NaN }, { V0: 'abc' }, { g_K: Infinity }, { t_dur: -1 }];
    for (const b of bad) {
      const v = validateHH({ ...HH_DEFAULTS, ...b });
      expect(v.ok, JSON.stringify(b)).toBe(false);
      expect(v.errors.length).toBeGreaterThan(0);
    }
    expect(simulateHH({ ...HH_DEFAULTS, C_m: 0 }).ok).toBe(false);
  });
  it('ステップ数が上限を超える条件を拒否する（ブラウザの負荷対策）', () => {
    const v = validateHH({ ...HH_DEFAULTS, t_max: 1000, dt: 0.0005 });
    expect(v.ok).toBe(false);
    expect(v.errors.join()).toMatch(/上限/);
  });
  it('初期膜電位を −100〜+50 mV のどこにしても、発散せずゲートは 0〜1 に収まる', () => {
    for (const V0 of [-100, -90, -77, -40, 0, 30, 50]) {
      const r = run({ V0, I_amp: 0, t_max: 100 });
      expect(r.ok, `V0=${V0}`).toBe(true);
      for (const k of ['m', 'h', 'n']) {
        const xs = r.series[k];
        expect(Math.min(...xs)).toBeGreaterThanOrEqual(-1e-9);
        expect(Math.max(...xs)).toBeLessThanOrEqual(1 + 1e-9);
      }
      // どこから始めても最終的には静止電位に戻る
      expect(Math.abs(r.series.V.at(-1) + 65)).toBeLessThan(0.5);
    }
  });
  it('過分極の初期値から解放すると、リバウンドで発火する（陽極開放興奮）', () => {
    // −90 mV から始めると h が大きく n が小さい状態から −65 mV へ戻るため、活動電位が出る
    const r = run({ V0: -90, I_amp: 0, t_max: 50 });
    expect(r.features.count).toBeGreaterThanOrEqual(1);
  });
});

describe('描画用の間引きと探索', () => {
  it('間引いても活動電位の頂点と最小値を残す', () => {
    const r = run({ t_max: 500, t_dur: 400 });
    const d = decimate(r.series, 2000);
    expect(d.t.length).toBeLessThanOrEqual(2002);
    expect(Math.max(...d.V)).toBeCloseTo(r.features.max_V, 9);
    expect(Math.min(...d.V)).toBeCloseTo(r.features.min_V, 9);
  });
  it('二分法で求めた閾値の上下で、発火する・しないが分かれる', () => {
    const base = { ...HH_DEFAULTS, t_on: 5, t_dur: 1, t_max: 30 };
    const th = findThresholdHH(base, 0, 50, 0.01);
    expect(th.ok).toBe(true);
    expect(run({ ...base, I_amp: th.threshold }).features.count).toBe(1);
    expect(run({ ...base, I_amp: th.threshold - 0.02 }).features.count).toBe(0);
  });
  it('f-I 掃引で発火頻度は電流とともに増える', () => {
    const res = sweepHH({ ...HH_DEFAULTS, t_on: 10, t_dur: 490, t_max: 500 }, [8, 12, 20, 40]);
    const rates = res.map((x) => x.rate_hz);
    for (let i = 1; i < rates.length; i++) expect(rates[i]).toBeGreaterThan(rates[i - 1]);
  });
});

describe('長い計算', () => {
  it('上限の 40 万ステップでも特徴量の計算が止まらない（大きな配列の展開をしない）', () => {
    const r = simulateHH({ ...HH_DEFAULTS, t_max: 1000, t_dur: 990, dt: 0.0025 });
    expect(r.ok).toBe(true);
    expect(r.params.steps).toBe(400000);
    const f = r.features;
    expect(f.max_V).toBeGreaterThan(30);
    expect(f.min_V).toBeLessThan(-70);
  });
});
