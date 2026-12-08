// Hodgkin–Huxley モデル（ブラウザ・単体テスト・Python 検算で共用する純粋関数）。
//
// 規約（講義 mn.hh.02・mn.hh.03 と同じ。他の文献の規約を混ぜない）
// - 膜電位 V = 細胞内の電位 − 細胞外の電位 [mV]。静止電位を −65 mV にとる現代的な表し方。
//   （Hodgkin & Huxley 1952 の原論文は静止電位からのずれを逆符号で定義しているが、ここでは使わない）
// - イオン電流は外向きを正：I_Na = ḡ_Na m³h (V − E_Na) など [μA/cm²]。活動電位の立ち上がりで I_Na < 0（内向き）。
// - 刺激電流 I_ext は細胞内へ注入する向きを正 [μA/cm²]：C_m dV/dt = −(I_Na + I_K + I_L) + I_ext。
// - 速度関数はヤリイカ巨大軸索 6.3 °C のもの（温度補正なし）。時間は ms、速度は 1/ms。

export const E_NA = 50.0; // mV
export const E_K = -77.0; // mV
export const E_L = -54.387; // mV（静止電位がちょうど −65 mV になる値）
export const TEMPERATURE_C = 6.3;

/** 1 回の計算で許す時間ステップ数の上限（ブラウザの負荷を抑える） */
export const MAX_STEPS = 400_000;
/** 描画用に間引いたあとの点数の目安 */
export const PLOT_POINTS = 3000;

/** 操作できるパラメータ（画面の入力欄と入力検証の両方で使う） */
export const HH_PARAMS = [
  { key: 'I_amp', label: '刺激電流の強さ', symbol: 'I_{\\mathrm{ext}}', unit: 'μA/cm²', min: -20, max: 100, step: 0.1, default: 10, group: 'stim',
    desc: '細胞内へ注入する電流密度。正で脱分極、負で過分極させる。' },
  { key: 't_on', label: '刺激の開始時刻', symbol: 't_{\\mathrm{on}}', unit: 'ms', min: 0, max: 1000, step: 0.5, default: 10, group: 'stim',
    desc: 'この時刻から矩形の刺激電流を流す。' },
  { key: 't_dur', label: '刺激の持続時間', symbol: 't_{\\mathrm{dur}}', unit: 'ms', min: 0, max: 1000, step: 0.5, default: 40, group: 'stim',
    desc: '刺激電流を流し続ける長さ。' },
  { key: 'C_m', label: '膜容量', symbol: 'C_m', unit: 'μF/cm²', min: 0.2, max: 5, step: 0.05, default: 1, group: 'membrane',
    desc: '単位面積あたりの膜の電気容量。大きいほど同じ電流で電位が変わりにくい。' },
  { key: 'V0', label: '初期膜電位', symbol: 'V(0)', unit: 'mV', min: -100, max: 50, step: 0.5, default: -65, group: 'membrane',
    desc: '計算開始時の膜電位。ゲート変数はこの電位での定常値から始める。' },
  { key: 'g_Na', label: '最大 Na コンダクタンス', symbol: '\\bar g_{\\mathrm{Na}}', unit: 'mS/cm²', min: 0, max: 300, step: 1, default: 120, group: 'channel',
    desc: 'Na⁺ チャネルがすべて開いたときのコンダクタンス。' },
  { key: 'g_K', label: '最大 K コンダクタンス', symbol: '\\bar g_{\\mathrm{K}}', unit: 'mS/cm²', min: 0, max: 150, step: 0.5, default: 36, group: 'channel',
    desc: 'K⁺ チャネルがすべて開いたときのコンダクタンス。' },
  { key: 'g_L', label: 'リークコンダクタンス', symbol: 'g_L', unit: 'mS/cm²', min: 0, max: 3, step: 0.01, default: 0.3, group: 'channel',
    desc: '電位に依存しない漏れ電流のコンダクタンス。' },
  { key: 't_max', label: '計算する時間', symbol: 'T', unit: 'ms', min: 5, max: 1000, step: 5, default: 100, group: 'numeric',
    desc: '0 からこの時刻まで計算する。' },
  { key: 'dt', label: '時間刻み', symbol: '\\Delta t', unit: 'ms', min: 0.0005, max: 0.05, step: 0.0005, default: 0.01, group: 'numeric',
    desc: 'RK4 の刻み幅。安定に解けない値のときは自動で小さくする。' },
];

export const HH_DEFAULTS = Object.fromEntries(HH_PARAMS.map((p) => [p.key, p.default]));

