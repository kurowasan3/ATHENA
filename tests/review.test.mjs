import { describe, it, expect } from 'vitest';
import { qualityOf, scheduleOf, dueReviews, wrongProblems, masteryByConcept, isLearned, recommendNext, RETRY_AFTER_MS } from '../src/lib/review.mjs';

const t0 = Date.parse('2026-12-01T00:00:00Z');
const at = (days, extra = {}) => ({ created_at: new Date(t0 + days * 864e5).toISOString(), kind: 'auto', problem_id: 'p1', ...extra });

describe('解答の質', () => {
  it('不正解 0・ヒントあり正解 3・正解 4・簡単 5', () => {
    expect(qualityOf(at(0, { correct: false }))).toBe(0);
    expect(qualityOf(at(0, { correct: true, hint_level: 1 }))).toBe(3);
    expect(qualityOf(at(0, { correct: true }))).toBe(4);
    expect(qualityOf(at(0, { correct: true, self_rating: 'easy' }))).toBe(5);
  });
  it('自己採点は採点基準を満たした割合で決まる', () => {
    expect(qualityOf(at(0, { kind: 'self', score: 1 }))).toBe(4);
    expect(qualityOf(at(0, { kind: 'self', score: 2 / 3 }))).toBe(3);
    expect(qualityOf(at(0, { kind: 'self', score: 1 / 3 }))).toBe(0);
  });
});

describe('復習スケジュール', () => {
  it('正解が続くと間隔が 1 日 → 3 日 → 伸びていく', () => {
    const s1 = scheduleOf([at(0, { correct: true })]);
    expect(s1.interval_days).toBe(1);
    const s2 = scheduleOf([at(0, { correct: true }), at(1, { correct: true })]);
    expect(s2.interval_days).toBe(3);
    const s3 = scheduleOf([at(0, { correct: true }), at(1, { correct: true }), at(4, { correct: true })]);
    expect(s3.interval_days).toBeGreaterThan(3);
  });
  it('誤答すると間隔が戻り、10 分後に再出題される', () => {
    const s = scheduleOf([at(0, { correct: true }), at(1, { correct: true }), at(4, { correct: false })]);
    expect(s.interval_days).toBe(0);
    expect(s.lapses).toBe(1);
    expect(Date.parse(s.due_at) - Date.parse(at(4).created_at)).toBe(RETRY_AFTER_MS);
  });
  it('期限が来た問題だけを古い順に返し、非公開の問題は除く', () => {
    const list = [at(0, { problem_id: 'a', correct: true }), at(0, { problem_id: 'b', correct: false }), at(0, { problem_id: 'c', correct: false })];
    const due = dueReviews(list, ['a', 'b'], t0 + 2 * 864e5);
    expect(due.map((d) => d.problem_id)).toEqual(['b', 'a']);
    expect(dueReviews(list, ['a', 'b'], t0 + 60e3)).toEqual([]);
  });
  it('最後に誤答した問題を集める', () => {
    const list = [at(0, { problem_id: 'a', correct: false }), at(1, { problem_id: 'a', correct: true }), at(0, { problem_id: 'b', correct: false })];
    expect(wrongProblems(list, ['a', 'b'])).toEqual(['b']);
  });
});

describe('理解度と推薦', () => {
  const problems = new Map([
    ['p1', { concepts: ['mn.a'] }],
    ['p2', { concepts: ['mn.a'] }],
  ]);
  it('正解が多く最近ほど理解度が高い', () => {
    const now = t0 + 864e5;
    const good = masteryByConcept([at(0, { correct: true }), at(0, { problem_id: 'p2', correct: true })], problems, now).get('mn.a');
    const bad = masteryByConcept([at(0, { correct: false }), at(0, { problem_id: 'p2', correct: false })], problems, now).get('mn.a');
    expect(good.mean).toBeGreaterThan(0.7);
    expect(bad.mean).toBeLessThan(0.3);
    expect(isLearned(good)).toBe(true);
    expect(isLearned(bad)).toBe(false);
  });
  it('前提が身についた概念のうち、後に続く概念が多いものを勧める', () => {
    const concepts = [
      { id: 'mn.a', prerequisites: ['math.x'] },
      { id: 'mn.b', prerequisites: ['mn.a'] },
      { id: 'mn.c', prerequisites: ['mn.b'] },
      { id: 'mn.d', prerequisites: ['math.x'] },
    ];
    const taughtBy = { 'mn.a': ['l1'], 'mn.b': ['l2'], 'mn.c': ['l3'], 'mn.d': ['l4'] };
    const rec = recommendNext({ concepts, taughtBy, mastery: new Map(), progress: {}, problemsByConcept: { 'mn.a': 2, 'mn.b': 1, 'mn.c': 1, 'mn.d': 1 } });
    expect(rec.map((r) => r.id)).toEqual(['mn.a', 'mn.d']);
    expect(rec[0].unlocks).toBe(2);
    const learned = new Map([['mn.a', { mean: 0.9, n: 3, attempts: 3 }]]);
    const rec2 = recommendNext({ concepts, taughtBy, mastery: learned, progress: {}, problemsByConcept: { 'mn.a': 2, 'mn.b': 1, 'mn.c': 1, 'mn.d': 1 } });
    expect(rec2.map((r) => r.id)).toEqual(['mn.b', 'mn.d']);
  });
});
