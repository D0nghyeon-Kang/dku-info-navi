import asyncio,pathlib
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        for n,(w,h) in {'route':(1040,1040),'dot':(1040,1040),'wm':(1960,1040)}.items():
            pg=await b.new_page(viewport={'width':w,'height':h})
            svg=pathlib.Path(f'{n}.svg').read_text()
            await pg.set_content(f'<html><body style="margin:0;background:transparent">{svg}</body></html>')
            await pg.screenshot(path=f'{n}.png',omit_background=True); await pg.close()
        await b.close()
asyncio.run(main())
