// 演習画面の動き：出題 → 解答 → 採点 → 解説 → 記録 → 次の問題。
import { gradeProblem, previewTex, partsOf } from '../lib/grader.mjs';
import { dueReviews, wrongProblems } from '../lib/review.mjs';
import { getAttempts, recordAttempt, rateLastAttempt, onAttemptsChange } from './attempts.js';

const dataEl = document.getElementById('practice-data');
const { problems, types } = JSON.parse(dataEl.textContent);
const byId = new Map(problems.map((p) => [p.id, p]));
const ids = problems.map((p) => p.id);
const setup = document.getElementById('setup');
const session = document.getElementById('session');
const card = document.getElementById('card');
const head = document.getElementById('session-head');
const base = document.body.dataset.base || '';

// 式の確認表示に使う KaTeX は大きいので、式の欄に初めて入力したときに読み込む
let katexPromise = null;
const loadKatex = () => (katexPromise ??= import('katex').then((m) => m.default));

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const shuffle = (a) => {
  const x = [...a];
  for (let i = x.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [x[i], x[j]] = [x[j], x[i]];
  }
  return x;
};

function updateCounts() {
  const attempts = getAttempts();
  const due = document.getElementById('due-count');
  const wrong = document.getElementById('wrong-count');
  if (due) due.textContent = String(dueReviews(attempts, ids).length);
  if (wrong) wrong.textContent = String(wrongProblems(attempts, ids).length);
}

function showRows() {
  const mode = new FormData(setup).get('mode');
  setup.querySelectorAll('[data-for]').forEach((el) => { el.hidden = el.dataset.for !== mode; });
}

function buildQueue(form) {
  const mode = form.get('mode');
  const type = form.get('type');
  const count = Number(form.get('count'));
  const attempts = getAttempts();
  let list;
  if (mode === 'chapter') list = problems.filter((p) => p.chapter === form.get('chapter'));
  else if (mode === 'lecture') list = problems.filter((p) => p.lectures.some((l) => l.id === form.get('lecture')));
  else if (mode === 'difficulty') list = problems.filter((p) => p.difficulty === Number(form.get('difficulty')));
  else if (mode === 'review') list = dueReviews(attempts, ids).map((d) => byId.get(d.problem_id));
  else if (mode === 'wrong') list = wrongProblems(attempts, ids).map((id) => byId.get(id));
  else list = shuffle(problems);
  if (type) list = list.filter((p) => p.type === type);
  // 単元別・講義別・難易度別はやさしい順、それ以外は決めた順（復習は期限の古い順）
  if (['chapter', 'lecture', 'difficulty'].includes(mode)) list = [...list].sort((a, b) => a.difficulty - b.difficulty || a.id.localeCompare(b.id));
  return list.slice(0, count);
}

let queue = [];
let index = 0;
let results = [];

setup?.addEventListener('change', showRows);
setup?.addEventListener('submit', (e) => {
  e.preventDefault();
  queue = buildQueue(new FormData(setup));
  const msg = document.getElementById('setup-msg');
  if (!queue.length) {
    msg.textContent = '条件に合う問題がない。';
    return;
  }
  msg.textContent = '';
  index = 0;
  results = [];
  session.hidden = false;
  render();
  session.scrollIntoView({ behavior: 'smooth' });
});

function inputHtml(part, i) {
  const label = part.labelHtml ? `<label for="in-${i}">${part.labelHtml}</label>` : '';
  if (part.kind === 'numeric') {
    return `<div class="answer-part">${label}<div class="answer-row"><input type="text" id="in-${i}" inputmode="decimal" autocomplete="off" placeholder="数値（例 -89.1、4.4e-5）" />${part.unit ? `<span class="unit">${esc(part.unit)}</span>` : ''}</div><div class="part-result" id="res-${i}"></div></div>`;
  }
  if (part.kind === 'expression') {
    const vars = Object.keys(part.variables).map((v) => `<code>${esc(v)}</code>`).join(' ');
    return `<div class="answer-part">${label}<input type="text" id="in-${i}" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="式（例 R*T/(z*F)*ln(c_out/c_in)）" />
      <div class="preview" id="pv-${i}" aria-label="入力した式の表示"></div>
      <div class="vars">使える変数：${vars}　関数：exp, ln (log), sqrt など。割り算は括弧で明示する。</div>
      <div class="part-result" id="res-${i}"></div></div>`;
  }
  if (part.kind === 'choice') {
    return `<div class="answer-part">${label}${part.options.map((o, k) => `<label><input type="radio" name="in-${i}" value="${k}" /> ${esc(o)}</label>`).join('')}<div class="part-result" id="res-${i}"></div></div>`;
  }
  return `<div class="answer-part">${label}<textarea id="in-${i}" rows="5" style="width:100%;font:inherit;padding:.5rem;border:1px solid var(--line);border-radius:6px;background:var(--surface);color:var(--ink)" placeholder="導出をここに書いてもよい（採点はしない。紙に書いてもよい）"></textarea></div>`;
}

