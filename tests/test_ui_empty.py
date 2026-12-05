import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width':1500,'height':900}); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)+' '+str(e.stack)[:300]))
        await pg.goto('http://localhost:8765/index.html')
        await pg.wait_for_function('window.planerAI && !document.getElementById("load")', timeout=120000); await pg.wait_for_timeout(2500)
        await pg.screenshot(path='/home/claude/ui_empty.png')
        print('prazno:', await pg.eval_on_selector('#cat','e=>e.value'), '|', await pg.eval_on_selector('#kpiTxt','e=>e.textContent'), '|', await pg.eval_on_selector('#legend','e=>e.innerText'))
        # radnje bez kategorije
        await pg.click('#mode button:has-text("Automobilom")'); await pg.click('#btnClick'); await pg.mouse.click(900,450); await pg.click('#btnClick')
        await pg.click('#t-multi') ; await pg.click('#btnMulti'); await pg.wait_for_timeout(1500); await pg.click('#btnMulti'); await pg.wait_for_timeout(500)
        await pg.click('#mode button:has-text("Pešice")')
        await pg.select_option('#cat','apoteka'); await pg.wait_for_timeout(2500)
        print('apoteke:', await pg.eval_on_selector('#kpi','e=>e.textContent'), '|', await pg.eval_on_selector('#quality','e=>e.innerText'), '|', await pg.eval_on_selector('#legend','e=>e.innerText'))
        print('slojevi:', await pg.eval_on_selector('.layers','e=>e.innerText'))
        print('zaglavlje:', await pg.eval_on_selector('header','e=>e.innerText'))
        print('scenario sekcija:', await pg.evaluate('!!document.getElementById("btnCopy")'))
        r = await pg.evaluate('window.planerAI.alati.postavi_analizu({kategorija:"srednja_skola",nacin:"pesice"}).jezgro.udeo_u_pragu_posto')
        print('AI alat posle:', r)
        await pg.screenshot(path='/home/claude/ui_apoteke.png')
        print('ERRORS', errs); await b.close()
asyncio.run(main())