/** x / (1 − exp(−x/y))。x → 0 の除去可能な特異点では展開式を使う。 */
export function vtrap(x, y) {
  const u = x / y;
  return Math.abs(u) < 1e-6 ? y * (1 + u / 2) : x / (1 - Math.exp(-u));
}

/** 速度関数 [1/ms]。V は mV。 */
export function rates(V) {
  return {
    am: 0.1 * vtrap(V + 40, 10),
    bm: 4 * Math.exp(-(V + 65) / 18),
    ah: 0.07 * Math.exp(-(V + 65) / 20),
    bh: 1 / (1 + Math.exp(-(V + 35) / 10)),
    an: 0.01 * vtrap(V + 55, 10),
    bn: 0.125 * Math.exp(-(V + 65) / 80),
  };
}

/** 電位 V でのゲート変数の定常値と時定数 [ms] */
export function steadyState(V) {
  const r = rates(V);
  return {
    m: r.am / (r.am + r.bm), tau_m: 1 / (r.am + r.bm),
    h: r.ah / (r.ah + r.bh), tau_h: 1 / (r.ah + r.bh),
    n: r.an / (r.an + r.bn), tau_n: 1 / (r.an + r.bn),
  };
}

/** イオン電流 [μA/cm²]（外向きを正） */
export function currents(V, m, h, n, p) {
  return {
    I_Na: p.g_Na * m * m * m * h * (V - E_NA),
    I_K: p.g_K * n * n * n * n * (V - E_K),
    I_L: p.g_L * (V - E_L),
  };
}

/** 刺激電流 [μA/cm²]（矩形パルス） */
export function stimulus(t, p) {
  return t >= p.t_on && t < p.t_on + p.t_dur ? p.I_amp : 0;
}

function deriv(V, m, h, n, I_ext, p, out) {
  const r = rates(V);
  const I_ion = p.g_Na * m * m * m * h * (V - E_NA) + p.g_K * n * n * n * n * (V - E_K) + p.g_L * (V - E_L);
  out[0] = (I_ext - I_ion) / p.C_m;
  out[1] = r.am * (1 - m) - r.bm * m;
  out[2] = r.ah * (1 - h) - r.bh * h;
  out[3] = r.an * (1 - n) - r.bn * n;
}

const NICE_DT = [0.05, 0.025, 0.02, 0.01, 0.005, 0.0025, 0.002, 0.001, 0.0005, 0.00025, 0.0001];

/**
 * RK4 が安定に解ける刻み幅の目安 [ms]。
 * 膜電位の式の固有値の大きさは高々 (ḡ_Na + ḡ_K + g_L)/C_m、ゲート変数の速度は −100〜+60 mV で高々 約 30/ms。
 * RK4 の実軸上の安定限界は |λΔt| ≈ 2.79 なので、余裕をみて 2.0 を使う。
 */
export function stableDt(p) {
  const lambda = (p.g_Na + p.g_K + p.g_L) / p.C_m + 40;
  return 2.0 / lambda;
}

/** 入力を検査し、使う刻み幅を決める。問題があれば errors に理由を入れて返す。 */
export function validateHH(input) {
  const errors = [];
  const notices = [];
  const p = { ...HH_DEFAULTS };
  for (const spec of HH_PARAMS) {
    const raw = input?.[spec.key];
    if (raw === undefined) continue;
    const v = typeof raw === 'string' ? Number(raw.trim()) : raw;
    if (typeof v !== 'number' || !Number.isFinite(v)) {
      errors.push(`${spec.label}：数値を入力する`);
      continue;
    }
    if (v < spec.min || v > spec.max) {
      errors.push(`${spec.label}：${spec.min}〜${spec.max} ${spec.unit} の範囲で入力する（入力 ${v}）`);
      continue;
    }
    p[spec.key] = v;
  }
  if (errors.length) return { ok: false, errors, notices, params: p };
  if (p.t_on >= p.t_max && p.t_dur > 0 && p.I_amp !== 0) notices.push('刺激の開始時刻が計算する時間を超えているため、刺激は入らない');
  let dt = p.dt;
  const limit = stableDt(p);
  if (dt > limit) {
    const nice = NICE_DT.find((x) => x <= limit) ?? limit;
    notices.push(`この条件では Δt = ${dt} ms だと計算が不安定になるため、${nice} ms に下げた`);
    dt = nice;
  }
  const steps = Math.ceil(p.t_max / dt - 1e-9);
  if (steps > MAX_STEPS) {
    errors.push(`ステップ数が ${steps.toLocaleString()} になり上限（${MAX_STEPS.toLocaleString()}）を超える。計算する時間を短くするか、コンダクタンスを下げるか、膜容量を大きくする`);
  }
  return { ok: errors.length === 0, errors, notices, params: { ...p, dt_used: dt, steps } };
}

