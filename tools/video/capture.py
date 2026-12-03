# 앱을 모바일(360x800@2x)로 띄워 장면별 프레임(15fps)을 찍어요. 결과: cap/<scene>/NNNN.jpg + timeline.json
import asyncio, json, os, math
from playwright.async_api import async_playwright
B = 'http://localhost:8126/app/'; FPS = 15; ROOT = '/home/claude/video/cap'

def ease(x): return 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, x)))

class Rec:
    def __init__(s, pg, name):
        s.pg = pg; s.n = 0; s.dir = f'{ROOT}/{name}'; os.makedirs(s.dir, exist_ok=True)
    async def shot(s, k=1):
        p = f'{s.dir}/{s.n:04d}.jpg'
        await s.pg.screenshot(path=p, type='jpeg', quality=92)
        for i in range(1, k):
            q = f'{s.dir}/{s.n+i:04d}.jpg'
            if os.path.exists(q): os.unlink(q)
            os.link(p, q)
        s.n += k
    async def hold(s, sec): await s.shot(max(1, round(sec * FPS)))
    async def scroll_to(s, y, sec):
        y0 = await s.pg.evaluate('scrollY'); n = max(1, round(sec * FPS))
        for i in range(1, n + 1):
            await s.pg.evaluate(f'window.scrollTo(0,{y0 + (y - y0) * ease(i / n)})'); await s.shot()
    async def type(s, text, cps):
        per = max(1, round(FPS / cps))
        for i in range(1, len(text) + 1):
            await s.pg.fill('#q', text[:i]); await s.shot(per)

async def input_y(pg): return await pg.evaluate("Math.max(0,document.querySelector('#f').getBoundingClientRect().top+scrollY-430)")
async def answer_y(pg): return await pg.evaluate("(()=>{const t=document.querySelector('#thread');const q=t.lastElementChild.previousElementSibling||t.lastElementChild;return q.getBoundingClientRect().top+scrollY-84})()")

async def scene(b, name, q, lang='ko', cps=9, intro=True, after=3.0, extra=0):
    c = await b.new_context(viewport={'width': 360, 'height': 800}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = await c.new_page(); await pg.goto(B); await pg.wait_for_timeout(900)
    await pg.add_style_tag(content='html{scroll-behavior:auto!important} *{caret-color:transparent}')
    if lang == 'en': await pg.select_option('#lang', 'en'); await pg.wait_for_timeout(300)
    r = Rec(pg, name)
    if intro: await r.hold(0.8); await r.scroll_to(await input_y(pg), 0.8)
    else: await pg.evaluate(f'window.scrollTo(0,{await input_y(pg)})')
    await r.hold(0.3); await r.type(q, cps); await r.hold(0.3)
    await pg.press('#q', 'Enter'); await pg.wait_for_timeout(250)
    await r.hold(0.2); await r.scroll_to(await answer_y(pg), 1.0); await r.hold(after)
    if extra:
        y = await pg.evaluate('scrollY'); await r.scroll_to(y + extra, 1.6); await r.hold(0.8)
    await c.close(); return r.n / FPS

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        t = {}
        t['route'] = await scene(b, 'route', '졸업요건 어디서 봐요?', intro=True, after=2.4, extra=260)
        t['check'] = await scene(b, 'check', '기숙사 벌점 어디서 봐요?', intro=False, after=2.2)
        t['english'] = await scene(b, 'english', 'Where is the shuttle bus timetable?', lang='en', cps=18, intro=False, after=2.4)
        await b.close(); json.dump(t, open(f'{ROOT}/timeline.json', 'w')); print(t)

asyncio.run(main())
