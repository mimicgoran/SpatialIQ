// Serverska funkcija asistenta (Cloudflare Worker) za javnu verziju Planera dostupnosti.
// 1. OpenAI ključ ostaje ovde, kao tajna OPENAI_API_KEY; pregledač ga nikad ne vidi.
// 2. Server sam dodaje uputstva i spisak alata, pa se ne može koristiti kao opšti besplatni pristup modelu.
// 3. Ograničenja: broj zahteva po adresi na sat, dnevni limit potrošnje u dolarima, veličina zahteva i odgovora.
// 4. Keš: prvi korak za isto pitanje u istom stanju stranice ne poziva model ponovo (korisno za primere na predavanju).
// Alate izvršava stranica u pregledaču; server prenosi samo njihove poziv i rezultat.

const RULES = __RULES__;
const TOOLS = __TOOLS__;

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