/**
 * 数値積分（古典的 Runge–Kutta 法）。全ステップの値を返す（間引きは decimate で行う）。
 * 刺激電流は各ステップの開始時刻の値を、そのステップの間一定とみなす。
 */
export function simulateHH(input) {
  const v = validateHH(input);
  if (!v.ok) return { ok: false, errors: v.errors, notices: v.notices };
  const p = v.params;
  const dt = p.dt_used;
  const N = p.steps;
  const ss = steadyState(p.V0);
  const t = new Float64Array(N + 1);
  const V = new Float64Array(N + 1);
  const M = new Float64Array(N + 1);
  const H = new Float64Array(N + 1);
  const Nn = new Float64Array(N + 1);
  const Istim = new Float64Array(N + 1);
  V[0] = p.V0;
  M[0] = ss.m;
  H[0] = ss.h;
  Nn[0] = ss.n;
  Istim[0] = stimulus(0, p);
  const k1 = new Float64Array(4), k2 = new Float64Array(4), k3 = new Float64Array(4), k4 = new Float64Array(4);
  let y0 = p.V0, y1 = ss.m, y2 = ss.h, y3 = ss.n;
  let diverged = null;
  let last = N;
  for (let i = 0; i < N; i++) {
    const ti = i * dt;
    const I = stimulus(ti, p);
    const h2 = dt / 2;
    deriv(y0, y1, y2, y3, I, p, k1);
    deriv(y0 + h2 * k1[0], y1 + h2 * k1[1], y2 + h2 * k1[2], y3 + h2 * k1[3], I, p, k2);
    deriv(y0 + h2 * k2[0], y1 + h2 * k2[1], y2 + h2 * k2[2], y3 + h2 * k2[3], I, p, k3);
    deriv(y0 + dt * k3[0], y1 + dt * k3[1], y2 + dt * k3[2], y3 + dt * k3[3], I, p, k4);
    y0 += (dt / 6) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]);
    y1 += (dt / 6) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]);
    y2 += (dt / 6) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]);
    y3 += (dt / 6) * (k1[3] + 2 * k2[3] + 2 * k3[3] + k4[3]);
    if (!Number.isFinite(y0) || Math.abs(y0) > 500 || y1 < -1e-6 || y1 > 1 + 1e-6 || y2 < -1e-6 || y2 > 1 + 1e-6 || y3 < -1e-6 || y3 > 1 + 1e-6) {
      diverged = (i + 1) * dt;
      last = i;
      break;
    }
    t[i + 1] = (i + 1) * dt;
    V[i + 1] = y0;
    M[i + 1] = y1;
    H[i + 1] = y2;
    Nn[i + 1] = y3;
    Istim[i + 1] = stimulus((i + 1) * dt, p);
  }
  const n = last + 1;
  const tt = t.subarray(0, n), VV = V.subarray(0, n), MM = M.subarray(0, n), HH = H.subarray(0, n), NN = Nn.subarray(0, n);
  const INa = new Float64Array(n), IK = new Float64Array(n), IL = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const c = currents(VV[i], MM[i], HH[i], NN[i], p);
    INa[i] = c.I_Na;
    IK[i] = c.I_K;
    IL[i] = c.I_L;
  }
  const notices = [...v.notices];
  const errors = [];
  if (diverged !== null) errors.push(`t = ${diverged.toFixed(3)} ms で数値的に発散したため計算を止めた（刻み幅を小さくする）`);
  return {
    ok: diverged === null,
    errors,
    notices,
    params: p,
    series: { t: tt, V: VV, m: MM, h: HH, n: NN, I_Na: INa, I_K: IK, I_L: IL, I_stim: Istim.subarray(0, n) },
    features: hhFeatures(tt, VV, p),
  };
}

/**
 * 活動電位の特徴：0 mV を上向きに横切った時刻（線形補間）、頂点、その後の最小値（後過分極）、発火頻度。
 * 頂点を数え終えてから −20 mV を下回るまで次の横切りは数えない（同じ活動電位を二重に数えない）。
 */
