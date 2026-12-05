import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width':1500,'height':900}); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)+' '+str(e.stack)[:300]))
        await pg.goto('http://localhost:8765/index.html')
        await pg.wait_for_function('window.planerAI && !document.getElementById("load")', timeout=120000); await pg.wait_for_timeout(1500)
        await pg.select_option('#cat','predskolska'); await pg.wait_for_timeout(1500)
        print('prekidač pre lokacija skriven:', await pg.evaluate('document.getElementById("viewSw").hidden'))
        await pg.click('#btnSuggest' if await pg.query_selector('#btnSuggest') else 'button:has-text("Predloži lokacije")'); await pg.wait_for_timeout(5000)
        cnt = await pg.evaluate('''(()=>{const m=window.__map; return null})()''')
        await pg.screenshot(path='/home/claude/after_posle.png')
        print('prekidač vidljiv:', not await pg.evaluate('document.getElementById("viewSw").hidden'))
        await pg.click('#viewSw button:has-text("Pre")'); await pg.wait_for_timeout(1500)
        await pg.screenshot(path='/home/claude/after_pre.png')
        await pg.click('#viewSw button:has-text("Posle")'); await pg.wait_for_timeout(800)
        await pg.click('#mode button:has-text("Automobilom")'); await pg.wait_for_timeout(2500)
        await pg.screenshot(path='/home/claude/after_auto.png')
        await pg.click('#btnClear'); await pg.wait_for_timeout(800)
        print('posle brisanja skriven:', await pg.evaluate('document.getElementById("viewSw").hidden'))
        print('ERRORS', errs); await b.close()
asyncio.run(main())