function valueOf(part, i) {
  if (part.kind === 'choice') return card.querySelector(`input[name="in-${i}"]:checked`)?.value ?? '';
  return card.querySelector(`#in-${i}`)?.value ?? '';
}

function render() {
  const p = queue[index];
  const parts = partsOf(p.answer);
  const selfOnly = parts.every((x) => x.kind === 'self-graded');
  const shownAt = Date.now();
  let hintLevel = 0;
  let done = false;
  head.innerHTML = `<span>${index + 1} / ${queue.length} 問</span><span class="badge badge-level">${esc(types[p.type])}</span><span>難易度 ${p.difficulty}/5</span><span>${esc(p.chapterLabel)}</span>${p.verification === 'L0' ? '<span class="badge badge-L0">L0 下書き</span>' : `<span class="badge badge-${p.verification}">${p.verification}</span>`}`;
  card.innerHTML = `
    <div class="statement">${p.statementHtml}</div>
    <div id="hints"></div>
    <form id="answer-form" novalidate>
      ${parts.map(inputHtml).join('')}
      <div class="actions">
        ${selfOnly ? '<button type="submit" class="primary">模範解答を見て自己採点する</button>' : '<button type="submit" class="primary">解答する</button>'}
        ${p.hintsHtml.length ? `<button type="button" id="hint-btn">ヒント（${p.hintsHtml.length} 段階）</button>` : ''}
        <button type="button" id="skip-btn">とばす</button>
      </div>
    </form>
    <div id="feedback"></div>`;

  parts.forEach((part, i) => {
    if (part.kind !== 'expression') return;
    const input = card.querySelector(`#in-${i}`);
    const pv = card.querySelector(`#pv-${i}`);
    input.addEventListener('input', () => {
      const tex = previewTex(input.value);
      if (!input.value.trim()) pv.textContent = '';
      else if (!tex) pv.innerHTML = '<span class="muted small">（式として読めないか、あいまいな書き方）</span>';
      else {
        pv.textContent = tex;
        loadKatex().then((katex) => {
          try { katex.render(tex, pv, { throwOnError: false }); } catch { pv.textContent = tex; }
        }).catch(() => {});
      }
    });
  });

  card.querySelector('#hint-btn')?.addEventListener('click', (e) => {
    if (hintLevel >= p.hintsHtml.length) return;
    card.querySelector('#hints').insertAdjacentHTML('beforeend', `<div class="hint"><strong>ヒント ${hintLevel + 1}</strong>　${p.hintsHtml[hintLevel]}</div>`);
    hintLevel++;
    if (hintLevel >= p.hintsHtml.length) e.currentTarget.disabled = true;
  });
  card.querySelector('#skip-btn').addEventListener('click', () => next(null));

  card.querySelector('#answer-form').addEventListener('submit', (e) => {
    e.preventDefault();
    if (done) return;
    const inputs = parts.map(valueOf);
    const fb = card.querySelector('#feedback');
    const graded = gradeProblem({ id: p.id, answer: p.answer }, inputs);
    graded.results.forEach((r, i) => {
      const el = card.querySelector(`#res-${i}`);
      if (!el) return;
      el.textContent = r.status === 'correct' ? '✓ 正解' : r.status === 'incorrect' ? '✗ 不正解' : r.status === 'invalid' ? r.message : '';
      el.style.color = r.status === 'correct' ? 'var(--v2)' : r.status === 'incorrect' ? 'var(--v0)' : 'var(--ink-3)';
    });
    if (graded.status === 'invalid') {
      fb.innerHTML = '<div class="result invalid">入力を確かめる（この解答は記録しない）。</div>';
      return;
    }
    done = true;
    card.querySelectorAll('#answer-form input, #answer-form button[type="submit"]').forEach((el) => { el.disabled = true; });
    const answer = Object.fromEntries(parts.map((_, i) => [i, inputs[i]]));
    const time_ms = Date.now() - shownAt;

    if (graded.status === 'self') {
      fb.innerHTML = `<div class="solution"><h3 class="section-title">模範解答</h3>${p.solutionHtml}
        <h3 class="section-title">採点基準（満たしたものに印を付ける）</h3>
        <div class="rubric">${p.rubricHtml.map((r, k) => `<label><input type="checkbox" value="${k}" /> <span>${r}</span></label>`).join('')}</div>
        <div class="actions"><button type="button" class="primary" id="self-save">自己採点を記録する</button></div></div>`;
      fb.querySelector('#self-save').addEventListener('click', (ev) => {
        const checked = fb.querySelectorAll('.rubric input:checked').length;
        const score = p.rubricHtml.length ? checked / p.rubricHtml.length : 0;
        recordAttempt({ problem_id: p.id, kind: 'self', score, hint_level: hintLevel, time_ms, answer });
        results.push(score >= 0.999);
        ev.currentTarget.disabled = true;
        fb.querySelectorAll('.rubric input').forEach((el) => { el.disabled = true; });
        fb.insertAdjacentHTML('beforeend', `<div class="result ${score >= 0.5 ? 'correct' : 'incorrect'}">採点基準 ${checked} / ${p.rubricHtml.length} を満たした。</div>${nextButtons()}`);
        bindNext(fb);
      });
      return;
    }

    const ok = graded.status === 'correct';
    const a = recordAttempt({ problem_id: p.id, kind: 'auto', correct: ok, hint_level: hintLevel, time_ms, answer });
    results.push(ok);
    fb.innerHTML = `<div class="result ${ok ? 'correct' : 'incorrect'}">${ok ? '正解' : '不正解。10 分後から「誤答の再出題」と復習に出る。'}</div>
      ${ok ? `<div class="actions small" id="rate"><span class="muted">手応え：</span><button type="button" data-rate="easy">簡単</button><button type="button" data-rate="good">普通</button><button type="button" data-rate="hard">難しい</button></div>` : ''}
      <div class="solution"><h3 class="section-title">解説</h3>${p.solutionHtml}
      ${p.lectures.length ? `<p class="small">関連講義：${p.lectures.map((l) => `<a href="${base}/lectures/${l.id}">${esc(l.title)}</a>`).join('、')}</p>` : ''}</div>
      ${nextButtons()}`;
    fb.querySelectorAll('[data-rate]').forEach((b) => b.addEventListener('click', () => {
      rateLastAttempt(a.id, b.dataset.rate);
      fb.querySelectorAll('[data-rate]').forEach((x) => { x.disabled = true; x.classList.toggle('primary', x === b); });
    }));
    bindNext(fb);
  });
}