export function hhFeatures(t, V, p) {
  const spikes = [];
  let armed = true;
  let cur = null;
  for (let i = 1; i < V.length; i++) {
    if (armed && V[i - 1] < 0 && V[i] >= 0) {
      const tc = t[i - 1] + (t[i] - t[i - 1]) * (0 - V[i - 1]) / (V[i] - V[i - 1]);
      cur = { time: tc, peak: V[i], peak_time: t[i], trough: Infinity, trough_time: null };
      spikes.push(cur);
      armed = false;
    }
    if (cur && !armed && V[i] > cur.peak) {
      cur.peak = V[i];
      cur.peak_time = t[i];
    }
    if (!armed && V[i] < -20) armed = true;
    if (cur && armed && V[i] < cur.trough) {
      cur.trough = V[i];
      cur.trough_time = t[i];
    }
  }
  for (const s of spikes) if (!Number.isFinite(s.trough)) { s.trough = null; }
  const times = spikes.map((s) => s.time);
  const stimEnd = p.t_on + p.t_dur;
  const inStim = times.filter((x) => x >= p.t_on && x < stimEnd);
  // 定常的な発火頻度：刺激の後半に入ってからの発火間隔の平均の逆数
  const late = inStim.filter((x) => x >= p.t_on + p.t_dur / 2);
  const rate = late.length >= 2 ? (late.length - 1) / (late.at(-1) - late[0]) * 1000 : null;
  return {
    spikes,
    count: spikes.length,
    count_in_stim: inStim.length,
    first_spike: times[0] ?? null,
    rate_hz: rate,
    // 長い計算では配列が数十万点になるので、展開（...V）は呼び出しスタックを溢れさせる。ループで求める
    max_V: V.reduce((a, b) => (b > a ? b : a), -Infinity),
    min_V: V.reduce((a, b) => (b < a ? b : a), Infinity),
  };
}

/** 描画用に間引く。膜電位の極大・極小を残す（活動電位の頂点を取りこぼさない）。 */
export function decimate(series, target = PLOT_POINTS) {
  const n = series.t.length;
  if (n <= target) return Object.fromEntries(Object.entries(series).map(([k, a]) => [k, Array.from(a)]));
  const buckets = Math.floor(target / 2);
  const size = n / buckets;
  const idx = [0];
  for (let b = 0; b < buckets; b++) {
    const s = Math.floor(b * size);
    const e = Math.min(n, Math.floor((b + 1) * size));
    let lo = s, hi = s;
    for (let i = s; i < e; i++) {
      if (series.V[i] < series.V[lo]) lo = i;
      if (series.V[i] > series.V[hi]) hi = i;
    }
    if (lo < hi) idx.push(lo, hi);
    else idx.push(hi, lo);
  }
  idx.push(n - 1);
  const uniq = [...new Set(idx)].sort((a, b) => a - b);
  return Object.fromEntries(Object.entries(series).map(([k, a]) => [k, uniq.map((i) => a[i])]));
}

/** 刺激の強さを変えて、スパイク数と発火頻度を調べる（f-I 曲線）。 */
export function sweepHH(input, amps, onProgress) {
  const out = [];
  amps.forEach((I_amp, k) => {
    const r = simulateHH({ ...input, I_amp });
    out.push({ I_amp, count: r.ok ? r.features.count_in_stim : null, rate_hz: r.ok ? r.features.rate_hz : null, ok: r.ok });
    onProgress?.((k + 1) / amps.length);
  });
  return out;
}

/**
 * 活動電位を 1 回以上起こす最小の刺激電流を二分法で探す（他のパラメータは固定）。
 * HH モデルには厳密な閾値がないので、「0 mV を超えたか」で判定した実用上の閾値である。
 */
export function findThresholdHH(input, lo = 0, hi = 50, tol = 0.01) {
  // 短い刺激では活動電位が刺激の終了後に起こるので、刺激開始以降のスパイクで判定する
  const t_on = input.t_on ?? HH_DEFAULTS.t_on;
  const fires = (I) => {
    const r = simulateHH({ ...input, I_amp: I });
    return r.ok && r.features.spikes.some((s) => s.time >= t_on);
  };
  if (fires(lo)) return { ok: true, threshold: lo, note: '下限の電流ですでに発火する' };
  if (!fires(hi)) return { ok: false, threshold: null, note: `${hi} μA/cm² でも発火しない` };
  let iter = 0;
  while (hi - lo > tol && iter++ < 40) {
    const mid = (lo + hi) / 2;
    if (fires(mid)) hi = mid;
    else lo = mid;
  }
  return { ok: true, threshold: hi, bracket: [lo, hi] };
}
