#!/usr/bin/env node
// 公開ビルド（dist/）に、検証レベル L1 未満の講義ページ・シミュレーション画面が含まれていないことを確かめる。
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadContent } from '../src/lib/content/load.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dist = path.join(root, 'dist');
if (!fs.existsSync(dist)) {
  console.error('✗ dist/ がない。先に astro build を実行する');
  process.exit(1);
}

const { lectures, simDocs } = loadContent(root);
const leaked = [];
for (const l of lectures) {
  const page = path.join(dist, 'lectures', l.id, 'index.html');
  const isDraft = l.verification.level === 'L0';
  if (isDraft && fs.existsSync(page)) leaked.push(l.id);
}
for (const d of simDocs) {
  const page = path.join(dist, 'sim', d.id.replace(/^sim\./, ''), 'index.html');
  if (d.verification.level === 'L0' && fs.existsSync(page)) leaked.push(d.id);
}
const banner = fs.readFileSync(path.join(dist, 'index.html'), 'utf8').includes('下書き表示モード');

if (leaked.length || banner) {
  if (leaked.length) console.error(`✗ 公開ビルドに L0 の講義・シミュレーションが含まれている: ${leaked.join(', ')}`);
  if (banner) console.error('✗ 公開ビルドが下書き表示モードになっている（ATHENA_INCLUDE_DRAFTS を外す）');
  process.exit(1);
}
const published = lectures.filter((l) => l.verification.level !== 'L0').length;
console.log(`✓ 公開ビルドの確認に合格（公開中の講義 ${published} 項、L0 の講義・シミュレーションは含まれていない）`);
