import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 1500, 'height': 900})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console ' + m.type + ': ' + m.text) if m.type == 'error' else None)
        await pg.goto('http://localhost:8765/index.html')
        await pg.wait_for_function('window.planerAI && !!document.querySelector("#legend .t")', timeout=120000)
        await pg.wait_for_timeout(1500)
        print('AI:', await pg.evaluate('window.planerAI.stanje()'), await pg.eval_on_selector('#aiProv', 'e=>e.textContent'))
        await pg.click('#btnAi'); await pg.fill('#aiQ', 'Gde bi nova srednja škola najviše pomogla?'); await pg.click('#aiSend')
        await pg.wait_for_function('!window.planerAI.stanje().busy', timeout=60000)
        print('odgovor:', await pg.eval_on_selector('#aiLog .msg.a:last-child', 'e=>e.innerText'))
        print('KPI:', await pg.eval_on_selector('#kpi', 'e=>e.textContent'), await pg.eval_on_selector('#kpiTxt', 'e=>e.textContent'), '| lokacija na karti:', await pg.evaluate('window.planer.stanje().lokacije.length'))
        await pg.fill('#aiQ', 'Nešto drugo'); await pg.click('#aiSend')
        await pg.wait_for_function('!window.planerAI.stanje().busy', timeout=60000)
        print('odgovor 2:', await pg.eval_on_selector('#aiLog .msg.a:last-child', 'e=>e.innerText'))
        await pg.screenshot(path='/home/claude/ai_openai_e2e.png')
        print('ERRORS', errs)
        await b.close()
asyncio.run(main())
