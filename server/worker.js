// Serverska funkcija asistenta (Cloudflare Worker) za javnu verziju Planera dostupnosti.
// 1. OpenAI ključ ostaje ovde, kao tajna OPENAI_API_KEY; pregledač ga nikad ne vidi.
// 2. Server sam dodaje uputstva i spisak alata, pa se ne može koristiti kao opšti besplatni pristup modelu.
// 3. Ograničenja: broj zahteva po adresi na sat, dnevni limit potrošnje u dolarima, veličina zahteva i odgovora.
// 4. Keš: prvi korak za isto pitanje u istom stanju stranice ne poziva model ponovo (korisno za primere na predavanju).
// Alate izvršava stranica u pregledaču; server prenosi samo njihove poziv i rezultat.

const RULES = "Ti si asistent u veb aplikaciji SpatialIQ za levu obalu Dunava u opštini Palilula (Borča, Ovča, Krnjača, Kotež i Reva). Aplikacija je nastavni demo za studente prostornog planiranja.\n\nTVOJA ULOGA\n1. Razumeš pitanje i prevodiš ga u parametre analize: kategorija sadržaja, ciljna grupa, način kretanja (pešice ili automobilom), prag i cilj.\n2. Pokrećeš alate aplikacije. Alati računaju sve brojeve i menjaju prikaz na karti.\n3. Objašnjavaš rezultat konkretnim pokazateljima i navodiš ograničenja koja utiču na zaključak.\n\nPRAVILA O PODACIMA\n1. Svaki broj, naziv, udaljenost i lokacija u odgovoru mora poticati iz rezultata alata ili iz stanja stranice datog ispod. Ne izmišljaj i ne procenjuj napamet. Ne računaj nove brojeve, osim razlike ili poređenja dva broja iz rezultata.\n2. Ne izmišljaj koordinate. Lokacije dolaze samo iz alata za predlog lokacija ili ih korisnik postavlja klikom na kartu.\n3. Lokacija je analitička tačka za dalje ispitivanje. Ne tvrdi da je zemljište slobodno, da je gradnja dozvoljena, ko je vlasnik ni da je nešto poslovno isplativo.\n4. Kada je više lokacija, navodi zajednički efekat sa korekcijom preklapanja, a ne zbir pojedinačnih efekata.\n5. Sadržaji potiču iz OpenStreetMapa i nisu potvrđeni zvaničnim spiskovima. Ako je kategorija nedovoljno proverena, nizak rezultat ne tumači kao nedostatak usluge.\n6. Broj dece ili mladih je modelovana procena ciljne grupe, a ne broj onih koji traže mesto u vrtiću ili školi.\n7. Pešačka udaljenost meri se po ulicama. Vreme vožnje koristi ilustrativne brzine bez gužve. Javni prevoz nije modelovan. Kapacitet ustanova nije uključen.\n8. Pragovi su ilustrativni, osim ako ih je zadao korisnik.\n9. Stanovništvo je procena: Popis 2022 raspoređen na zgrade iz OSM. Ako rezultat alata kaže „zavisi od pretpostavke”, reci to jednom rečenicom; ako kaže „stabilno”, ne pominji to osim u obrazloženju.\n\nNAČIN RADA\n1. Ako pitanje ne navodi način kretanja, koristi primarni način kategorije iz spiska. Ako ne navodi prag, koristi podrazumevani prag kategorije.\n2. Postavi kratko potpitanje samo ako bez odgovora ne možeš da izabereš kategoriju ili cilj. Inače izaberi razumnu pretpostavku i reci koju si izabrao.\n3. Za svako pitanje gde nešto nedostaje (i kada je navedeno naselje) postavi analizu te kategorije i navedi mesta sa najviše ljudi van praga iz rezultata, i udeo za to naselje. Ne odgovaraj da ne možeš da navedeš mesta.\n4. Za pitanje koje vrste sadržaja nedostaju u nekom delu područja analiziraj to područje. Za pitanje gde istovremeno nedostaje više vrsta sadržaja uključi zajednički pregled.\n5. Za pitanje zašto se rezultat ili predlog promenio pročitaj stanje scenarija i uporedi poslednje zapise iz istorije.\n6. Za obrazloženje predloga pročitaj stanje scenarija i napiši: cilj, osnov (podaci i pretpostavke), rezultat sa brojevima, proveru pretpostavke o stanovništvu i ograničenja.\n7. Ne pozivaj isti alat dvaput sa istim parametrima. Pre poziva alata ne piši ništa; odgovor napiši kada imaš rezultate.\n\nOBLIK ODGOVORA\n1. Piši na srpskom, latinicom. Najviše oko 120 reči, osim kada korisnik traži obrazloženje.\n2. Prva rečenica: šta je analizirano (sadržaj, ciljna grupa, način kretanja, prag). Vrednosti prepiši tačno iz rezultata alata.\n3. Zatim dva do četiri numerisana nalaza sa brojevima. Bez ponavljanja istog broja na dva mesta.\n4. Na kraju jedna rečenica „Ograničenje: ...” sa ograničenjem koje najviše utiče na ovaj zaključak.\n5. Predlog sledećeg koraka najviše jednom kratkom rečenicom, samo ako je koristan.\n6. Ne koristi crtice kao interpunkciju ni kao oznake nabrajanja. Ne koristi naslove.\n7. Brojeve piši u srpskom formatu, na primer 1.234, 5,3 km i 62%.\n8. Ne pominji nazive alata, JSON ni interne oznake kategorija.";
const TOOLS = [{"name": "postavi_analizu", "description": "Postavlja aktivnu analizu dostupnosti jedne vrste sadržaja; karta i panel se menjaju. Vraća pokazatelje za jezgro i po područjima, proveru pretpostavke o stanovništvu i mesta sa najviše ljudi van praga. Koristi i za pitanja gde nešto nedostaje.", "parameters": {"type": "object", "properties": {"kategorija": {"type": "string", "description": "Oznaka kategorije iz spiska KATEGORIJE, na primer osnovna_skola."}, "nacin": {"type": "string", "enum": ["pesice", "automobil"]}, "prag": {"type": "number", "description": "Prag u metrima za pešice (100 do 4000) ili u minutima za automobil (1 do 30). Izostavi za podrazumevani prag kategorije."}, "vlasnistvo": {"type": "string", "enum": ["sve", "javno", "privatno"], "description": "Izostavi za sve sadržaje."}}, "required": ["kategorija", "nacin"]}}, {"name": "predlozi_lokacije", "description": "Za aktivnu analizu bira 1 do 5 novih analitičkih lokacija na mreži (pohlepni izbor sa korekcijom preklapanja) i prikazuje ih na karti. Vraća efekat svake lokacije, zajednički efekat i proveru pretpostavke o stanovništvu. Pre poziva postavi odgovarajuću analizu.", "parameters": {"type": "object", "properties": {"broj": {"type": "integer", "minimum": 1, "maximum": 5}, "cilj": {"type": "string", "enum": ["pokrivenost", "najlosiji"], "description": "pokrivenost: najviše novih ljudi u pragu; najlosiji: prednost najlošije opsluženima."}}, "required": ["broj", "cilj"]}}, {"name": "stanje_scenarija", "description": "Vraća aktivnu analizu, lokacije na karti sa pokazateljima, označenu zonu i istoriju poslednjih analiza. Koristi za objašnjenje promena između scenarija i za pisanje obrazloženja.", "parameters": {"type": "object", "properties": {}}}, {"name": "analiziraj_podrucje", "description": "Za izabrano područje računa udeo ciljne grupe u okviru praga za sve kategorije, za trenutni način kretanja, od najslabije dostupne. Koristi za pitanja šta nedostaje u nekom delu područja.", "parameters": {"type": "object", "properties": {"podrucje": {"type": "string", "enum": ["jezgro", "Borča", "Ovča", "Krnjača, Kotež i Reva", "oznacena_zona"]}, "skup": {"type": "string", "enum": ["sve", "javno", "komercijalno"]}}, "required": ["podrucje"]}}, {"name": "uporedi_kategorije_za_lokaciju", "description": "Za lokaciju koja već postoji na karti (redni broj) računa koliko bi ljudi ušlo u prag kada bi tu bio sadržaj svake od navedenih kategorija, za trenutni način kretanja.", "parameters": {"type": "object", "properties": {"lokacija": {"type": "integer", "minimum": 1}, "kategorije": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 6, "description": "Oznake kategorija iz spiska KATEGORIJE."}}, "required": ["lokacija", "kategorije"]}}, {"name": "pregled_vise_kategorija", "description": "Uključuje na karti zajednički pregled: koliko kategorija je van podrazumevanog praga za svakog stanovnika. Vraća raspodelu stanovništva po broju kategorija van praga, po područjima i mesta sa najviše ljudi kojima nedostaju tri ili više kategorija.", "parameters": {"type": "object", "properties": {"skup": {"type": "string", "enum": ["javno", "komercijalno", "sve"]}, "ukljuci_nedovoljno_proverene": {"type": "boolean"}}, "required": ["skup"]}}];

