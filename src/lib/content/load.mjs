// 教材の正本（content/ 以下の Markdown / YAML）を読み込む。
// Astro のページと CI の検証スクリプト（scripts/validate-content.mjs）が同じ関数を使う。

import fs from 'node:fs';
import path from 'node:path';
import { load as yamlLoad, CORE_SCHEMA } from 'js-yaml';

/** YAML を読む。重複キーや型の曖昧さを避けるため JSON 互換スキーマで読む。 */
function readYaml(file) {
  const text = fs.readFileSync(file, 'utf8');
  try {
    return yamlLoad(text, { schema: CORE_SCHEMA, filename: file });
  } catch (e) {
    throw new ContentLoadError(`${file}: YAML の構文エラー: ${e.message}`);
  }
}

export class ContentLoadError extends Error {}

/** Markdown の先頭情報（--- で囲まれた YAML）と本文を分ける。 */
export function splitFrontmatter(text, file = '') {
  const m = text.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/);
  if (!m) throw new ContentLoadError(`${file}: 先頭情報（--- で囲まれた YAML）がない`);
  let data;
  try {
    data = yamlLoad(m[1], { schema: CORE_SCHEMA, filename: file }) ?? {};
  } catch (e) {
    throw new ContentLoadError(`${file}: 先頭情報の YAML 構文エラー: ${e.message}`);
  }
  return { data, body: m[2] };
}

function listDir(dir) {
  return fs.existsSync(dir) ? fs.readdirSync(dir, { withFileTypes: true }) : [];
}

function walk(dir, pred, out = []) {
  for (const ent of listDir(dir)) {
    const p = path.join(dir, ent.name);
    if (ent.isDirectory()) walk(p, pred, out);
    else if (pred(p)) out.push(p);
  }
  return out.sort();
}

/** YAML ファイル（項目の配列）を読み、各項目に出典ファイルを付ける。 */
function readList(file, rel) {
  const data = readYaml(file);
  if (data == null) return [];
  if (!Array.isArray(data)) throw new ContentLoadError(`${rel(file)}: 項目の配列（- で始まるリスト）である必要がある`);
  return data.map((item, i) => ({ ...item, _file: `${rel(file)}#${i + 1}` }));
}

/**
 * content/ 以下を読み込んで、種類ごとの配列を返す。
 * 形式・参照の検査はしない（validate.mjs が行う）。
 */
export function loadContent(root) {
  const contentDir = path.join(root, 'content');
  const rel = (p) => path.relative(root, p).split(path.sep).join('/');

  const fields = [];
  const concepts = [];
  const lectures = [];

  for (const ent of listDir(path.join(contentDir, 'fields'))) {
    if (!ent.isDirectory()) continue;
    const fdir = path.join(contentDir, 'fields', ent.name);
    const fieldFile = path.join(fdir, 'field.yaml');
    if (!fs.existsSync(fieldFile)) throw new ContentLoadError(`${rel(fdir)}: field.yaml がない`);
    const field = readYaml(fieldFile);
    fields.push({ ...field, _dir: ent.name, _file: rel(fieldFile) });

    const conceptFile = path.join(fdir, 'concepts.yaml');
    if (fs.existsSync(conceptFile)) concepts.push(...readList(conceptFile, rel));

    for (const ch of listDir(fdir)) {
      if (!ch.isDirectory()) continue;
      const chDir = path.join(fdir, ch.name);
      for (const f of listDir(chDir)) {
        if (!f.isFile() || !f.name.endsWith('.md')) continue;
        const file = path.join(chDir, f.name);
        const { data, body } = splitFrontmatter(fs.readFileSync(file, 'utf8'), rel(file));
        lectures.push({ ...data, body, _file: rel(file), _fieldDir: ent.name, _chapterDir: ch.name, _fileName: f.name });
      }
    }
  }

  const foundationFile = path.join(contentDir, 'foundations', 'concepts.yaml');
  if (fs.existsSync(foundationFile)) concepts.push(...readList(foundationFile, rel));

  const problems = walk(path.join(contentDir, 'problems'), (p) => p.endsWith('.yaml')).map((file) => ({
    ...readYaml(file),
    _file: rel(file),
    _fileName: path.basename(file),
  }));

  const references = walk(path.join(contentDir, 'references'), (p) => p.endsWith('.yaml')).flatMap((f) => readList(f, rel));
  const datasets = walk(path.join(contentDir, 'datasets'), (p) => p.endsWith('.yaml')).flatMap((f) => readList(f, rel));
  const simsFile = path.join(contentDir, 'sims.yaml');
  const sims = fs.existsSync(simsFile) ? readList(simsFile, rel) : [];
  // シミュレーション画面の解説（1 つのシミュレーション = 1 ファイル）
  const simDocs = walk(path.join(contentDir, 'sims'), (p) => p.endsWith('.md')).map((file) => {
    const { data, body } = splitFrontmatter(fs.readFileSync(file, 'utf8'), rel(file));
    return { ...data, body, _file: rel(file), _fileName: path.basename(file) };
  });

  return { fields, concepts, lectures, problems, references, datasets, sims, simDocs };
}
