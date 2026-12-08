// 解答の採点（ブラウザと CI の両方で同じコードを使う）。
//
// - numeric：数値。絶対誤差 tolerance か相対誤差 rel_tolerance で判定する。
// - expression：数式。文字列は比べず、各変数に範囲内の乱数を代入して値を比べる（等価な書き換えはすべて正解）。
// - choice：選択肢の番号。
// - self-graded：導出・設計など。模範解答と採点基準（rubric）を見て自己採点する。
//
// 各問題の answer.accept（正解として扱うべき別の書き方）と answer.reject（典型的な誤答）を
// tests/grader.test.mjs がこの採点器にかけ、採点の正しさを CI で確かめる。

import {
  create,
  parseDependencies,
  compileDependencies,
  addDependencies,
  subtractDependencies,
  multiplyDependencies,
  divideDependencies,
  powDependencies,
  unaryMinusDependencies,
  unaryPlusDependencies,
  expDependencies,
  logDependencies,
  log10Dependencies,
  sqrtDependencies,
  sinDependencies,
  cosDependencies,
  tanDependencies,
  sinhDependencies,
  coshDependencies,
  tanhDependencies,
  absDependencies,
  piDependencies,
  eDependencies,
} from 'mathjs';

// 採点に必要な関数だけを読み込む（全機能を読み込むと演習ページが 900 KB を超えるため）
const math = create(
  {
    parseDependencies, compileDependencies, addDependencies, subtractDependencies, multiplyDependencies,
    divideDependencies, powDependencies, unaryMinusDependencies, unaryPlusDependencies, expDependencies,
    logDependencies, log10Dependencies, sqrtDependencies, sinDependencies, cosDependencies, tanDependencies,
    sinhDependencies, coshDependencies, tanhDependencies, absDependencies, piDependencies, eDependencies,
  },
  { number: 'number' },
);

export const ALLOWED_FUNCTIONS = ['exp', 'log', 'ln', 'sqrt', 'sin', 'cos', 'tan', 'sinh', 'cosh', 'tanh', 'abs', 'log10'];
export const ALLOWED_CONSTANTS = ['pi', 'e'];
/** 変数名に使えない名前（mathjs の定数・関数と衝突するもの）。問題の検証で使う。 */
const RESERVED = new Set(['i', 'e', 'E', 'pi', 'PI', 'Infinity', 'NaN', 'null', 'true', 'false', 'phi', 'tau', 'version', ...ALLOWED_FUNCTIONS]);
export function isReservedName(name) {
  return RESERVED.has(name) || name in math;
}

