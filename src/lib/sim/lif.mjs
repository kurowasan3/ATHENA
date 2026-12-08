// Leaky Integrate-and-Fire モデル（ブラウザ・単体テスト・Python 検算で共用する純粋関数）。
//
//   τ_m dV/dt = −(V − E_L) + R_in I(t)    （V < V_th のとき。R_in は入力抵抗。パラメータ名は R_m のまま）
//   V が V_th に達した時刻をスパイクとし、V を V_reset に戻して不応期 t_ref の間そのまま保つ。
//
// 単位：V [mV]、t [ms]、R_in [MΩ]、I [nA]（MΩ × nA = mV）。
// 刺激電流が一定の区間では解析解 V(t) = V∞ + (V0 − V∞) e^{−t/τ}（V∞ = E_L + R_in I）でつなぎ、
// 閾値に達する時刻も解析的に求める。したがってスパイク時刻は時間刻みに依らず正確で、
// 時間刻みは描画用の標本化の間隔にだけ使う。

export const MAX_SAMPLES = 400_000;

export const LIF_PARAMS = [
  { key: 'I_amp', label: '入力電流', symbol: 'I', unit: 'nA', min: -5, max: 20, step: 0.05, default: 2, group: 'stim',
    desc: '細胞内へ注入する電流。入力抵抗をかけた R_in I が、定常状態で静止電位から何 mV 上がるかを表す。' },
  { key: 't_on', label: '刺激の開始時刻', symbol: 't_{\\mathrm{on}}', unit: 'ms', min: 0, max: 2000, step: 1, default: 20, group: 'stim',
    desc: 'この時刻から矩形の電流を流す。' },
  { key: 't_dur', label: '刺激の持続時間', symbol: 't_{\\mathrm{dur}}', unit: 'ms', min: 0, max: 2000, step: 1, default: 160, group: 'stim',
    desc: '電流を流し続ける長さ。' },
  { key: 'tau_m', label: '膜時定数', symbol: '\\tau_m', unit: 'ms', min: 1, max: 100, step: 0.5, default: 10, group: 'membrane',
    desc: '比膜抵抗 × 比膜容量（= 入力抵抗 × 細胞全体の膜容量）。膜電位が定常値に近づく速さを決める。' },
  { key: 'R_m', label: '入力抵抗', symbol: 'R_{\\mathrm{in}}', unit: 'MΩ', min: 1, max: 500, step: 1, default: 10, group: 'membrane',
    desc: '細胞全体の入力抵抗。大きいほど同じ電流で大きく脱分極する。' },
  { key: 'E_L', label: '静止膜電位', symbol: 'E_L', unit: 'mV', min: -90, max: -40, step: 0.5, default: -65, group: 'membrane',
    desc: '入力がないときに膜電位が落ち着く電位。' },
  { key: 'V_th', label: '閾値電位', symbol: 'V_{\\mathrm{th}}', unit: 'mV', min: -80, max: 0, step: 0.5, default: -50, group: 'spike',
    desc: '膜電位がここに達するとスパイクとみなす。' },
  { key: 'V_reset', label: 'リセット電位', symbol: 'V_{\\mathrm{reset}}', unit: 'mV', min: -100, max: -10, step: 0.5, default: -65, group: 'spike',
    desc: 'スパイクの直後に膜電位を戻す値。' },
  { key: 't_ref', label: '不応期', symbol: 't_{\\mathrm{ref}}', unit: 'ms', min: 0, max: 50, step: 0.5, default: 2, group: 'spike',
    desc: 'スパイクのあと膜電位を V_reset に保つ時間。' },
  { key: 't_max', label: '計算する時間', symbol: 'T', unit: 'ms', min: 10, max: 2000, step: 10, default: 200, group: 'numeric',
    desc: '0 からこの時刻まで計算する。' },
  { key: 'dt', label: '描画の間隔', symbol: '\\Delta t', unit: 'ms', min: 0.01, max: 1, step: 0.01, default: 0.1, group: 'numeric',
    desc: 'グラフに描く点の間隔。スパイク時刻の精度には影響しない（解析解で求めるため）。' },
];

export const LIF_DEFAULTS = Object.fromEntries(LIF_PARAMS.map((p) => [p.key, p.default]));

