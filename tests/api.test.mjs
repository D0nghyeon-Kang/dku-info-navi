// /api/ask 함수 테스트 (Gemini 응답은 가짜로 대체)
// 사용: node tests/api.test.mjs
import assert from 'node:assert/strict';

process.env.GEMINI_API_KEY = 'test-key';
let lastBody = null, lastHeaders = null, fake = '{"ids":["grad-sim","없는-id","grad-sim"],"reply":"웹정보시스템에서 확인할 수 있어요."}';
globalThis.fetch = async (url, init) => {
  lastBody = JSON.parse(init.body); lastHeaders = init.headers;
  return { ok: true, json: async () => ({ candidates: [{ content: { parts: [{ text: fake }] } }] }) };
};
const { default: handler, parse } = await import('../site/api/ask.js');

function call(method, body, ip = '1.1.1.1') {
  return new Promise(resolve => {
    const res = { headers: {}, setHeader(k, v) { this.headers[k] = v; }, status(c) { this.code = c; return this; },
      json(o) { resolve({ code: this.code, body: o }); return this; } };
    handler({ method, body, headers: { 'x-forwarded-for': ip } }, res);
  });
}

let r = await call('GET');
assert.equal(r.code, 200); assert.equal(r.body.ai, true);

r = await call('POST', JSON.stringify({ q: '졸업 학점 모자란지 보고 싶어', lang: 'ko' }));
assert.equal(r.code, 200);
assert.deepEqual(r.body.ids, ['grad-sim'], '목록에 없는 id는 빠지고 중복은 하나로');
assert.match(r.body.reply, /웹정보/);
assert.equal(lastHeaders['x-goog-api-key'], 'test-key', '키는 헤더로만');
assert.ok(lastBody.contents[0].parts[0].text.includes('grad-sim'), '프롬프트에 경로 목록 포함');
assert.ok(!JSON.stringify(r.body).includes('test-key'), '응답에 키 없음');

fake = 'not json at all';
r = await call('POST', { q: 'hello', lang: 'en' }, '2.2.2.2');
assert.deepEqual(r.body, { ids: [], reply: '' }, '이상한 응답은 빈 결과로');

r = await call('POST', { q: '   ' }, '3.3.3.3');
assert.equal(r.code, 400);
r = await call('PUT', {});
assert.equal(r.code, 405);

fake = '{"ids":[],"reply":"x"}';
let last;
for (let i = 0; i < 13; i++) last = await call('POST', { q: '질문' + i }, '9.9.9.9');
assert.equal(last.code, 429, '분당 12회 넘으면 제한');

assert.deepEqual(parse('```json\n{"ids":["dorm"],"reply":"ok"}\n```'), { ids: ['dorm'], reply: 'ok' });
fake = '{"ids":["grad-eng"],"reply":"3월 5일까지 웹정보시스템에서 신청하세요."}';
r = await call('POST', { q: '토익 언제까지' }, '4.4.4.4');
assert.deepEqual(r.body, { ids: ['grad-eng'], reply: '' }, '지식베이스에 없는 날짜를 말하면 답을 버림');
fake = '{"ids":["grad-eng"],"reply":"토플은 학교 코드 7118로 보내면 돼요."}';
r = await call('POST', { q: '토플' }, '5.5.5.5');
assert.match(r.body.reply, /7118/, '지식베이스에 있는 숫자는 통과');
fake = '{"ids":["grad-sim"],"reply":"https://evil.example 에서 확인하세요"}';
r = await call('POST', { q: '졸업' }, '6.6.6.6');
assert.equal(r.body.reply, '', '모르는 URL은 버림');
const p = lastBody.contents[0].parts[0].text;
assert.ok(/no exact official menu/.test(p), '확인 필요 경로 표시가 프롬프트에 들어감');
const { ground } = await import('../site/api/ask.js');
assert.equal(ground('토익 성적은 3월 5일까지 내세요', ['toeic']), '', 'URL 인코딩 숫자로 날짜가 새지 않음');
assert.equal(ground('3단계면 돼요. 3일 안에 내세요', ['grad-sim']), '', '단계 예외는 그 숫자 자리에만');
assert.equal(ground('https://evil.example 02-1234-5678 로 문의', []), '', '경로가 없을 때도 지어낸 연락처는 버림');
assert.equal(ground('통합콜센터 1899-3700에 물어보세요', []), '통합콜센터 1899-3700에 물어보세요');
// 막혔어요 기록: 허용된 값만, 응답은 204
function call204(body, ip) { return new Promise(resolve => { const res = { headers: {}, setHeader() {}, status(c) { this.code = c; return this; }, json(o) { resolve({ code: this.code, body: o }); return this; }, end() { resolve({ code: this.code }); } }; handler({ method: 'POST', body, headers: { 'x-forwarded-for': ip } }, res); }); }
const logs = []; const ol = console.log; console.log = (...a) => logs.push(a.join(' '));
r = await call204({ stuck: { r: 'grad-sim', s: 2, w: 'menu' } }, '7.7.7.7');
console.log = ol;
assert.equal(r.code, 204); assert.ok(logs.some(l => l.startsWith('STUCK {"r":"grad-sim","s":2,"w":"menu"}')));
r = await call204({ stuck: { r: 'grad-sim', s: 2, w: '<script>' } }, '7.7.7.8');
assert.equal(r.code, 400, '모르는 이유 값은 거부');
console.log('api 테스트 통과');
