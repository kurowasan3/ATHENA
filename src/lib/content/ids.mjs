// ID 規約（Phase 0 設計書 4 章・6 章）。一度公開した ID は変更しない。

/** 8 分野の ID。並び順はロードマップの表示順。 */
export const FIELD_IDS = ['na', 'cn', 'mn', 'sp', 'ml', 'ec', 'mat', 'ne'];

/** 分野に属さない基礎概念の接頭辞。 */
export const FOUNDATION_PREFIXES = ['math', 'phys', 'chem', 'info', 'prog'];

/** 学習レベル（設計書 7 章）。 */
export const LEVELS = {
  ub: '学部基礎',
  ua: '学部専門',
  gr: '大学院',
  rs: '研究',
};

/** 検証レベル（設計書 6 章）。数値が大きいほど検証が進んでいる。 */
export const VERIFICATION_LEVELS = { L0: 0, L1: 1, L2: 2, L3: 3 };

/** 問題の 5 種類（設計書 2 章 C）。 */
export const PROBLEM_TYPES = ['knowledge', 'calculation', 'derivation', 'programming', 'design'];

/** 講義本文で使える固定ブロック（設計書 6 章）。 */
export const BLOCK_KINDS = {
  definition: '定義',
  derivation: '導出',
  example: '具体例',
  experiment: '実験例',
  implementation: '実装',
  established: '確立した知見',
  hypothesis: '仮説',
  'open-problem': '未解決問題',
  clinical: '臨床情報',
};

export const ID_PATTERNS = {
  field: /^[a-z]{2,4}$/,
  chapter: /^[a-z]{2,4}\.[a-z][a-z0-9-]*$/,
  lecture: /^[a-z]{2,4}\.[a-z][a-z0-9-]*\.\d{2}$/,
  concept: /^[a-z]{2,4}\.[a-z][a-z0-9-]*$/,
  problem: /^p\.[a-z]{2,4}\.[a-z][a-z0-9-]*\.\d{4}$/,
  reference: /^ref\.[a-z0-9-]+$/,
  dataset: /^ds\.[a-z0-9-]+$/,
  sim: /^sim\.[a-z0-9-]+$/,
  doi: /^10\.\d{4,9}\/\S+$/,
};

/** 講義 ID から章 ID を得る（`mn.hh.03` → `mn.hh`）。 */
export function chapterOfLecture(lectureId) {
  return lectureId.replace(/\.\d{2}$/, '');
}

/** 問題 ID から章 ID を得る（`p.mn.hh.0001` → `mn.hh`）。 */
export function chapterOfProblem(problemId) {
  return problemId.replace(/^p\./, '').replace(/\.\d{4}$/, '');
}

/** ID の先頭（分野または基礎の接頭辞）。 */
export function prefixOf(id) {
  return id.split('.')[0];
}
