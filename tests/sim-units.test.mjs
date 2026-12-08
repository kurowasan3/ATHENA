// 単位の整合性：モデルのコードは換算係数なしで式を書いているので、各項が倍率まで同じ単位であることを確かめる。
import { describe, it, expect } from 'vitest';
import { UNITS as U, mul, div, same } from '../src/lib/sim/units.mjs';

describe('HH モデルの単位', () => {
  it('C_m dV/dt [μF/cm² · mV/ms] = 電流密度 [μA/cm²]', () => {
    expect(same(mul(U['uF/cm2'], div(U.mV, U.ms)), U['uA/cm2'])).toBe(true);
  });
  it('ḡ (V − E) [mS/cm² · mV] = 電流密度 [μA/cm²]', () => {
    expect(same(mul(U['mS/cm2'], U.mV), U['uA/cm2'])).toBe(true);
  });
  it('速度定数 α, β [1/ms] と時間 [ms] の積は無次元', () => {
    const x = mul(U.per_ms, U.ms);
    expect(x.dim).toEqual([0, 0, 0, 0]);
    expect(x.scale).toBeCloseTo(1, 12);
  });
  it('安定性の目安 ḡ/C_m の単位は 1/ms', () => {
    expect(same(div(U['mS/cm2'], U['uF/cm2']), U.per_ms)).toBe(true);
  });
});

describe('LIF モデルの単位', () => {
  it('R_m I [MΩ · nA] = mV', () => {
    expect(same(mul(U.MOhm, U.nA), U.mV)).toBe(true);
  });
  it('τ = R C [MΩ · nF] = ms', () => {
    expect(same(mul(U.MOhm, U.nF), U.ms)).toBe(true);
  });
  it('発火頻度：1000 / 間隔 [ms] が Hz になる', () => {
    const perMs = div({ scale: 1, dim: [0, 0, 0, 0] }, U.ms);
    expect(same(perMs, mul({ scale: 1000, dim: [0, 0, 0, 0] }, U.Hz))).toBe(true);
  });
});

describe('誤った単位の組み合わせは検出できる', () => {
  it('mS/cm² · mV は μA/cm² だが、mS · mV は電流密度ではない', () => {
    const mS = { scale: 1e-3, dim: [-1, -2, 3, 2] };
    expect(same(mul(mS, U.mV), U['uA/cm2'])).toBe(false);
  });
});
