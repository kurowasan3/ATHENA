// 採点器の境界ケース：偶然の一致、定義域、特異点、数値誤差、演算子の優先順位、単位。
// 乱数代入による採点は同値性の証明ではないので、「誤って正解にしない」「判定できないときは断定しない」を確かめる。
import { describe, it, expect } from 'vitest';
import { gradeNumeric, gradeExpression } from '../src/lib/grader.mjs';

const ex = (expr, variables) => ({ kind: 'expression', expr, variables });
const g = (input, spec) => gradeExpression(input, spec, 'edge').status;

describe('偶然の一致で正解にしない', () => {
  const s = ex('(g1*E1 + g2*E2)/(g1 + g2)', { g1: [0.1, 5], g2: [0.1, 5], E1: [-100, 60], E2: [-100, 60] });
  it('ごくわずかにずれた式は不正解（相対 1e-6 を超えるずれ）', () => {
    expect(g('(g1*E1 + g2*E2)/(g1 + g2) * (1 + 1e-5)', s)).toBe('incorrect');
    expect(g('(g1*E1 + g2*E2)/(g1 + g2) + 0.001', s)).toBe('incorrect');
  });
  it('特定の点（g1 = g2）でだけ一致する式は不正解', () => {
    expect(g('(E1 + E2)/2', s)).toBe('incorrect');
  });
  it('変数を入れ替えた式は不正解', () => {
    expect(g('(g1*E2 + g2*E1)/(g1 + g2)', s)).toBe('incorrect');
  });
  it('値がごく小さい問題でも、非同値な式を正解にしない（以前は絶対誤差 1e-7 未満を一致とみなしていた）', () => {
    const tiny = ex('x*1e-9', { x: [1, 2] });
    expect(g('2*x*1e-9', tiny)).toBe('incorrect');
    expect(g('x*1e-9 + 1e-12', tiny)).toBe('incorrect');
    expect(g('x/1e9', tiny)).toBe('correct');
  });
  it('値がごく大きい問題でも同じように判定する', () => {
    const huge = ex('x*1e12', { x: [1, 2] });
    expect(g('x*1e12*(1 + 1e-4)', huge)).toBe('incorrect');
    expect(g('1e12*x', huge)).toBe('correct');
  });
  it('対数の底の違い（log と log10）は不正解', () => {
    const s2 = ex('log(x)', { x: [0.5, 20] });
    expect(g('log10(x)', s2)).toBe('incorrect');
  });
});

describe('同値な式は正解にする', () => {
  it('値が 0 をまたぐ問題で、0 の近くの点でも丸め誤差を誤りとみなさない', () => {
    const s = ex('(g1*E1 + g2*E2)/(g1 + g2)', { g1: [0.1, 5], g2: [0.1, 5], E1: [-100, 100], E2: [-100, 100] });
    for (const seed of ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']) {
      expect(gradeExpression('E1 + g2*(E2 - E1)/(g1 + g2)', s, seed).status).toBe('correct');
    }
  });
  it('除去できる特異点を含む式（(x²−1)/(x−1) と x+1）', () => {
    expect(g('(x^2 - 1)/(x - 1)', ex('x + 1', { x: [-3, 3] }))).toBe('correct');
  });
  it('対数の性質による書き換え', () => {
    const s = ex('log(a/b)', { a: [0.1, 10], b: [0.1, 10] });
    expect(g('log(a) - log(b)', s)).toBe('correct');
    expect(g('-log(b/a)', s)).toBe('correct');
  });
});

describe('定義域', () => {
  it('問題の範囲（正の数）では |x| と x は区別しない（範囲の外の違いは問わない）', () => {
    expect(g('abs(x)', ex('x', { x: [0.1, 5] }))).toBe('correct');
    expect(g('sqrt(x^2)', ex('x', { x: [0.1, 5] }))).toBe('correct');
  });
  it('範囲に負の数を含めば |x| と x は区別する', () => {
    expect(g('abs(x)', ex('x', { x: [-5, 5] }))).toBe('incorrect');
  });
  it('範囲の一部で計算できないが、計算できる点では一致する式は、誤答と決めずに入力し直しを促す', () => {
    // log(a) − log(b) は a/b > 0 なら log(a/b) と同じだが、a < 0 の点では計算できない
    const s = ex('log(a/b)', { a: [-5, -0.1], b: [-5, -0.1] });
    const r = gradeExpression('log(a) - log(b)', s, 'edge');
    expect(r.status).toBe('invalid');
    expect(r.message).toMatch(/計算できない/);
  });
  it('計算できない点があっても、計算できる点で違えば不正解', () => {
    const s = ex('log(x)', { x: [-1, 5] }); // 模範解答が計算できる点（x > 0）だけで比べる
    expect(g('log(x) + 1', s)).toBe('incorrect');
  });
  it('0 で割る式は、その点だけでなく全体で判定する', () => {
    const s = ex('1/x', { x: [0.5, 2] });
    expect(g('1/(x - 1)', s)).toBe('incorrect');
  });
});

