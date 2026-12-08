// 教材データの形式検査と参照検査。エラーは「ファイル: 内容」の日本語文字列で返す。
// CI（scripts/validate-content.mjs）と Astro のビルド（src/lib/content/index.mjs）の両方から呼ばれる。

import fs from 'node:fs';
import path from 'node:path';
import { gradePart, partsOf, isReservedName } from '../grader.mjs';
import { validateHH } from '../sim/hh.mjs';
import { validateLIF } from '../sim/lif.mjs';
import {
  FIELD_IDS,
  FOUNDATION_PREFIXES,
  LEVELS,
  VERIFICATION_LEVELS,
  PROBLEM_TYPES,
  BLOCK_KINDS,
  ID_PATTERNS,
  chapterOfLecture,
  chapterOfProblem,
  prefixOf,
} from './ids.mjs';

const TRACKS = ['bio', 'theory', 'data', 'hw'];
const REFERENCE_KINDS = ['textbook', 'lecture-notes', 'open-course', 'paper', 'repository', 'dataset', 'documentation', 'organization'];
const ANSWER_KINDS = ['numeric', 'expression', 'choice', 'self-graded'];
const AUTHORING = ['human', 'ai-assisted'];
const SIM_STATUS = ['planned', 'available'];
const SIM_MODELS = { hh: validateHH, lif: validateLIF };
const DATE = /^\d{4}-\d{2}-\d{2}$/;
const URL_RE = /^https?:\/\/\S+$/;

const isStr = (v) => typeof v === 'string' && v.trim().length > 0;
const isStrArray = (v) => Array.isArray(v) && v.every(isStr);

