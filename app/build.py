"""Sastavlja index.html (aplikacija) i ../server/worker.js (serverska funkcija za OpenAI) iz zajedničkih izvora."""
import json, os
D = os.path.dirname(os.path.abspath(__file__))
rd = lambda p: open(os.path.join(D, p), encoding='utf-8').read()
rules = rd('ai_rules.txt').strip()
tools = json.loads(rd('ai_tools.json'))
js_rules, js_tools = json.dumps(rules, ensure_ascii=False), json.dumps(tools, ensure_ascii=False)
ai = rd('ai.src.js').replace('__RULES__', js_rules).replace('__TOOLS__', js_tools)
html = rd('index.src.html').replace('/*CORE*/', rd('core.js')).replace('/*AI*/', ai)
assert '__RULES__' not in html and '/*CORE*/' not in html and '/*AI*/' not in html
open(os.path.join(D, 'index.html'), 'w', encoding='utf-8').write(html)
srv = os.path.join(D, '..', 'server')
if os.path.exists(os.path.join(srv, 'worker.src.js')):
    w = open(os.path.join(srv, 'worker.src.js'), encoding='utf-8').read().replace('__RULES__', js_rules).replace('__TOOLS__', js_tools)
    open(os.path.join(srv, 'worker.js'), 'w', encoding='utf-8').write(w)
print('index.html', len(html) // 1024, 'KB')
