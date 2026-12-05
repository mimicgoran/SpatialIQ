import sys, time, requests, json
q = open(sys.argv[1], encoding='utf-8').read()
out = sys.argv[2]
for i in range(6):
    try:
        r = requests.post('https://overpass-api.de/api/interpreter', data={'data': q},
                          headers={'User-Agent': 'AI-planer-feasibility/0.1'}, timeout=170)
        if r.status_code == 200 and r.text.lstrip().startswith('{'):
            open(out, 'w', encoding='utf-8').write(r.text)
            d = json.loads(r.text)
            print('OK', len(d.get('elements', [])), 'elements; base', d['osm3s']['timestamp_osm_base'])
            if 'remark' in d: print('REMARK', d['remark'])
            sys.exit(0)
        print('try', i, r.status_code, r.text[:100].replace('\n', ' '))
    except Exception as e:
        print('try', i, 'EXC', e)
    time.sleep(10 * (i + 1))
sys.exit(1)
