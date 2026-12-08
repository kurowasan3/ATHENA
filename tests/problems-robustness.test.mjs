// すべての問題に共通する採点の頑健さの確認（問題を追加したときもそのまま使う）。
// - 正答と受理例は、乱数の種を変えても毎回正解になる（採点が代入点の選び方に左右されない）
// - 典型的な誤り（符号・桁・逆数・2 倍・定数のずれ）を機械的に作り、すべて誤答になる
import { describe, it, expect } from 'vitest';
import path from 'node:path';
import { gradePart, partsOf } from '../src/lib/grader.mjs';
import { loadContent } from '../src/lib/content/load.mjs';

const root = path.resolve(import.meta.dirname, '..');
const { problems } = loadContent(root);
const SEEDS = Array.from({ length: 20 }, (_, i) => `seed-${i}`);

describe('数値の問題：機械的に作った誤答はすべて不正解', () => {
  for (const p of problems) {
    partsOf(p.answer).forEach((spec, i) => {
      if (spec.kind !== 'numeric') return;
      it(`${p.id}#${i}`, () => {
        const tol = spec.tolerance ?? Math.abs(spec.value) * spec.rel_tolerance;
        // 許容誤差が正解の大きさに比べて十分小さいこと（2 割未満）
        expect(tol / Math.abs(spec.value)).toBeLessThan(0.2);
        const wrong = [-spec.value, spec.value * 10, spec.value / 10, spec.value + 3 * tol, spec.value - 3 * tol, spec.value * 2, spec.value / 2];
        for (const w of wrong) expect(gradePart(String(w), spec, p.id).status, String(w)).toBe('incorrect');
        expect(gradePart(String(spec.value), spec, p.id).status).toBe('correct');
      });
    });
  }
});

describe('式の問題：乱数の種によらず同じ判定になり、機械的な誤答は不正解', () => {
  for (const p of problems) {
    partsOf(p.answer).forEach((spec, i) => {
      if (spec.kind !== 'expression') return;
      it(`${p.id}#${i}`, () => {
        for (const seed of SEEDS) {
          expect(gradePart(spec.expr, spec, seed).status, `正答 / ${seed}`).toBe('correct');
          for (const x of spec.accept ?? []) expect(gradePart(x, spec, seed).status, `${x} / ${seed}`).toBe('correct');
          for (const x of spec.reject ?? []) expect(gradePart(x, spec, seed).status, `${x} / ${seed}`).toBe('incorrect');
        }
        const e = `(${spec.expr})`;
        const wrong = [`-${e}`, `2*${e}`, `${e}/2`, `${e}*(1 + 1e-4)`, `${e} + 1`, `1/${e}`, `${e}^2`];
        for (const w of wrong) {
          for (const seed of SEEDS.slice(0, 5)) expect(gradePart(w, spec, seed).status, `${w} / ${seed}`).toBe('incorrect');
        }
      });
    });
  }
});
