// Lažni OpenAI Responses API za testove: prvi korak traži alate, drugi piše odgovor iz rezultata alata.
export const calls = [];
let seq = 0;
export function mockFetch(opts = {}) {
  return async (url, init) => {
    if (!String(url).startsWith('https://api.openai.com/v1/responses')) throw new Error('neočekivan poziv ' + url);
    const p = JSON.parse(init.body); calls.push(p);
    if (init.headers.authorization !== 'Bearer test-kljuc') return new Response(JSON.stringify({ error: { message: 'bad key' } }), { status: 401 });
    if (opts.rejectReasoning && p.reasoning) return new Response(JSON.stringify({ error: { message: "Unsupported parameter: 'reasoning.effort'" } }), { status: 400 });
    const id = 'resp_test' + (++seq);
    const usage = { input_tokens: 5000, input_tokens_details: { cached_tokens: 1000 }, output_tokens: 300 };
    const outs = (p.input || []).filter(i => i.type === 'function_call_output');
    if (!p.previous_response_id) {
      const q = p.input[0].content;
      if (/srednj/i.test(q)) return new Response(JSON.stringify({ id, status: 'completed', usage, output: [
        { type: 'reasoning', id: 'rs_1', summary: [] },
        { type: 'function_call', id: 'fc_1', call_id: 'call_a', name: 'postavi_analizu', arguments: JSON.stringify({ kategorija: 'srednja_skola', nacin: 'pesice' }) },
        { type: 'function_call', id: 'fc_x', call_id: 'call_x', name: 'nepostojeci_alat', arguments: '{}' }] }), { status: 200 });
      return new Response(JSON.stringify({ id, status: 'completed', usage, output: [{ type: 'message', content: [{ type: 'output_text', text: 'Odgovor bez alata.' }] }] }), { status: 200 });
    }
    if (outs.length && outs[0].call_id === 'call_a') {
      return new Response(JSON.stringify({ id, status: 'completed', usage, output: [
        { type: 'function_call', id: 'fc_2', call_id: 'call_b', name: 'predlozi_lokacije', arguments: JSON.stringify({ broj: 1, cilj: 'pokrivenost' }) }] }), { status: 200 });
    }
    if (outs.length && outs[0].call_id === 'call_b') {
      const r = JSON.parse(outs[0].output);
      const text = 'Analizirane su srednje škole pešice.\n\n1. Nova lokacija: ' + r.lokacije[0].mesto + '.\n2. Dodatno u pragu: ' + r.lokacije[0].dodatno_u_pragu_samostalno + '.\n3. Udeo posle: ' + r.zajednicki_efekat.udeo_u_pragu_posle_posto + ' odsto.\n\nOgraničenja: prag je ilustrativan.';
      return new Response(JSON.stringify({ id, status: 'completed', usage, output: [{ type: 'message', content: [{ type: 'output_text', text }] }] }), { status: 200 });
    }
    return new Response(JSON.stringify({ id, status: 'completed', usage, output: [{ type: 'message', content: [{ type: 'output_text', text: 'Kraj.' }] }] }), { status: 200 });
  };
}
export function memKV() {
  const m = new Map();
  return { m, get: async k => (m.has(k) ? m.get(k) : null), put: async (k, v) => { m.set(k, String(v)); } };
}