export function validateContent(content, { root } = {}) {
  const errors = [];
  const err = (item, msg) => errors.push(`${item?._file ?? '(不明)'}: ${msg}`);

  // ---- 全種類で ID が一意であること ----
  const allIds = new Map();
  const register = (item, kind) => {
    if (!isStr(item.id)) return err(item, `${kind} に id がない`);
    if (!ID_PATTERNS[kind].test(item.id)) err(item, `${kind} の id「${item.id}」が ID 規約に合わない`);
    if (allIds.has(item.id)) err(item, `id「${item.id}」が重複している（${allIds.get(item.id)} と同じ）`);
    else allIds.set(item.id, item._file);
  };

  const { fields, concepts, lectures, problems, references, datasets, sims, simDocs = [] } = content;

  // ---- 分野と章 ----
  const fieldById = new Map();
  const chapterById = new Map();
  for (const f of fields) {
    register(f, 'field');
    fieldById.set(f.id, f);
    if (!FIELD_IDS.includes(f.id)) err(f, `分野 id「${f.id}」は 8 分野（${FIELD_IDS.join(', ')}）のどれでもない`);
    if (f._dir !== f.id) err(f, `フォルダ名「${f._dir}」と分野 id「${f.id}」が一致しない`);
    if (!isStr(f.name)) err(f, 'name がない');
    if (!TRACKS.includes(f.track)) err(f, `track は ${TRACKS.join(' / ')} のどれか`);
    if (!isStr(f.description)) err(f, 'description がない');
    if (!Array.isArray(f.chapters) || f.chapters.length === 0) {
      err(f, 'chapters（章の一覧）がない');
      continue;
    }
    const numbers = new Set();
    for (const ch of f.chapters) {
      const item = { ...ch, _file: `${f._file} の章 ${ch.id ?? '(id なし)'}` };
      register(item, 'chapter');
      if (isStr(ch.id) && !ch.id.startsWith(`${f.id}.`)) err(item, `章 id は「${f.id}.」で始める`);
      if (!Number.isInteger(ch.number) || ch.number < 1) err(item, 'number は 1 以上の整数');
      else if (numbers.has(ch.number)) err(item, `章番号 ${ch.number} が重複している`);
      numbers.add(ch.number);
      if (!isStr(ch.title)) err(item, 'title がない');
      if (!(ch.level in LEVELS)) err(item, `level は ${Object.keys(LEVELS).join(' / ')} のどれか`);
      if (ch.topics !== undefined && !isStrArray(ch.topics)) err(item, 'topics は文字列の配列');
      chapterById.set(ch.id, { ...ch, field: f.id });
    }
  }
  for (const id of FIELD_IDS) if (!fieldById.has(id)) errors.push(`content/fields/${id}: 分野「${id}」の field.yaml がない`);
  for (const f of fields) {
    for (const dep of f.depends_on ?? []) if (!fieldById.has(dep)) err(f, `depends_on の分野「${dep}」が存在しない`);
    for (const ch of f.chapters ?? []) {
      for (const pre of ch.prerequisites ?? []) {
        if (!chapterById.has(pre)) err({ _file: `${f._file} の章 ${ch.id}` }, `prerequisites の章「${pre}」が存在しない`);
      }
    }
  }

  // ---- 概念 ----
  const conceptById = new Map();
  for (const c of concepts) {
    register(c, 'concept');
    conceptById.set(c.id, c);
    const prefix = isStr(c.id) ? prefixOf(c.id) : '';
    if (c._file.startsWith('content/fields/')) {
      const dir = c._file.split('/')[2];
      if (prefix !== dir) err(c, `分野「${dir}」の concepts.yaml に置く概念 id は「${dir}.」で始める`);
    } else if (!FOUNDATION_PREFIXES.includes(prefix)) {
      err(c, `基礎概念の id は ${FOUNDATION_PREFIXES.map((p) => p + '.').join(' / ')} のどれかで始める`);
    }
    if (!isStr(c.title)) err(c, 'title がない');
    if (!(c.level in LEVELS)) err(c, `level は ${Object.keys(LEVELS).join(' / ')} のどれか`);
    if (c.prerequisites !== undefined && !isStrArray(c.prerequisites)) err(c, 'prerequisites は概念 id の配列');
  }
  for (const c of concepts) {
    for (const p of c.prerequisites ?? []) if (!conceptById.has(p)) err(c, `前提概念「${p}」が存在しない`);
  }
  const cycle = findCycle(concepts.map((c) => [c.id, c.prerequisites ?? []]));
  if (cycle) errors.push(`content: 概念の前提関係が循環している: ${cycle.join(' → ')}`);

  // ---- 参考文献・データセット・シミュレーション ----
  const refIds = new Set();
  for (const r of references) {
    register(r, 'reference');
    refIds.add(r.id);
    if (!REFERENCE_KINDS.includes(r.kind)) err(r, `kind は ${REFERENCE_KINDS.join(' / ')} のどれか`);
    if (!isStr(r.title)) err(r, 'title がない');
    if (r.authors !== undefined && !isStrArray(r.authors)) err(r, 'authors は文字列の配列');
    if (!isStrArray(r.fields) || r.fields.some((x) => !FIELD_IDS.includes(x))) err(r, 'fields は分野 id の配列');
    if (!Array.isArray(r.levels) || r.levels.some((x) => !(x in LEVELS))) err(r, 'levels は学習レベルの配列');
    if (r.url !== undefined && !URL_RE.test(r.url)) err(r, `url「${r.url}」が URL の形でない`);
    if (typeof r.bib_checked !== 'boolean') err(r, 'bib_checked（書誌を原典で確認したか）を true / false で書く');
    if (r.prerequisites !== undefined && !isStrArray(r.prerequisites)) err(r, 'prerequisites は概念 id の配列');
  }
  for (const r of references) for (const p of r.prerequisites ?? []) if (!conceptById.has(p)) err(r, `前提概念「${p}」が存在しない`);

  const datasetIds = new Set();
  for (const d of datasets) {
    register(d, 'dataset');
    datasetIds.add(d.id);
    if (!isStr(d.title)) err(d, 'title がない');
    if (!URL_RE.test(d.url ?? '')) err(d, 'url がない、または URL の形でない');
    if (!isStr(d.license)) err(d, 'license（利用条件）がない');
    if (!isStr(d.ethics)) err(d, 'ethics（同意・利用契約などの倫理条件）がない');
    if (!DATE.test(d.terms_checked_on ?? '')) err(d, 'terms_checked_on（規約の確認日 YYYY-MM-DD）がない');
  }

  const simIds = new Set();
  for (const s of sims) {
    register(s, 'sim');
    simIds.add(s.id);
    if (!isStr(s.title)) err(s, 'title がない');
    if (!SIM_STATUS.includes(s.status)) err(s, `status は ${SIM_STATUS.join(' / ')} のどれか`);
    if (s.model !== undefined && !(s.model in SIM_MODELS)) err(s, `model は ${Object.keys(SIM_MODELS).join(' / ')} のどれか`);
    if (s.status === 'available' && !simDocs.some((d) => d.id === s.id)) err(s, `公開する（available）シミュレーションには content/sims/ の解説が必要`);
  }

  // ---- シミュレーションの解説 ----
  const lectureIdSet = new Set(lectures.map((l) => l.id));
  for (const d of simDocs) {
    const reg = sims.find((s) => s.id === d.id);
    if (!reg) {
      err(d, `シミュレーション id「${d.id}」が sims.yaml にない`);
      continue;
    }
    if (d._fileName !== `${d.id.replace(/^sim\./, '')}.md`) err(d, `ファイル名は ${d.id.replace(/^sim\./, '')}.md にする`);
    if (!isStr(d.title)) err(d, 'title がない');
    if (!(d.level in LEVELS)) err(d, `level は ${Object.keys(LEVELS).join(' / ')} のどれか`);
    if (!isStr(d.summary)) err(d, 'summary（概要）がない');
    for (const l of d.lectures ?? []) if (!lectureIdSet.has(l)) err(d, `関連講義「${l}」が存在しない`);
    const check = SIM_MODELS[reg.model];
    const checkParams = (params, where) => {
      if (!check) return;
      const v = check(params ?? {});
      if (!v.ok) err(d, `${where} の条件が不正：${v.errors.join(' / ')}`);
    };
    for (const [i, pr] of (d.presets ?? []).entries()) {
      if (!isStr(pr.label)) err(d, `presets[${i}].label がない`);
      checkParams(pr.params, `presets[${i}]`);
    }
    const expIds = new Set();
    for (const [i, ex] of (d.experiments ?? []).entries()) {
      const where = `experiments[${i}]`;
      if (!isStr(ex.id) || expIds.has(ex.id)) err(d, `${where}.id がないか重複している`);
      expIds.add(ex.id);
      for (const k of ['title', 'goal', 'procedure']) if (!isStr(ex[k])) err(d, `${where}.${k} がない`);
      if (!Array.isArray(ex.questions) || ex.questions.length === 0) err(d, `${where}.questions（考察課題）がない`);
      for (const q of ex.questions ?? []) if (!isStr(q?.q) || !isStr(q?.a)) err(d, `${where} の考察課題に q（問い）と a（解答例）がそろっていない`);
      checkParams(ex.preset, where);
    }
    checkBlocks(d, err);
    checkVerification(d, err, { root, refIds, requireAuthoring: true });
  }

  // ---- 講義 ----
  const lectureIds = new Set(lectures.map((l) => l.id));
  const problemIds = new Set(problems.map((p) => p.id));
  for (const l of lectures) {
    register(l, 'lecture');
    if (!isStr(l.id)) continue;
    const chapterId = chapterOfLecture(l.id);
    const chapter = chapterById.get(chapterId);
    if (!chapter) err(l, `講義 id「${l.id}」の章「${chapterId}」が field.yaml にない`);
    if (l.field !== l._fieldDir) err(l, `field「${l.field}」がフォルダ「${l._fieldDir}」と一致しない`);
    if (prefixOf(l.id) !== l._fieldDir) err(l, `講義 id は「${l._fieldDir}.」で始める`);
    if (chapter) {
      const want = `ch${String(chapter.number).padStart(2, '0')}-`;
      if (!l._chapterDir.startsWith(want)) err(l, `章「${chapterId}」の講義は「${want}…」フォルダに置く（今は ${l._chapterDir}）`);
    }
    const nn = l.id.slice(-2);
    if (!l._fileName.startsWith(`${nn}-`)) err(l, `ファイル名は id の末尾と同じ「${nn}-」で始める`);
    if (!isStr(l.title)) err(l, 'title がない');
    if (!(l.level in LEVELS)) err(l, `level は ${Object.keys(LEVELS).join(' / ')} のどれか`);
    if (!isStrArray(l.objectives) || l.objectives.length === 0) err(l, 'objectives（学習目標）を 1 つ以上書く');
    if (!Number.isInteger(l.estimated_minutes) || l.estimated_minutes <= 0) err(l, 'estimated_minutes（所要時間・分）を正の整数で書く');
    for (const key of ['prerequisites', 'teaches']) {
      if (l[key] !== undefined && !isStrArray(l[key])) err(l, `${key} は概念 id の配列`);
      for (const c of l[key] ?? []) if (!conceptById.has(c)) err(l, `${key} の概念「${c}」が存在しない`);
    }
    for (const r of l.references ?? []) {
      if (!refIds.has(r?.ref)) err(l, `references の文献「${r?.ref}」が存在しない`);
    }
    for (const p of l.problems ?? []) if (!problemIds.has(p)) err(l, `problems の問題「${p}」が存在しない`);
    for (const s of l.simulations ?? []) if (!simIds.has(s)) err(l, `simulations の「${s}」が存在しない`);
    for (const p of l.papers ?? []) {
      if (!ID_PATTERNS.doi.test(p?.doi ?? '')) err(l, `papers の DOI「${p?.doi}」が DOI の形でない`);
      if (!isStr(p?.citation)) err(l, `papers の DOI「${p?.doi}」に citation（書誌）がない`);
    }
    if (l.resume !== undefined && !isStr(l.resume)) err(l, 'resume（レジュメ）は Markdown の文字列');
    checkBlocks(l, err);
    checkVerification(l, err, { root, refIds, requireAuthoring: true });
  }

  // ---- 問題 ----
  for (const p of problems) {
    register(p, 'problem');
    if (!isStr(p.id)) continue;
    const chapterId = chapterOfProblem(p.id);
    if (!chapterById.has(chapterId)) err(p, `問題 id「${p.id}」の章「${chapterId}」が存在しない`);
    if (p._fileName !== `p${p.id.slice(-4)}.yaml`) err(p, `ファイル名は p${p.id.slice(-4)}.yaml にする`);
    if (!PROBLEM_TYPES.includes(p.type)) err(p, `type は ${PROBLEM_TYPES.join(' / ')} のどれか`);
    if (!Number.isInteger(p.difficulty) || p.difficulty < 1 || p.difficulty > 5) err(p, 'difficulty は 1〜5 の整数');
    if (!(p.level in LEVELS)) err(p, `level は ${Object.keys(LEVELS).join(' / ')} のどれか`);
    if (!isStrArray(p.concepts) || p.concepts.length === 0) err(p, 'concepts を 1 つ以上書く');
    for (const c of p.concepts ?? []) if (!conceptById.has(c)) err(p, `概念「${c}」が存在しない`);
    if (!isStr(p.statement)) err(p, 'statement（問題文）がない');
    if (!isStr(p.solution)) err(p, 'solution（解説）がない');
    checkAnswer(p, err);
    if (p.hints !== undefined && !isStrArray(p.hints)) err(p, 'hints（段階的なヒント）は文字列の配列');
    for (const lid of p.lectures ?? []) if (!lectureIds.has(lid)) err(p, `関連講義「${lid}」が存在しない`);
    checkVerification(p, err, { root, refIds, requireAuthoring: true });
  }

  return errors;
}

