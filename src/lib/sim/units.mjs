// シミュレーションで使う単位を「SI での倍率」と「次元（kg, m, s, A の指数）」で表す。
// モデルのコードは換算係数を使わずに式を書いているので、各項の単位がそろっていること
// （倍率も含めて一致すること）を tests/sim-units.test.mjs で確かめる。

const u = (scale, kg, m, s, A) => ({ scale, dim: [kg, m, s, A] });

export const UNITS = {
  mV: u(1e-3, 1, 2, -3, -1), // V = kg m² s⁻³ A⁻¹
  ms: u(1e-3, 0, 0, 1, 0),
  'uF/cm2': u(1e-6 / 1e-4, -1, -4, 4, 2), // F = kg⁻¹ m⁻² s⁴ A²、cm² = 1e-4 m²
  'mS/cm2': u(1e-3 / 1e-4, -1, -4, 3, 2), // S = kg⁻¹ m⁻² s³ A²
  'uA/cm2': u(1e-6 / 1e-4, 0, -2, 0, 1),
  'per_ms': u(1e3, 0, 0, -1, 0),
  MOhm: u(1e6, 1, 2, -3, -2), // Ω = kg m² s⁻³ A⁻²
  nA: u(1e-9, 0, 0, 0, 1),
  nF: u(1e-9, -1, -2, 4, 2),
  Hz: u(1, 0, 0, -1, 0),
};

export function mul(...xs) {
  return xs.reduce((a, b) => ({ scale: a.scale * b.scale, dim: a.dim.map((d, i) => d + b.dim[i]) }), u(1, 0, 0, 0, 0));
}

export function div(a, b) {
  return { scale: a.scale / b.scale, dim: a.dim.map((d, i) => d - b.dim[i]) };
}

/** 倍率まで含めて同じ単位か（相対誤差 1e-12） */
export function same(a, b) {
  return a.dim.every((d, i) => d === b.dim[i]) && Math.abs(a.scale / b.scale - 1) < 1e-12;
}
