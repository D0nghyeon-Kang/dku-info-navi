// 로컬에서 사이트와 AI를 함께 띄우는 개발 서버 (Vercel과 같은 /api/ask 동작)
// 사용: Windows  -> set "GEMINI_API_KEY=키값" && node dev.mjs
//       macOS/Linux -> GEMINI_API_KEY=키값 node dev.mjs
// 그다음 http://localhost:8000 을 열어요. 키 없이 실행하면 키워드 검색만 동작해요.
import http from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), 'site');
const PORT = Number(process.env.PORT || 8000);
// HOST=0.0.0.0 이면 같은 와이파이의 휴대폰에서도 열려요. 집 와이파이에서만 쓰고, 끝나면 꺼 주세요.
const HOST = process.env.HOST || '127.0.0.1';
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp',
  '.woff2': 'font/woff2', '.ico': 'image/x-icon', '.mp4': 'video/mp4' };
const { default: ask } = await import('./site/api/ask.js');

function wrap(res) {
  res.status = code => { res.statusCode = code; return res; };
  res.json = obj => { res.setHeader('content-type', 'application/json'); res.end(JSON.stringify(obj)); return res; };
  return res;
}

http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost');
  if (url.pathname === '/api/ask') {
    let raw = '';
    for await (const c of req) { raw += c; if (raw.length > 4000) break; }
    req.body = raw;
    return ask(req, wrap(res));
  }
  let p = path.normalize(path.join(ROOT, decodeURIComponent(url.pathname)));
  if (!p.startsWith(ROOT) || p.includes(`${path.sep}api${path.sep}`)) { res.statusCode = 404; return res.end('not found'); }
  try {
    if ((await stat(p)).isDirectory()) p = path.join(p, 'index.html');
    const data = await readFile(p);
    res.setHeader('content-type', TYPES[path.extname(p)] || 'application/octet-stream');
    res.end(data);
  } catch { res.statusCode = 404; res.end('not found'); }
}).listen(PORT, HOST, async () => {
  console.log(`단답 개발 서버: http://localhost:${PORT}  (AI ${process.env.GEMINI_API_KEY ? '켜짐' : '꺼짐: GEMINI_API_KEY 없음'})`);
  if (HOST === '0.0.0.0') {
    const { networkInterfaces } = await import('node:os');
    for (const list of Object.values(networkInterfaces())) for (const n of list || [])
      if (n.family === 'IPv4' && !n.internal) console.log(`휴대폰에서 열기: http://${n.address}:${PORT}`);
  }
});
