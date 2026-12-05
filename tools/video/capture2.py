# 새 시연 장면 캡처 (360x800@2x, 15fps). /api/ask 는 배포 사이트에서 실제로 받은 응답을 그대로 돌려줘요.
import asyncio, json, os, math
from playwright.async_api import async_playwright
B = 'http://localhost:8126/app/'; FPS = 15; ROOT = '/home/claude/video/cap'
# 2026-12-05 askdan-dku.vercel.app 실제 응답 (AI 효과 측정 때 받은 것)
AI = {'졸업하려면 몇 학점 더 들어야 되는지 알고 싶어': {"ids": ["grad-sim"], "reply": "부족한 학점과 졸업요건은 '졸업요건·이수현황 (부족 학점) 확인' 메뉴에서 바로 확인하실 수 있어요!"}}

def ease(x): return 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, x)))

class Rec:
    def __init__(s, pg, name):
        s.pg = pg; s.n = 0; s.dir = f'{ROOT}/{name}'; os.makedirs(s.dir, exist_ok=True)
        for f in os.listdir(s.dir): os.unlink(os.path.join(s.dir, f))
    async def shot(s, k=1):
        p = f'{s.dir}/{s.n:04d}.jpg'
        await s.pg.screenshot(path=p, type='jpeg', quality=92)
        for i in range(1, k):
            os.link(p, f'{s.dir}/{s.n+i:04d}.jpg')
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
    async def tap(s, loc, hold=0.5):
        box = await loc.bounding_box()
        if box:
            await s.pg.evaluate(f"""(()=>{{const d=document.createElement('div');d.id='tapdot';d.style.cssText='position:fixed;z-index:9999;left:{box['x']+box['width']/2-18}px;top:{box['y']+box['height']/2-18}px;width:36px;height:36px;border-radius:50%;background:rgba(0,84,166,.28);border:2px solid rgba(0,84,166,.6);pointer-events:none';document.body.appendChild(d)}})()""")
            await s.hold(0.25)
        await loc.click(); await s.pg.wait_for_timeout(150)
        await s.pg.evaluate("document.getElementById('tapdot')&&document.getElementById('tapdot').remove()")
        await s.hold(hold)

