import { describe, it, expect } from 'vitest';
import path from 'node:path';
import { gradeNumeric, gradeExpression, gradeProblem, normalizeInput, previewTex, partsOf } from '../src/lib/grader.mjs';
import { loadContent } from '../src/lib/content/load.mjs';

const spec = {
  kind: 'expression',
  expr: 'R*T/(z*F)*log(c_out/c_in)',
  variables: { R: [1, 10], T: [1, 10], z: [1, 3], F: [1, 10], c_in: [0.1, 10], c_out: [0.1, 10] },
};

describe('数式の採点', () => {
  it('等価な書き換えはすべて正解', () => {
    for (const x of ['-R*T/(z*F)*ln(c_in/c_out)', '(R T)/(z F)*(log(c_out) - log(c_in))', 'R*T*log(c_out/c_in)/(F*z)', 'R×T/(z×F)·ln(c_out/c_in)']) {
      expect(gradeExpression(x, spec, 's').status, x).toBe('correct');
    }
  });
  it('符号・逆数・係数の誤りは不正解', () => {
    for (const x of ['R*T/(z*F)*ln(c_in/c_out)', 'z*F/(R*T)*ln(c_out/c_in)', '2*R*T/(z*F)*ln(c_out/c_in)']) {
      expect(gradeExpression(x, spec, 's').status, x).toBe('incorrect');
    }
  });
  it('使えない記号や読めない式は採点せずに理由を返す', () => {
    expect(gradeExpression('R*T/(z*F)*ln(c_out/c_in) + q', spec).status).toBe('invalid');
    expect(gradeExpression('R*T/(z*F', spec).status).toBe('invalid');
    expect(gradeExpression('', spec).status).toBe('invalid');
    expect(gradeExpression('foo(R)', spec).status).toBe('invalid');
  });
  it('「a/b c」のようなあいまいな書き方は採点しない', () => {
    const r = gradeExpression('R T/(z F) ln(c_out/c_in)', spec);
    expect(r.status).toBe('invalid');
    expect(r.message).toMatch(/あいまい/);
    expect(gradeExpression('1/2 R', { kind: 'expression', expr: 'R/2', variables: { R: [1, 2] } }).status).toBe('invalid');
  });
  it('同じ問題では毎回同じ判定になる（乱数は問題ごとに固定）', () => {
    const a = gradeExpression('R*T/(z*F)*ln(c_out/c_in)', spec, 'p1');
    const b = gradeExpression('R*T/(z*F)*ln(c_out/c_in)', spec, 'p1');
    expect(a).toEqual(b);
  });
});

describe('数値の採点', () => {
  const n = { kind: 'numeric', value: -89.06, tolerance: 0.5, unit: 'mV' };
  it('表記の揺れ（全角・単位・指数表記・計算式）を受け付ける', () => {
    for (const x of ['-89.1', '−89 mV', '－８９．０６', '-8.906×10^1', '-8.906e1', '26.73*ln(5/140)']) {
      expect(gradeNumeric(x, n).status, x).toBe('correct');
    }
  });
  it('誤差を超えた値と符号の誤りは不正解', () => {
    expect(gradeNumeric('-88.4', n).status).toBe('incorrect');
    expect(gradeNumeric('89.06', n).status).toBe('incorrect');
  });
  it('相対誤差でも判定できる', () => {
    const r = { kind: 'numeric', value: 4.44e-5, rel_tolerance: 0.03 };
    expect(gradeNumeric('4.4e-5', r).status).toBe('correct');
    expect(gradeNumeric('4.4×10^-5', r).status).toBe('correct');
    expect(gradeNumeric('4.0e-5', r).status).toBe('incorrect');
  });
  it('数値以外は採点しない', () => {
    expect(gradeNumeric('x', n).status).toBe('invalid');
    expect(gradeNumeric('', n).status).toBe('invalid');
  });
});

describe('入力の整形と表示', () => {
  it('全角・数学記号・ln をそろえる', () => {
    expect(normalizeInput('２×ln（x）')).toBe('2*log(x)');
  });
  it('添字付きの変数を下付き文字で表示する', () => {
    expect(previewTex('E_L + R_in*I')).toContain('E_{\\mathrm{L}}');
  });
});

describe('すべての問題の受理例・拒否例', () => {
  const root = path.resolve(import.meta.dirname, '..');
  const { problems } = loadContent(root);
  it('問題が読み込める', () => expect(problems.length).toBeGreaterThan(15));
  for (const p of problems) {
    it(`${p.id}`, () => {
      partsOf(p.answer).forEach((spec, i) => {
        if (spec.kind === 'self-graded') return;
        const inputs = (x) => partsOf(p.answer).map((_, j) => (j === i ? x : partsOf(p.answer)[j].expr ?? String(partsOf(p.answer)[j].value)));
        for (const x of spec.accept ?? []) expect(gradeProblem(p, inputs(x)).results[i].status, x).toBe('correct');
        for (const x of spec.reject ?? []) expect(gradeProblem(p, inputs(x)).results[i].status, x).toBe('incorrect');
      });
    });
  }
});
