// 빌드된 app/index.html 의 search()/clarify() 를 그대로 꺼내 정답 라벨(data/private/gold.json, 비공개)로 채점한다.
// 실행: python3 build.py && node tests/search.test.js
// top-1   : 정답이 있는 질문에서 1등 카드가 정답 중 하나
// top-3   : 정답이 3등 안에 있음
// 엉뚱한 연결: 맞는 경로가 없는 질문(빈 정답)에 그래도 카드를 내밀었음 (되묻기 칩은 카드가 아니라 제외)
// (점수 10 미만 카드는 '가장 가까운 걸 골랐어요'라고 표시되므로 단정한 연결과 나눠 셈)
// 연결 없음 : 정답이 있는데 빠른 답변이 아무것도 못 찾음 (AI가 켜져 있으면 AI로 넘어감)
const fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'app/index.html'), 'utf8');
const grab = name => { const i = html.indexOf(`function ${name}(`); if (i < 0) return ''; let d = 0, j = html.indexOf('{', i);
  for (; j < html.length; j++) { if (html[j] === '{') d++; else if (html[j] === '}' && --d === 0) break } return html.slice(i, j + 1) };
const kbm = html.match(/const KB=(\[.*?\]);\n/s);
const KB = JSON.parse(kbm[1]);
const norm = s => String(s).toLowerCase().replace(/[\s\p{P}\p{S}]/gu, '');
const byId = id => KB.find(k => k.id === id);
const cmx = html.match(/const CLAR=.*?;\n/s);
const env = new Function('KB', 'norm', 'byId', `${cmx ? cmx[0] : ''}${grab('search')}\n${grab('clarify')}\nreturn {search, clarify: typeof clarify==='function'?clarify:null}`);
const { search, clarify } = env(KB, norm, byId);
const assert = require('assert');
assert.ok(typeof search === 'function' && typeof clarify === 'function' && cmx, 'search/clarify/CLAR 를 빌드 파일에서 꺼내지 못함');
assert.equal(clarify('졸업', [], false).ids.length, 3, '한 단어 "졸업"은 되묻기');
assert.ok(clarify('셔틀이요', [], true), '"셔틀이요"도 되묻기');
assert.equal(clarify('졸업요건 어디서 봐요', search('졸업요건 어디서 봐요'), false), null, '보통 질문은 되묻지 않음');
assert.ok(clarify('exam', [], true), '영어 한 단어도 되묻기');

// 에타 질문 원문은 공개하지 않아 저장소에 없어요(data/private/). 없으면 기본 검사만 하고 끝내요.
const priv = path.join(root, 'data/private');
if (!fs.existsSync(path.join(priv, 'gold.json'))) { console.log('기본 검사 통과 · 에타 질문 재현은 원문(data/private/)이 있을 때만 실행돼요'); process.exit(0); }
const gold = JSON.parse(fs.readFileSync(path.join(priv, 'gold.json'), 'utf8'));
const posts = JSON.parse(fs.readFileSync(path.join(priv, 'summary.json'), 'utf8')).posts;
let top1 = 0, top3 = 0, labeled = 0, empty = 0, wrong = 0, nolink = 0, asked = 0, sure = 0; const misses = [];
for (const g of gold.items) {
  const p = posts[g.i], q = `${p.title} ${p.body}`;
  const r = search(q); const c = clarify ? clarify(q, r, false) : null;
  const ids = c ? [] : r.slice(0, 3).map(x => x.k.id);
  if (c) asked++;
  if (!g.ids.length) { empty++; if (ids.length) { wrong++; if (r[0].s >= 10) sure++ } continue }
  labeled++;
  // 되묻기 칩에 정답이 있으면 한 번 더 눌러 도착하므로 top-3로만 셈
  const chipIds = c ? c.ids : [];
  if (ids[0] && g.ids.includes(ids[0])) top1++; else misses.push(`${g.i} ${g.q} → ${ids[0] || (c ? '되묻기[' + chipIds.join(',') + ']' : '없음')} (정답 ${g.ids.join('|')})`);
  if (ids.some(id => g.ids.includes(id)) || chipIds.some(id => g.ids.includes(id))) top3++;
  if (!ids.length && !c) nolink++;
}
const pct = (a, b) => (100 * a / b).toFixed(1);
const res = { top1: +pct(top1, labeled), top3: +pct(top3, labeled), wrong: +pct(wrong, empty), nolink: +pct(nolink, labeled) };
console.log(`정답 있음 ${labeled}건 · 경로 없음 ${empty}건 · 되묻기 ${asked}건${gold.reviewed_by_human ? '' : ' · (정답 라벨은 AI 초안, 사람 검토 전)'}`);
console.log(`top-1 ${res.top1}% (${top1}/${labeled}) · top-3 ${res.top3}% (${top3}/${labeled}) · 엉뚱한 연결 ${res.wrong}% (${wrong}/${empty}) (그중 "가장 가까운 걸 골랐어요" 표시 없이 단정한 것 ${sure}건) · 연결 없음 ${res.nolink}% (${nolink}/${labeled})`);
if (process.argv.includes('-v')) console.log(misses.join('\n'));

// 영어 질문
const EN = { 'where do I check my graduation requirements': 'grad-sim', 'how to get toeic refund': 'toeic', 'shuttle bus timetable': 'shuttle-j', 'what is my school email': 'email', 'winter session courses': 'seasonal', 'excused absence because of funeral': 'absence', 'professor email address': 'prof', 'library database for papers': 'library', 'cafeteria menu today': 'cafeteria', 'how many credits can I take': 'credit-limit', 'I lost my wallet': 'lost', 'double major application': 'double-major' };
let en = 0; const enBad = [];
for (const [q, id] of Object.entries(EN)) { const r = search(q); if (r[0] && r[0].k.id === id) en++; else enBad.push(`${q} → ${r[0] ? r[0].k.id : '없음'}`) }
console.log(`영어 top-1 ${en}/${Object.keys(EN).length}${enBad.length ? ' · ' + enBad.join(', ') : ''}`);

// 기준선: 이보다 2%p 넘게 떨어지면 실패
const basePath = path.join(root, 'tests/baseline.json');
if (process.argv.includes('--set-baseline')) { fs.writeFileSync(basePath, JSON.stringify(res, null, 1) + '\n'); console.log('기준선 저장'); process.exit(0) }
const base = fs.existsSync(basePath) ? JSON.parse(fs.readFileSync(basePath, 'utf8')) : null;
let fail = enBad.length > 0;
if (base) {
  if (res.top1 < base.top1 - 2) { console.log(`실패: top-1 ${res.top1} < 기준 ${base.top1} - 2`); fail = true }
  if (res.top3 < base.top3 - 2) { console.log(`실패: top-3 ${res.top3} < 기준 ${base.top3} - 2`); fail = true }
  if (res.wrong > base.wrong + 2) { console.log(`실패: 엉뚱한 연결 ${res.wrong} > 기준 ${base.wrong} + 2`); fail = true }
}
process.exit(fail ? 1 : 0);