/** 全角や数学記号を、式として解釈できる形にそろえる。 */
export function normalizeInput(raw) {
  return String(raw ?? '')
    .normalize('NFKC')
    .replace(/[−–—]/g, '-')
    .replace(/[×·⋅]/g, '*')
    .replace(/÷/g, '/')
    .replace(/\bln\s*\(/g, 'log(')
    .replace(/\*\*/g, '^')
    .trim();
}

function parse(input) {
  let node;
  try {
    node = math.parse(normalizeInput(input));
  } catch (e) {
    return { error: `式として読めない：${e.message}` };
  }
  // 「a/b c」のように割り算と暗黙の掛け算が並ぶ書き方は、人によって読み方が分かれるので採点しない
  let ambiguous = false;
  node.traverse((n) => {
    const implicitMul = (a) => a?.isOperatorNode && a.op === '*' && a.implicit;
    const division = (a) => a?.isOperatorNode && a.op === '/';
    // 分母が括弧なしの暗黙の掛け算（a/b c）、または割り算のあとに暗黙の掛け算（1/2x）
    if (division(n) && implicitMul(n.args[1])) ambiguous = true;
    if (implicitMul(n) && division(n.args[0])) ambiguous = true;
  });
  if (ambiguous) return { error: '「a/b c」のような書き方はあいまいなので、* と括弧で明示する（例：(a/b)*c または a/(b*c)）' };
  return { node };
}

/** 式に出てくる変数名（関数名を除く）。 */
function symbolsOf(node) {
  const out = new Set();
  node.traverse((n, path, parent) => {
    if (n.isSymbolNode && !(parent?.isFunctionNode && path === 'fn')) out.add(n.name);
  });
  return out;
}

function functionsOf(node) {
  const out = new Set();
  node.traverse((n) => {
    if (n.isFunctionNode) out.add(n.fn.name ?? String(n.fn));
  });
  return out;
}

/** 問題 ID から決まる擬似乱数（同じ問題では毎回同じ点で比べる）。 */
function rng(seedText) {
  let h = 2166136261;
  for (const ch of seedText) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
  let a = h >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function scopeFns() {
  return { ln: (x) => Math.log(x) };
}

const close = (a, b, rel = 1e-7) => Math.abs(a - b) <= rel * Math.max(1, Math.abs(a), Math.abs(b));

export function gradeNumeric(input, spec) {
  if (!String(input ?? '').trim()) return { status: 'invalid', message: '値を入力する' };
  let text = normalizeInput(input);
  if (spec.unit) text = text.replace(new RegExp(`\\s*${spec.unit.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*$`), '');
  text = text.replace(/(\d)\s*\*\s*10\s*\^\s*\(?\s*(-?\d+)\s*\)?/g, '$1e$2');
  const p = parse(text);
  if (p.error) return { status: 'invalid', message: p.error };
  const syms = [...symbolsOf(p.node)].filter((s) => !ALLOWED_CONSTANTS.includes(s));
  if (syms.length) return { status: 'invalid', message: `数値で答える（使えない記号：${syms.join(', ')}）` };
  let v;
  try {
    v = p.node.evaluate(scopeFns());
  } catch (e) {
    return { status: 'invalid', message: `計算できない：${e.message}` };
  }
  if (typeof v !== 'number' || !Number.isFinite(v)) return { status: 'invalid', message: '有限の実数で答える' };
  const tol = spec.tolerance ?? Math.abs(spec.value) * (spec.rel_tolerance ?? 0);
  const ok = Math.abs(v - spec.value) <= tol + 1e-12;
  return { status: ok ? 'correct' : 'incorrect', value: v };
}

export function gradeExpression(input, spec, seed = 'athena') {
  if (!String(input ?? '').trim()) return { status: 'invalid', message: '式を入力する' };
  const user = parse(input);
  if (user.error) return { status: 'invalid', message: user.error };
  const ref = parse(spec.expr);
  if (ref.error) throw new Error(`模範解答の式が読めない：${spec.expr}`);
  const vars = Object.keys(spec.variables ?? {});
  const unknown = [...symbolsOf(user.node)].filter((s) => !vars.includes(s) && !ALLOWED_CONSTANTS.includes(s));
  if (unknown.length) return { status: 'invalid', message: `使えない記号：${unknown.join(', ')}（使える変数：${vars.join(', ')}）` };
  const badFns = [...functionsOf(user.node)].filter((f) => !ALLOWED_FUNCTIONS.includes(f));
  if (badFns.length) return { status: 'invalid', message: `使えない関数：${badFns.join(', ')}` };

  const u = user.node.compile();
  const r = ref.node.compile();
  const rand = rng(seed + spec.expr);
  let compared = 0;
  for (let k = 0; k < 60 && compared < 16; k++) {
    const scope = scopeFns();
    for (const [name, [lo, hi]] of Object.entries(spec.variables)) scope[name] = lo + (hi - lo) * rand();
    let a, b;
    try {
      b = r.evaluate({ ...scope });
    } catch {
      continue;
    }
    if (typeof b !== 'number' || !Number.isFinite(b)) continue;
    try {
      a = u.evaluate({ ...scope });
    } catch (e) {
      return { status: 'incorrect', message: `計算できない点がある：${e.message}` };
    }
    if (typeof a !== 'number' || !Number.isFinite(a) || !close(a, b)) return { status: 'incorrect' };
    compared++;
  }
  if (compared < 8) throw new Error(`模範解答「${spec.expr}」を変数の範囲で十分に計算できない（範囲を見直す）`);
  return { status: 'correct' };
}

export function gradeChoice(input, spec) {
  if (input === '' || input == null) return { status: 'invalid', message: '選択肢を選ぶ' };
  return { status: Number(input) === spec.correct ? 'correct' : 'incorrect' };
}

/** 1 つの解答欄を採点する。 */
export function gradePart(input, spec, seed) {
  switch (spec.kind) {
    case 'numeric':
      return gradeNumeric(input, spec);
    case 'expression':
      return gradeExpression(input, spec, seed);
    case 'choice':
      return gradeChoice(input, spec);
    case 'self-graded':
      return { status: 'self' };
    default:
      throw new Error(`採点できない answer.kind：${spec.kind}`);
  }
}

/** 解答欄の一覧（parts がなければ answer 自体が 1 つの欄）。 */
export function partsOf(answer) {
  return answer.parts ?? [answer];
}

/**
 * 問題全体を採点する。inputs は解答欄の順の配列。
 * 1 つでも invalid があれば invalid、すべて correct なら correct。self は自己採点待ち。
 */
export function gradeProblem(problem, inputs) {
  const parts = partsOf(problem.answer);
  const results = parts.map((spec, i) => gradePart(inputs[i], spec, `${problem.id}#${i}`));
  let status = 'correct';
  if (results.some((r) => r.status === 'invalid')) status = 'invalid';
  else if (results.some((r) => r.status === 'incorrect')) status = 'incorrect';
  else if (results.some((r) => r.status === 'self')) status = 'self';
  return { status, results };
}

const GREEK = ['alpha', 'beta', 'gamma', 'delta', 'epsilon', 'lambda', 'mu', 'sigma', 'theta', 'omega', 'phi', 'tau', 'rho', 'kappa', 'nu'];
const symTex = (name) => {
  const [base, ...rest] = name.split('_');
  const b = GREEK.includes(base) ? `\\${base}` : base.length > 1 ? `\\mathrm{${base}}` : base;
  return rest.length ? `${b}_{\\mathrm{${rest.join('\\_')}}}` : b;
};
function texHandler(node, options) {
  if (node.isSymbolNode && !ALLOWED_FUNCTIONS.includes(node.name)) {
    if (node.name === 'pi') return '\\pi';
    return symTex(node.name);
  }
  if (node.isFunctionNode && (node.fn.name === 'log' || node.fn.name === 'ln') && node.args.length === 1) {
    return `\\ln\\left(${node.args[0].toTex(options)}\\right)`;
  }
  if (node.isOperatorNode && node.op === '*') {
    return node.args.map((a) => a.toTex(options)).join(node.implicit ? '\\,' : ' \\cdot ');
  }
  return undefined;
}

/** 入力した式を LaTeX にしてプレビューに使う。読めなければ null。 */
export function previewTex(input) {
  const p = parse(input);
  if (p.error) return null;
  try {
    return p.node.toTex({ parenthesis: 'auto', implicit: 'show', handler: texHandler });
  } catch {
    return null;
  }
}
