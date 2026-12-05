import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width':1500,'height':900}); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)+' '+str(e.stack)[:300]))
        await pg.goto('http://localhost:8765/index.html')
        await pg.wait_for_function('window.planerAI && !document.getElementById("load")', timeout=120000); await pg.wait_for_timeout(1500)
        await pg.select_option('#cat','apoteka'); await pg.wait_for_timeout(1200)
        await pg.click('button:has-text("Predloži lokacije")'); await pg.wait_for_timeout(5000)
        print('kartice otvorene:', await pg.evaluate('[...document.querySelectorAll("#cands details")].map(d=>d.open)'))
        await pg.screenshot(path='/home/claude/col_closed.png')
        await pg.click('#cands details:first-child summary'); await pg.click('#legendBox summary'); await pg.click('#lyrBtn'); await pg.wait_for_timeout(600)
        await pg.screenshot(path='/home/claude/col_open.png')
        await pg.click('#cands [data-rm="1"]'); await pg.wait_for_timeout(1500)
        print('posle uklanjanja:', await pg.evaluate('[...document.querySelectorAll("#cands details")].map(d=>d.open)'))
        await pg.click('#layers input[data-l="hex"]'); await pg.wait_for_timeout(300)
        print('ERRORS', errs); await b.close()
asyncio.run(main())