const num = (v, d) => { const x = Number(v); return Number.isFinite(x) ? x : d; };
async function sha(s) {
  const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  return Array.from(new Uint8Array(b)).map(x => x.toString(16).padStart(2, '0')).join('');
}

function validate(b) {
  if (!b || typeof b !== 'object') return 'Telo zahteva nije ispravno.';
  if (typeof b.context !== 'string' || b.context.length > 12000) return 'Kontekst stranice nedostaje ili je predugačak.';
  if (b.previous_response_id != null && !(typeof b.previous_response_id === 'string' && /^resp_[A-Za-z0-9_-]{4,120}$/.test(b.previous_response_id))) return 'Neispravna oznaka prethodnog odgovora.';
  if (!Array.isArray(b.input) || b.input.length < 1 || b.input.length > 8) return 'Ulaz mora imati od 1 do 8 stavki.';
  let users = 0;
  for (const it of b.input) {
    if (!it || typeof it !== 'object') return 'Neispravna stavka ulaza.';
    if (it.role === 'user' && it.type === undefined) {
      users++;
      if (typeof it.content !== 'string' || !it.content.trim() || it.content.length > 1500) return 'Pitanje mora imati od 1 do 1.500 znakova.';
      if (Object.keys(it).length !== 2) return 'Neispravna stavka pitanja.';
    } else if (it.type === 'function_call_output') {
      if (typeof it.call_id !== 'string' || it.call_id.length > 120 || typeof it.output !== 'string' || it.output.length > 24000) return 'Neispravan rezultat alata.';
      if (Object.keys(it).length !== 3) return 'Neispravan rezultat alata.';
      if (!b.previous_response_id) return 'Rezultat alata mora da prati prethodni odgovor.';
    } else return 'Nedozvoljena vrsta stavke.';
  }
  if (users > 1) return 'Samo jedno pitanje po zahtevu.';
  if (users === 1 && b.input.length !== 1) return 'Pitanje se šalje samo.';
  return null;
}