function nextButtons() {
  return `<div class="actions"><button type="button" class="primary" data-next>${index + 1 < queue.length ? '次の問題' : '結果を見る'}</button></div>`;
}

function bindNext(root) {
  root.querySelector('[data-next]')?.addEventListener('click', () => next());
}

function next() {
  index++;
  if (index < queue.length) {
    render();
    session.scrollIntoView({ behavior: 'smooth' });
    return;
  }
  const correct = results.filter(Boolean).length;
  head.innerHTML = '';
  card.innerHTML = `<h2 style="margin-top:0">おつかれさま</h2><p>${results.length} 問に解答し、${correct} 問が正解（自己採点はすべての基準を満たしたものを正解として数えた）。</p>
    <p class="small muted">誤答した問題は 10 分後から、正解した問題は 1 日後から復習に出る。</p>
    <div class="actions"><a class="button primary" href="${base}/stats">学習記録を見る</a><button type="button" id="again">別の条件で解く</button></div>`;
  card.querySelector('#again').addEventListener('click', () => { session.hidden = true; setup.scrollIntoView({ behavior: 'smooth' }); });
  updateCounts();
}

// ?mode=review や ?lecture=mn.membrane.01 で直接始める
if (setup) {
  const params = new URLSearchParams(location.search);
  const mode = params.get('mode') ?? (params.get('lecture') ? 'lecture' : params.get('chapter') ? 'chapter' : null);
  if (mode) {
    const radio = setup.querySelector(`input[name="mode"][value="${CSS.escape(mode)}"]`);
    if (radio) radio.checked = true;
    for (const key of ['lecture', 'chapter']) {
      const v = params.get(key);
      const sel = setup.querySelector(`select[name="${key}"]`);
      if (v && sel && [...sel.options].some((o) => o.value === v)) sel.value = v;
    }
  }
  showRows();
  updateCounts();
  onAttemptsChange(updateCounts);
  if (params.get('start') === '1') setup.requestSubmit();
}