/** 解答の形式と、受理例・拒否例が採点器で期待どおりに判定されること（設計書 6 章の検証手順 2〜3）。 */
function checkAnswer(p, err) {
  const a = p.answer;
  if (!a || typeof a !== 'object') return err(p, 'answer がない');
  const parts = a.parts ?? [a];
  if (a.parts && (!Array.isArray(a.parts) || a.parts.length === 0)) return err(p, 'answer.parts は 1 つ以上の解答欄の配列');
  parts.forEach((spec, i) => {
    const where = a.parts ? `answer.parts[${i}]` : 'answer';
    if (a.parts && !isStr(spec.label)) err(p, `${where}.label（解答欄の見出し）がない`);
    if (!ANSWER_KINDS.includes(spec.kind)) return err(p, `${where}.kind は ${ANSWER_KINDS.join(' / ')} のどれか`);
    if (spec.kind === 'numeric') {
      if (typeof spec.value !== 'number') err(p, `${where}.value（数値の正解）がない`);
      if (!(spec.tolerance > 0) && !(spec.rel_tolerance > 0)) err(p, `${where} に tolerance（絶対誤差）か rel_tolerance（相対誤差）を正の数で書く`);
    }
    if (spec.kind === 'expression') {
      if (!isStr(spec.expr)) err(p, `${where}.expr（正解の式）がない`);
      const vars = spec.variables;
      if (!vars || typeof vars !== 'object' || Object.keys(vars).length === 0) err(p, `${where}.variables（変数と代入範囲）がない`);
      for (const [name, range] of Object.entries(vars ?? {})) {
        if (isReservedName(name)) err(p, `${where} の変数名「${name}」は定数・関数名と衝突する`);
        if (!Array.isArray(range) || range.length !== 2 || !(range[0] < range[1])) err(p, `${where} の変数「${name}」の範囲は [下限, 上限]`);
      }
    }
    if (spec.kind === 'choice') {
      if (!isStrArray(spec.options) || spec.options.length < 2) err(p, `${where}.options（選択肢）を 2 つ以上書く`);
      if (!Number.isInteger(spec.correct) || spec.correct < 0 || spec.correct >= (spec.options?.length ?? 0)) err(p, `${where}.correct は選択肢の番号（0 から）`);
    }
    if (spec.kind === 'self-graded') {
      if (!isStrArray(p.rubric) || p.rubric.length === 0) err(p, '自己採点の問題には rubric（採点基準）が必要');
      return;
    }
    // 受理例・拒否例を実際に採点して確かめる
    if (!isStrArray(spec.accept ?? []) || !isStrArray(spec.reject ?? [])) return err(p, `${where}.accept / reject は文字列の配列`);
    if (spec.kind !== 'choice' && ((spec.accept ?? []).length === 0 || (spec.reject ?? []).length === 0)) {
      err(p, `${where} に accept（正解にすべき書き方）と reject（誤答にすべき典型例）を 1 つ以上ずつ書く`);
    }
    const seed = `${p.id}#${i}`;
    try {
      if (spec.kind === 'expression') {
        const self = gradePart(spec.expr, spec, seed);
        if (self.status !== 'correct') err(p, `${where}: 正解の式そのものが正解と判定されない`);
      }
      for (const x of spec.accept ?? []) {
        const r = gradePart(x, spec, seed);
        if (r.status !== 'correct') err(p, `${where}: 受理例「${x}」が正解と判定されない（${r.status}${r.message ? '：' + r.message : ''}）`);
      }
      for (const x of spec.reject ?? []) {
        const r = gradePart(x, spec, seed);
        if (r.status !== 'incorrect') err(p, `${where}: 拒否例「${x}」が誤答と判定されない（${r.status}${r.message ? '：' + r.message : ''}）`);
      }
    } catch (e) {
      err(p, `${where}: ${e.message}`);
    }
  });
  if (['derivation', 'design'].includes(p.type) && parts.some((x) => x.kind === 'self-graded') && !isStrArray(p.rubric)) {
    err(p, '導出・設計の自己採点問題には rubric が必要');
  }
}

