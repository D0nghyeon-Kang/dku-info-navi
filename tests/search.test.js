// 실제 에브리타임 질문 112건과 영어 질문으로 검색 정확도를 확인한다.
// 사용: python3 build.py && node tests/search.test.js
const path = require('path');
const fs = require('fs');
const ROOT = path.join(__dirname, '..');
const KB = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/kb.json'), 'utf8'));
const posts = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/summary.json'), 'utf8')).posts;
const norm = s => String(s).toLowerCase().replace(/[\s\p{P}\p{S}]/gu, '');
// app/index.html 의 search() 와 같은 규칙
function search(q) {
  const n = norm(q); if (!n) return [];
  const toks = q.toLowerCase().split(/[\s,?.!]+/).filter(w => w.length >= 2);
  return KB.map(k => {
    let s = 0;
    for (const nw of new Set(k.kw.map(norm))) if (nw && n.includes(nw)) s += nw.length * 2;
    const hay = norm(k.t.ko + k.t.en);
    for (const w of toks) { const nw = norm(w); if (nw.length >= 2 && hay.includes(nw)) s += 2; }
    return { k, s };
  }).filter(x => x.s >= 4).sort((a, b) => b.s - a.s);
}
let hit = 0; const miss = [];
for (const p of posts) { const q = `${p.title} ${p.body}`; if (search(q).length) hit++; else miss.push(q); }
console.log(`에브리타임 질문 ${posts.length}건 중 ${hit}건 경로 연결 (${(hit / posts.length * 100).toFixed(1)}%)`);
miss.forEach(m => console.log('  미연결:', m.slice(0, 60)));
const EN = { 'where do I check my graduation requirements': 'grad-sim', 'how to get toeic refund': 'toeic', 'shuttle bus timetable': 'shuttle-j', 'what is my school email': 'email', 'winter session courses': 'seasonal', 'excused absence because of funeral': 'absence', 'professor email address': 'prof', 'library database for papers': 'library', 'cafeteria menu today': 'cafeteria', 'how many credits can I take': 'credit-limit', 'I lost my wallet': 'lost', 'double major application': 'double-major' };
let ok = 0;
for (const [q, want] of Object.entries(EN)) { const got = (search(q)[0] || {}).k?.id; if (got === want) ok++; else console.log('  영어 불일치:', q, '→', got, '(기대:', want + ')'); }
console.log(`영어 질문 ${Object.keys(EN).length}건 중 ${ok}건 정답`);
if (hit / posts.length < 0.9 || ok < Object.keys(EN).length) process.exit(1);