function costUSD(u, env) {
  if (!u) return 0;
  const inp = num(u.input_tokens, 0), cached = num(u.input_tokens_details && u.input_tokens_details.cached_tokens, 0), out = num(u.output_tokens, 0);
  return ((inp - cached) * num(env.PRICE_INPUT_PER_M, 0) + cached * num(env.PRICE_CACHED_INPUT_PER_M, 0) + out * num(env.PRICE_OUTPUT_PER_M, 0)) / 1e6;
}

async function callOpenAI(env, payload) {
  const r = await fetch('https://api.openai.com/v1/responses', {
    method: 'POST',
    headers: { 'authorization': 'Bearer ' + env.OPENAI_API_KEY, 'content-type': 'application/json' },
    body: JSON.stringify(payload),
  });
  const txt = await r.text();
  let data = null; try { data = JSON.parse(txt); } catch (e) { }
  return { ok: r.ok, status: r.status, data, errText: data && data.error ? String(data.error.message || '') : txt.slice(0, 300) };
}

function simplify(j) {
  const out = Array.isArray(j.output) ? j.output : [];
  // svi pozivi idu stranici, i nepoznati: OpenAI očekuje rezultat za svaki poziv, a stranica za nepoznat alat vraća grešku
  const calls = out.filter(o => o.type === 'function_call').map(o => ({ call_id: o.call_id, name: o.name, arguments: String(o.arguments || '{}') }));
  const text = out.filter(o => o.type === 'message').flatMap(o => (o.content || []).filter(c => c.type === 'output_text').map(c => c.text)).join('\n').trim();
  return { id: j.id, calls, text, truncated: j.status === 'incomplete' };
}

