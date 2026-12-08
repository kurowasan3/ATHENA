import { describe, it, expect } from 'vitest';
import { mergeProgress, fromRows, toRows, lastReading } from '../src/lib/progress-merge.mjs';

describe('学習履歴の統合', () => {
  it('講義ごとに新しい方を採用する', () => {
    const local = { a: { status: 'read', updated_at: '2026-12-08T10:00:00Z', read_at: '2026-12-08T10:00:00Z' } };
    const remote = { a: { status: 'reading', updated_at: '2026-12-08T09:00:00Z' }, b: { status: 'reading', updated_at: '2026-12-01T00:00:00Z' } };
    const m = mergeProgress(local, remote);
    expect(m.a.status).toBe('read');
    expect(m.b.status).toBe('reading');
  });
  it('新しい側が読書中でも、古い側の読了日時は残す', () => {
    const local = { a: { status: 'reading', updated_at: '2026-12-08T12:00:00Z', last_section: 'sec-3' } };
    const remote = { a: { status: 'read', updated_at: '2026-12-08T10:00:00Z', read_at: '2026-12-08T10:00:00Z' } };
    const m = mergeProgress(local, remote);
    expect(m.a.status).toBe('reading');
    expect(m.a.read_at).toBe('2026-12-08T10:00:00Z');
    expect(m.a.last_section).toBe('sec-3');
  });
  it('サーバーの行と相互に変換できる', () => {
    const p = { 'mn.hh.03': { status: 'read', last_section: null, updated_at: '2026-12-08T10:00:00Z', read_at: '2026-12-08T10:00:00Z' } };
    expect(fromRows(toRows(p, 'u1'))).toEqual(p);
    expect(fromRows([{ lecture_id: 'x', status: 'bogus', updated_at: 'now' }])).toEqual({});
  });
  it('続きから読む講義は、公開中で読書中のうち最新のもの', () => {
    const p = {
      a: { status: 'reading', updated_at: '2026-12-08T10:00:00Z' },
      b: { status: 'reading', updated_at: '2026-12-08T11:00:00Z' },
      c: { status: 'read', updated_at: '2026-12-08T12:00:00Z' },
      d: { status: 'reading', updated_at: '2026-12-08T13:00:00Z' },
    };
    expect(lastReading(p, ['a', 'b', 'c']).id).toBe('b');
    expect(lastReading({}, ['a'])).toBeNull();
  });
});
