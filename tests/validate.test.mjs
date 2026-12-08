// 教材検証の規則が、壊れたデータを確実に止めることを確かめる。
import { describe, it, expect } from 'vitest';
import path from 'node:path';
import { loadContent } from '../src/lib/content/load.mjs';
import { validateContent, findCycle } from '../src/lib/content/validate.mjs';

const root = path.resolve(import.meta.dirname, '..');
const fresh = () => structuredClone(loadContent(root));
const errorsOf = (c) => validateContent(c, { root });

describe('実際の教材データ', () => {
  it('エラーがない', () => {
    expect(errorsOf(fresh())).toEqual([]);
  });
  it('8 分野がそろっている', () => {
    expect(fresh().fields.map((f) => f.id).sort()).toEqual(['cn', 'ec', 'mat', 'ml', 'mn', 'na', 'ne', 'sp']);
  });
});

describe('参照切れと ID 規約', () => {
  it('存在しない前提概念を検出する', () => {
    const c = fresh();
    c.lectures[0].prerequisites = ['mn.does-not-exist'];
    expect(errorsOf(c).join('\n')).toMatch(/mn\.does-not-exist.*存在しない/);
  });
  it('存在しない問題・文献・シミュレーションを検出する', () => {
    const c = fresh();
    c.lectures[0].problems = ['p.mn.membrane.9999'];
    c.lectures[0].references = [{ ref: 'ref.nothing' }];
    c.lectures[0].simulations = ['sim.nothing'];
    const e = errorsOf(c).join('\n');
    expect(e).toMatch(/p\.mn\.membrane\.9999/);
    expect(e).toMatch(/ref\.nothing/);
    expect(e).toMatch(/sim\.nothing/);
  });
  it('種類をまたいだ ID の重複を検出する', () => {
    const c = fresh();
    c.concepts.push({ id: 'mn.hh', title: '重複', level: 'ub', _file: 'content/fields/mn/concepts.yaml#99' });
    expect(errorsOf(c).join('\n')).toMatch(/mn\.hh.*重複/);
  });
  it('講義 ID とフォルダ・ファイル名の不一致を検出する', () => {
    const c = fresh();
    c.lectures[0]._fileName = '07-wrong.md';
    expect(errorsOf(c).join('\n')).toMatch(/ファイル名は id の末尾/);
  });
  it('DOI の形でない文字列を検出する', () => {
    const c = fresh();
    c.lectures[0].papers = [{ doi: 'not-a-doi', citation: 'x' }];
    expect(errorsOf(c).join('\n')).toMatch(/DOI の形でない/);
  });
  it('前提関係の循環を検出する', () => {
    expect(findCycle([['a', ['b']], ['b', ['c']], ['c', ['a']]])).toEqual(['a', 'b', 'c', 'a']);
    expect(findCycle([['a', ['b']], ['b', []]])).toBeNull();
  });
  it('使えないブロック名と閉じていないブロックを検出する', () => {
    const c = fresh();
    c.lectures[0].body += '\n\n:::theorem\nx\n:::\n\n:::definition\n未完\n';
    const e = errorsOf(c).join('\n');
    expect(e).toMatch(/theorem.*使えない/);
    expect(e).toMatch(/閉じていない/);
  });
});

describe('検証レベルの規則', () => {
  it('AI の補助で書いた教材は、人の通読の記録なしに L1 にできない', () => {
    const c = fresh();
    const l = c.lectures.find((x) => x.authoring.by === 'ai-assisted');
    l.verification = { ...l.verification, level: 'L1', checked_on: '2026-12-08' };
    delete l.verification.reviewed_by; // すでに L1 の講義でも、通読の記録を消せば拒否される
    expect(errorsOf(c).join('\n')).toMatch(/reviewed_by/);
    l.verification.reviewed_by = 'reviewer';
    expect(errorsOf(c)).toEqual([]);
  });
  it('L1 には自動検算が必要', () => {
    const c = fresh();
    const l = c.lectures[0];
    l.verification = { level: 'L1', checks: [], checked_on: '2026-12-08', reviewed_by: 'x' };
    expect(errorsOf(c).join('\n')).toMatch(/自動検算/);
  });
  it('存在しない検算を参照すると検出する', () => {
    const c = fresh();
    c.lectures[0].verification.checks = ['checks/mn/test_membrane.py::test_nothing'];
    expect(errorsOf(c).join('\n')).toMatch(/test_nothing.*存在しない/);
  });
  it('L2 には照合した出典と該当箇所が必要', () => {
    const c = fresh();
    const l = c.lectures[0];
    l.verification = { ...l.verification, level: 'L2', checked_on: '2026-12-08', reviewed_by: 'x', sources: [{ ref: 'ref.gerstner-2014' }] };
    expect(errorsOf(c).join('\n')).toMatch(/該当箇所/);
  });
});
