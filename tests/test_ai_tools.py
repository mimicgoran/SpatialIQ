import asyncio, json, sys
from playwright.async_api import async_playwright
FAKE = r"""
(() => {
  const fake = async (turns, opts) => {
    const q = turns[turns.length - 1].content;
    window.__calls = (window.__calls || []).concat([{ q, tier: opts.modelTier, tools: opts.tools.map(t => t.name), first: turns[0].content.slice(0, 60), nTurns: turns.length, ctxLen: turns[0].content.length }]);
    const T = n => opts.tools.find(t => t.name === n);
    let text = '';
    const run = async (n, a) => { try { return await T(n).execute(a, { signal: opts.signal }); } catch (e) { return { greska: e.message }; } };
    if (/srednja/i.test(q)) {
      const a = await run('postavi_analizu', { kategorija: 'srednja_skola', nacin: 'pesice' });
      const b = await run('predlozi_lokacije', { broj: 1, cilj: 'pokrivenost' });
      text = 'Analizirao sam srednje škole pešice.\n\nDanas je u pragu ' + a.jezgro.udeo_u_pragu_posto + '% mladih.\n\n1. Nova lokacija: ' + b.lokacije[0].mesto + ', **+' + b.lokacije[0].dodatno_u_pragu_samostalno + '**.\n2. Posle: ' + b.zajednicki_efekat.udeo_u_pragu_posle_posto + '%.\n\nOgraničenja: prag je ilustrativan.';
    } else if (/uporedi/i.test(q)) {
      const r = await run('uporedi_kategorije_za_lokaciju', { lokacija: 1, kategorije: ['predskolska', 'zz_primarna_javna'] });
      text = 'Poređenje: ' + JSON.stringify(r).slice(0, 300);
    } else if (/stop/i.test(q)) {
      await new Promise((res, rej) => { opts.signal.addEventListener('abort', () => rej({ code: 'cancelled' })); });
    } else {
      text = 'Bez alata.';
    }
    opts.onText({ text, delta: text });
    return { text, truncated: false };
  };
  fake.limits = async () => ({ maxPromptBytes: 262144, tools: { maxCount: 16 } });
  window.claude = { use: async n => n === 'sample' ? fake : null };
})();
"""
async def main(withClaude):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 1500, 'height': 900})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e) + ' ' + str(e.stack)[:300]))
        if withClaude: await pg.add_init_script(FAKE)
        await pg.goto('http://localhost:8765/index.html')
        await pg.wait_for_function('window.planerAI && !!document.querySelector("#legend .t")', timeout=120000)
        await pg.wait_for_timeout(1500)
        print('AI stanje:', await pg.evaluate('window.planerAI.stanje()'), 'prov:', await pg.eval_on_selector('#aiProv', 'e => e.textContent'))
        if not withClaude:
            A = 'window.planerAI.alati'
            r = await pg.evaluate(A + '.postavi_analizu({kategorija:"osnovna_skola", nacin:"pesice"})')
            print('postavi_analizu', json.dumps(r, ensure_ascii=False)[:900]); print('KPI u panelu:', await pg.eval_on_selector('#kpi', 'e=>e.textContent'), '| select:', await pg.eval_on_selector('#cat', 'e=>e.value'))
            r = await pg.evaluate('(async()=>await ' + A + '.predlozi_lokacije({broj:2, cilj:"pokrivenost"}))()')
            print('predlozi', json.dumps(r, ensure_ascii=False)[:1200])
            r = await pg.evaluate(A + '.uporedi_kategorije_za_lokaciju({lokacija:1, kategorije:["predskolska","zz_primarna_javna","apoteka"]})')
            print('uporedi', json.dumps(r, ensure_ascii=False)[:1200])
            r = await pg.evaluate(A + '.analiziraj_podrucje({podrucje:"Ovča"})')
            print('podrucje Ovča', len(json.dumps(r)), json.dumps(r, ensure_ascii=False)[:700])
            r = await pg.evaluate(A + '.postavi_analizu({kategorija:"osnovna_skola", nacin:"pesice", prag:700})')
            r = await pg.evaluate('(async()=>await ' + A + '.predlozi_lokacije({broj:2, cilj:"pokrivenost"}))()')
            r = await pg.evaluate(A + '.stanje_scenarija()')
            print('stanje', len(json.dumps(r)), json.dumps(r['istorija_od_starijeg_ka_novijem'], ensure_ascii=False)[:1500])
            r = await pg.evaluate(A + '.pregled_vise_kategorija({skup:"javno"})')
            print('vise', len(json.dumps(r)), json.dumps(r, ensure_ascii=False)[:1200])
            for bad in ['{kategorija:"xyz", nacin:"pesice"}', '{kategorija:"gorivo", nacin:"pesice"}', '{kategorija:"apoteka", nacin:"pesice", prag:9000}']:
                r = await pg.evaluate('(()=>{try{return ' + A + '.postavi_analizu(' + bad + ')}catch(e){return "GREŠKA: "+e.message}})()')
                print('loš ulaz', bad, '->', str(r)[:160])
            r = await pg.evaluate('(()=>{try{return ' + A + '.analiziraj_podrucje({podrucje:"oznacena_zona"})}catch(e){return "GREŠKA: "+e.message}})()')
            print('zona bez zone ->', r)
            ctx = await pg.evaluate('window.planerAI.kontekst()')
            print('kontekst', len(ctx), 'znakova'); print(ctx[:700])
        else:
            await pg.click('#btnAi'); await pg.wait_for_timeout(300)
            await pg.screenshot(path='/home/claude/ai_panel_open.png')
            await pg.click('[data-ex="1"]')
            await pg.wait_for_function('!window.planerAI.stanje().busy', timeout=60000)
            await pg.wait_for_timeout(800)
            print('poziv:', json.dumps(await pg.evaluate('window.__calls'), ensure_ascii=False)[:600])
            print('odgovor:', await pg.eval_on_selector('#aiLog .msg.a:last-child', 'e=>e.innerText'))
            print('KPI posle:', await pg.eval_on_selector('#kpi', 'e=>e.textContent'), await pg.eval_on_selector('#kpiTxt', 'e=>e.textContent'))
            await pg.screenshot(path='/home/claude/ai_panel_answer.png')
            await pg.fill('#aiQ', 'uporedi lokaciju 1'); await pg.press('#aiQ', 'Enter')
            await pg.wait_for_function('!window.planerAI.stanje().busy', timeout=60000)
            print('odgovor 2:', (await pg.eval_on_selector('#aiLog .msg.a:last-child', 'e=>e.innerText'))[:500])
            await pg.fill('#aiQ', 'stop test'); await pg.press('#aiQ', 'Enter'); await pg.wait_for_timeout(500)
            await pg.click('#aiStop'); await pg.wait_for_timeout(500)
            print('stop:', await pg.eval_on_selector('#aiLog .msg.a:last-child', 'e=>e.innerText'), '| busy', await pg.evaluate('window.planerAI.stanje().busy'))
            print('turns u 3. pozivu:', await pg.evaluate('window.__calls[2].nTurns'))
            print('scenario.asistent:', json.dumps(await pg.evaluate('window.planer.stanje().asistent'), ensure_ascii=False)[:200])
        print('ERRORS', errs)
        await b.close()
asyncio.run(main(len(sys.argv) > 1))
