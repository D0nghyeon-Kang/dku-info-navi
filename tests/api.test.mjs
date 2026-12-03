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
console.log('api 테스트 통과');