describe('数値誤差で判定しきれない場合', () => {
  it('打ち消し合いで精度を失う式は、正解とも不正解とも断定しない', () => {
    // (x + 1e8) − 1e8 は x と同値だが、倍精度では相対 1e-9 程度の誤差が出る
    const r = gradeExpression('(x + 1e8) - 1e8', ex('x', { x: [0.1, 1] }), 'edge');
    expect(['correct', 'invalid']).toContain(r.status);
    expect(r.status).not.toBe('incorrect');
  });
});

describe('演算子の優先順位（一般的な数学の約束どおりに読む）', () => {
  it('−x² は −(x²)', () => {
    expect(g('-x^2', ex('-(x^2)', { x: [0.5, 3] }))).toBe('correct');
    expect(g('-x^2', ex('(-x)^2', { x: [0.5, 3] }))).toBe('incorrect');
  });
  it('a/b/c は (a/b)/c', () => {
    expect(g('a/b/c', ex('a/(b*c)', { a: [1, 2], b: [1, 2], c: [1, 2] }))).toBe('correct');
    expect(g('a/b/c', ex('a*c/b', { a: [1, 2], b: [1, 2], c: [1.5, 2] }))).toBe('incorrect');
  });
  it('累乗は右から結合する（2^3^x は 2^(3^x)）', () => {
    expect(g('2^3^x', ex('2^(3^x)', { x: [0.1, 1] }))).toBe('correct');
  });
  it('e^-k*V は e^(−k)·V と読む（e^(−kV) ではない）', () => {
    expect(g('e^-k*V', ex('exp(-k*V)', { k: [0.5, 1], V: [1, 3] }))).toBe('incorrect');
    expect(g('e^(-k*V)', ex('exp(-k*V)', { k: [0.5, 1], V: [1, 3] }))).toBe('correct');
  });
});

describe('数値の採点：単位', () => {
  const c = { kind: 'numeric', value: 0.6198, tolerance: 0.01, unit: 'μF/cm²' };
  it('問題の単位（上付き文字・マイクロ記号の表記揺れを含む）は付けても付けなくてもよい', () => {
    for (const x of ['0.62', '0.62 μF/cm²', '0.62μF/cm2', '0.62 µF/cm²', '0.62 μF/cm^2'.replace('^2', '²')]) {
      expect(gradeNumeric(x, c).status, x).toBe('correct');
    }
  });
  it('別の単位で答えた場合は、誤答にせず入力し直しを促す', () => {
    const r = gradeNumeric('620 nF/cm²', c);
    expect(r.status).toBe('invalid');
    expect(r.message).toMatch(/μF\/cm²/);
    expect(gradeNumeric('-0.089 V', { kind: 'numeric', value: -89.06, tolerance: 0.5, unit: 'mV' }).status).toBe('invalid');
  });
  it('無限大や計算できない値は採点しない', () => {
    const n = { kind: 'numeric', value: 1, tolerance: 0.1 };
    expect(gradeNumeric('1/0', n).status).toBe('invalid');
    expect(gradeNumeric('log(-1)', n).status).toBe('invalid');
  });
});

describe('対数の関数', () => {
  it('log2 を使える（次数の見積もりの問題で自然な書き方）', () => {
    expect(gradeNumeric('log2(16)', { kind: 'numeric', value: 4, tolerance: 0.01 }).status).toBe('correct');
    expect(gradeNumeric('log(16)/log(2)', { kind: 'numeric', value: 4, tolerance: 0.01 }).status).toBe('correct');
    expect(gradeNumeric('ln(16)', { kind: 'numeric', value: 4, tolerance: 0.01 }).status).toBe('incorrect');
  });
});