async def ctx(b, favs=None):
    c = await b.new_context(viewport={'width': 360, 'height': 800}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    if favs is not None:
        await c.add_init_script(f"try{{localStorage.setItem('navi-fav',JSON.stringify({json.dumps(favs)}))}}catch(e){{}}")
    async def handle(route):
        req = route.request
        if req.method == 'GET': return await route.fulfill(json={'ai': True})
        q = json.loads(req.post_data or '{}').get('q', '')
        if 'stuck' in (req.post_data or ''): return await route.fulfill(status=204, body='')
        await asyncio.sleep(0.9)
        return await route.fulfill(json=AI.get(q, {"ids": [], "reply": ""}))
    await c.route('**/api/ask', handle)
    await c.route('**/_vercel/**', lambda r: r.fulfill(status=204, body=''))
    pg = await c.new_page(); await pg.goto(B); await pg.wait_for_timeout(1000)
    await pg.add_style_tag(content='html{scroll-behavior:auto!important} *{caret-color:transparent} .toast{display:none!important}')
    return c, pg

async def input_y(pg): return await pg.evaluate("Math.max(0,document.querySelector('#f').getBoundingClientRect().top+scrollY-430)")
async def last_bot_y(pg, off=84): return await pg.evaluate(f"(()=>{{const b=[...document.querySelectorAll('#thread .bot')].pop();return b.getBoundingClientRect().top+scrollY-{off}}})()")

async def guide(b):
    c, pg = await ctx(b, []); r = Rec(pg, 'guide')
    await r.hold(0.8)
    await r.tap(pg.locator('#tabnav a').filter(has_text='처음이에요').first, 0.2)
    y = await pg.evaluate("document.getElementById('guide').getBoundingClientRect().top+scrollY-70")
    await r.scroll_to(y, 0.9); await r.hold(1.2)
    await r.scroll_to(y + 520, 1.8); await r.hold(0.8)
    await r.scroll_to(y + 1050, 1.6); await r.hold(0.8)
    await c.close(); return r.n / FPS

async def route(b):
    c, pg = await ctx(b, []); r = Rec(pg, 'route2')
    await pg.evaluate(f'window.scrollTo(0,{await input_y(pg)})')
    await r.hold(0.4); await r.type('졸업하려면 몇 학점 더 들어야 되는지 알고 싶어', 11); await r.hold(0.3)
    await pg.press('#q', 'Enter'); await pg.wait_for_timeout(120)
    await r.hold(0.3); await r.scroll_to(await last_bot_y(pg), 0.7); await r.hold(1.1)
    await pg.wait_for_timeout(900); await r.hold(0.2)
    await r.scroll_to(await last_bot_y(pg), 0.6); await r.hold(1.4)
    # 단계 번호 눌러 완료 표시 → 도착
    steps = pg.locator('#thread .bot').last.locator('[data-step]')
    for i in range(await steps.count()):
        await r.tap(steps.nth(i), 0.35)
    await r.hold(1.4)
    await c.close(); return r.n / FPS

async def stuck(b):
    c, pg = await ctx(b, []); r = Rec(pg, 'stuck')
    await pg.evaluate(f'window.scrollTo(0,{await input_y(pg)})')
    await r.hold(0.3); await r.type('휴학 신청 어디서 해요?', 9); await r.hold(0.2)
    await pg.press('#q', 'Enter'); await pg.wait_for_timeout(200)
    await r.scroll_to(await last_bot_y(pg), 0.7); await r.hold(1.2)
    bot = pg.locator('#thread .bot').last
    y = await pg.evaluate("(()=>{const b=[...document.querySelectorAll('#thread .bot')].pop().querySelector('[data-stuck]');return b.getBoundingClientRect().top+scrollY-520})()")
    await r.scroll_to(y, 0.8); await r.hold(0.3)
    await r.tap(bot.locator('[data-stuck]'), 0.4)
    y = await pg.evaluate("document.querySelector('.stuck').getBoundingClientRect().top+scrollY-110")
    await r.scroll_to(y, 0.7); await r.hold(0.3)
    await r.tap(bot.locator('[data-sstep="3"]'), 0.3)
    await r.tap(bot.locator('[data-swhy="menu"]'), 0.4)
    y = await pg.evaluate("document.querySelector('.stuck pre').getBoundingClientRect().top+scrollY-260")
    await r.scroll_to(y, 0.8); await r.hold(1.0)
    await r.tap(bot.locator('[data-scopy]'), 1.2)
    await c.close(); return r.n / FPS

async def fav(b):
    c, pg = await ctx(b, ['ecampus', 'timetable']); r = Rec(pg, 'fav')
    await pg.evaluate(f'window.scrollTo(0,{await input_y(pg)})')
    await r.hold(0.3); await r.type('졸업요건 어디서 봐요?', 9); await r.hold(0.2)
    await pg.press('#q', 'Enter'); await pg.wait_for_timeout(200)
    await r.scroll_to(await last_bot_y(pg), 0.7); await r.hold(0.8)
    await r.tap(pg.locator('#thread .bot').last.locator('.star'), 0.6)
    y = await pg.evaluate("document.getElementById('favs').getBoundingClientRect().top+scrollY-70")
    await r.scroll_to(y, 1.1); await r.hold(2.2)
    await c.close(); return r.n / FPS

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        t = {}
        t['guide'] = await guide(b); t['route2'] = await route(b); t['stuck'] = await stuck(b); t['fav'] = await fav(b)
        await b.close(); json.dump(t, open(f'{ROOT}/timeline2.json', 'w')); print(t)

asyncio.run(main())