/** 本文の ::: ブロック名が固定ブロックのどれかであること。 */
function checkBlocks(lecture, err) {
  const lines = (lecture.body ?? '').split('\n');
  let inCode = false;
  let depth = 0;
  lines.forEach((line, i) => {
    if (/^\s*```/.test(line)) inCode = !inCode;
    if (inCode) return;
    const open = line.match(/^:::([a-z-]+)(\[.*\])?\s*$/);
    if (open) {
      depth++;
      if (!(open[1] in BLOCK_KINDS)) err(lecture, `${i + 1} 行目: ブロック「${open[1]}」は使えない（使えるもの: ${Object.keys(BLOCK_KINDS).join(', ')}）`);
    } else if (/^:::\s*$/.test(line)) {
      depth--;
      if (depth < 0) err(lecture, `${i + 1} 行目: 対応する開始のない「:::」`);
    }
  });
  if (depth > 0) err(lecture, '閉じていない ::: ブロックがある');
}

/** 検証レベルの規則（設計書 6 章）。 */
function checkVerification(item, err, { root, refIds, requireAuthoring }) {
  if (requireAuthoring && !['human', 'ai-assisted'].includes(item.authoring?.by)) {
    err(item, 'authoring.by は human / ai-assisted のどちらか');
  }
  const v = item.verification;
  if (!v || !(v.level in VERIFICATION_LEVELS)) {
    err(item, 'verification.level（L0〜L3）がない');
    return;
  }
  const level = VERIFICATION_LEVELS[v.level];
  const checks = v.checks ?? [];
  if (!isStrArray(checks) && checks.length > 0) err(item, 'verification.checks は文字列の配列');
  for (const c of checks) {
    const m = String(c).match(/^(checks\/[\w/.-]+\.py)::(test_\w+)$/);
    if (!m) {
      err(item, `検算「${c}」は「checks/…/test_x.py::test_name」の形で書く`);
      continue;
    }
    if (root) {
      const file = path.join(root, m[1]);
      if (!fs.existsSync(file)) err(item, `検算ファイル「${m[1]}」が存在しない`);
      else if (!new RegExp(`^def ${m[2]}\\(`, 'm').test(fs.readFileSync(file, 'utf8'))) {
        err(item, `検算「${m[2]}」が ${m[1]} に存在しない`);
      }
    }
  }
  if (level >= 1) {
    if (checks.length === 0) err(item, `${v.level} には自動検算（verification.checks）が 1 つ以上必要`);
    if (!DATE.test(v.checked_on ?? '')) err(item, `${v.level} には checked_on（YYYY-MM-DD）が必要`);
    if (item.authoring?.by === 'ai-assisted' && !isStr(v.reviewed_by)) {
      err(item, `AI の補助で書いた教材を ${v.level} にするには、人が読んだ記録（verification.reviewed_by）が必要`);
    }
  }
  if (level >= 2) {
    const sources = v.sources ?? [];
    if (sources.length === 0) err(item, `${v.level} には照合した出典（verification.sources）が必要`);
    for (const s of sources) {
      if (!refIds.has(s?.ref)) err(item, `照合先の文献「${s?.ref}」が存在しない`);
      if (!isStr(s?.loc)) err(item, `照合先「${s?.ref}」の該当箇所（loc）がない`);
    }
  }
  if (level >= 3 && !(isStr(v.expert_review?.by) && DATE.test(v.expert_review?.date ?? ''))) {
    err(item, 'L3 には expert_review（by と date）が必要');
  }
}

/** 有向グラフ（id → 前提の配列）の循環を 1 つ見つける。なければ null。 */
export function findCycle(entries) {
  const graph = new Map(entries);
  const state = new Map(); // 1: 訪問中, 2: 完了
  const stack = [];
  const visit = (id) => {
    if (state.get(id) === 2) return null;
    if (state.get(id) === 1) return [...stack.slice(stack.indexOf(id)), id];
    state.set(id, 1);
    stack.push(id);
    for (const next of graph.get(id) ?? []) {
      if (!graph.has(next)) continue;
      const found = visit(next);
      if (found) return found;
    }
    stack.pop();
    state.set(id, 2);
    return null;
  };
  for (const [id] of entries) {
    const found = visit(id);
    if (found) return found;
  }
  return null;
}