export function validateLIF(input) {
  const errors = [];
  const notices = [];
  const p = { ...LIF_DEFAULTS };
  for (const spec of LIF_PARAMS) {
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
  if (!errors.length && p.V_reset >= p.V_th) errors.push('リセット電位は閾値電位より低くする');
  if (!errors.length && p.E_L >= p.V_th) notices.push('静止膜電位が閾値以上なので、入力がなくても発火し続ける');
  const samples = Math.ceil(p.t_max / p.dt - 1e-9);
  if (samples > MAX_SAMPLES) errors.push(`描画点が ${samples.toLocaleString()} 個になり上限を超える。描画の間隔を大きくする`);
  return { ok: errors.length === 0, errors, notices, params: { ...p, samples } };
}

export function inputCurrent(t, p) {
  return t >= p.t_on && t < p.t_on + p.t_dur ? p.I_amp : 0;
}

/** 刺激電流が切り替わる時刻（t より後で最初のもの） */
function nextEdge(t, p) {
  const edges = [p.t_on, p.t_on + p.t_dur].filter((x) => x > t + 1e-12);
  return edges.length ? Math.min(...edges) : Infinity;
}

/**
 * 時刻 t から te まで、刺激電流が一定の区間ごとに解析解で進める。
 * state = { V, refEnd }。スパイクは spikes に時刻を追加する。
 */
function advance(state, t, te, p, spikes) {
  while (t < te - 1e-12) {
    const segEnd = Math.min(te, nextEdge(t, p));
    if (t < state.refEnd) {
      const until = Math.min(segEnd, state.refEnd);
      state.V = p.V_reset;
      t = until;
      continue;
    }
    const I = inputCurrent(t, p);
    const Vinf = p.E_L + p.R_m * I;
    if (state.V >= p.V_th) {
      // 静止電位が閾値以上の場合など、すでに閾値にいるならその場でスパイク
      spikes.push(t);
      state.V = p.V_reset;
      state.refEnd = t + p.t_ref;
      if (p.t_ref === 0 && Vinf >= p.V_th && p.V_reset >= p.V_th) break;
      continue;
    }
    if (Vinf > p.V_th) {
      const ts = t + p.tau_m * Math.log((state.V - Vinf) / (p.V_th - Vinf));
      if (ts <= segEnd + 1e-12) {
        spikes.push(ts);
        state.V = p.V_reset;
        state.refEnd = ts + p.t_ref;
        t = ts;
        continue;
      }
    }
    state.V = Vinf + (state.V - Vinf) * Math.exp(-(segEnd - t) / p.tau_m);
    t = segEnd;
  }
}

export function simulateLIF(input) {
  const v = validateLIF(input);
  if (!v.ok) return { ok: false, errors: v.errors, notices: v.notices };
  const p = v.params;
  const n = p.samples;
  const t = new Float64Array(n + 1);
  const V = new Float64Array(n + 1);
  const I = new Float64Array(n + 1);
  const spikes = [];
  const state = { V: p.E_L, refEnd: -Infinity };
  V[0] = state.V;
  I[0] = inputCurrent(0, p);
  for (let i = 0; i < n; i++) {
    const t0 = i * p.dt;
    const t1 = Math.min(p.t_max, (i + 1) * p.dt);
    advance(state, t0, t1, p, spikes);
    t[i + 1] = t1;
    V[i + 1] = state.V;
    I[i + 1] = inputCurrent(t1, p);
  }
  return {
    ok: true,
    errors: [],
    notices: v.notices,
    params: p,
    series: { t, V, I },
    spikes,
    features: lifFeatures(spikes, p),
  };
}

export function lifFeatures(spikes, p) {
  const inStim = spikes.filter((x) => x >= p.t_on && x < p.t_on + p.t_dur);
  const rate = inStim.length >= 2 ? (inStim.length - 1) / (inStim.at(-1) - inStim[0]) * 1000 : null;
  return {
    count: spikes.length,
    count_in_stim: inStim.length,
    first_spike: inStim[0] ?? null,
    rate_hz: rate,
    analytic_rate_hz: lifRate(p.I_amp, p),
  };
}

/**
 * 一定電流 I での定常的な発火頻度の解析解 [Hz]。
 * リセット後 V_reset から V_th まで上がる時間 τ ln((V∞ − V_reset)/(V∞ − V_th)) と不応期の和の逆数。
 */
export function lifRate(I, p) {
  const Vinf = p.E_L + p.R_m * I;
  if (Vinf <= p.V_th) return 0;
  const T = p.t_ref + p.tau_m * Math.log((Vinf - p.V_reset) / (Vinf - p.V_th));
  return 1000 / T;
}

/** 発火が始まる電流（レオベース）[nA] */
export function lifRheobase(p) {
  return (p.V_th - p.E_L) / p.R_m;
}

/** 解析解の f-I 曲線 */
export function lifFICurve(p, amps) {
  return amps.map((I) => ({ I_amp: I, rate_hz: lifRate(I, p) }));
}

/** 描画用：スパイクの時刻に膜電位の縦線（V_th → +20 mV）を描けるよう、点を挿入した系列を作る */
export function withSpikeMarks(series, spikes, p, top = 20) {
  const t = [], V = [], I = [];
  let k = 0;
  for (let i = 0; i < series.t.length; i++) {
    while (k < spikes.length && spikes[k] <= series.t[i]) {
      const ts = spikes[k++];
      t.push(ts, ts, ts);
      V.push(p.V_th, top, p.V_reset);
      I.push(inputCurrent(ts, p), inputCurrent(ts, p), inputCurrent(ts, p));
    }
    t.push(series.t[i]);
    V.push(series.V[i]);
    I.push(series.I[i]);
  }
  return { t, V, I };
}