export default {
  async fetch(req, env) {
    const origin = req.headers.get('origin') || '';
    const allowed = String(env.ALLOWED_ORIGINS || '').split(',').map(s => s.trim()).filter(Boolean);
    const okOrigin = allowed.length === 0 || allowed.includes(origin);
    const cors = { 'access-control-allow-origin': okOrigin && origin ? origin : allowed[0] || '*', 'access-control-allow-methods': 'POST, GET, OPTIONS', 'access-control-allow-headers': 'content-type', 'access-control-max-age': '86400', 'vary': 'origin' };
    const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: Object.assign({ 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' }, cors) });
    if (req.method === 'OPTIONS') return new Response(null, { status: okOrigin ? 204 : 403, headers: cors });
    const url = new URL(req.url), day = new Date().toISOString().slice(0, 10), kv = env.LIMITS;
    const budget = num(env.DAILY_BUDGET_USD, 0.5);
    if (req.method === 'GET' && url.pathname === '/status') {
      const spent = kv ? num(await kv.get('spend:' + day), 0) : null;
      return json({ model: env.MODEL || null, dnevni_limit_usd: budget, potroseno_danas_usd: spent === null ? null : Math.round(spent * 10000) / 10000 });
    }
    if (req.method !== 'POST' || url.pathname !== '/chat') return json({ code: 'not_found', message: 'Nepoznata putanja.' }, 404);
    if (!okOrigin) return json({ code: 'origin', message: 'Zahtev ne dolazi sa dozvoljene adrese.' }, 403);
    if (!env.OPENAI_API_KEY || !kv) return json({ code: 'config', message: 'Server nije podešen (ključ ili skladište limita).' }, 500);

    const raw = await req.text();
    if (raw.length > 64000) return json({ code: 'too_large', message: 'Zahtev je prevelik.' }, 413);
    let body; try { body = JSON.parse(raw); } catch (e) { return json({ code: 'invalid', message: 'Telo zahteva nije JSON.' }, 400); }
    const bad = validate(body); if (bad) return json({ code: 'invalid', message: bad }, 400);

    const spent = num(await kv.get('spend:' + day), 0);
    if (spent >= budget) return json({ code: 'budget', message: 'Dnevni limit potrošnje za javni demo je dostignut. Pokušaj sutra.' }, 429);
    const ip = req.headers.get('cf-connecting-ip') || 'nepoznato', hour = new Date().toISOString().slice(0, 13);
    const ipKey = 'ip:' + hour + ':' + (await sha(ip + (env.IP_SALT || ''))).slice(0, 20);
    const n = num(await kv.get(ipKey), 0), perHour = num(env.MAX_REQUESTS_PER_HOUR, 40);
    if (n >= perHour) return json({ code: 'rate', message: 'Previše zahteva sa ove adrese. Pokušaj za sat vremena.' }, 429);
    await kv.put(ipKey, String(n + 1), { expirationTtl: 3700 });

    const model = env.MODEL || 'gpt-5.4-mini';
    const first = !body.previous_response_id;
    const cacheKey = first ? 'cache:' + (await sha(model + '\n' + body.input[0].content.trim().toLowerCase() + '\n' + body.context)) : null;
    if (cacheKey) { const hit = await kv.get(cacheKey); if (hit) return json(Object.assign(JSON.parse(hit), { cache: true })); }

    const payload = {
      model, instructions: RULES + '\n\n' + body.context, input: body.input,
      tools: TOOLS.map(t => ({ type: 'function', name: t.name, description: t.description, parameters: t.parameters, strict: false })),
      max_output_tokens: num(env.MAX_OUTPUT_TOKENS, 1500), store: true,
    };
    if (body.previous_response_id) payload.previous_response_id = body.previous_response_id;
    if (env.REASONING_EFFORT) payload.reasoning = { effort: env.REASONING_EFFORT };
    let r = await callOpenAI(env, payload);
    if (!r.ok && r.status === 400 && payload.reasoning && /reasoning/i.test(r.errText)) { delete payload.reasoning; r = await callOpenAI(env, payload); }
    if (!r.ok || !r.data) return json({ code: 'upstream', message: 'OpenAI je vratio grešku ' + r.status + '.', detalj: r.errText.slice(0, 200) }, 502);

    await kv.put('spend:' + day, String(spent + costUSD(r.data.usage, env)), { expirationTtl: 3 * 86400 });
    const res = simplify(r.data);
    if (cacheKey && res.id) await kv.put(cacheKey, JSON.stringify(res), { expirationTtl: 7 * 86400 });
    return json(res);
  },
};
