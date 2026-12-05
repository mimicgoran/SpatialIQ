// Lokalni server koji izvršava worker sa lažnim OpenAI-jem, za test cele petlje u pregledaču.
import http from 'node:http';
import worker from '../server/worker.js';
import { mockFetch, memKV, calls } from './mock_openai.mjs';
globalThis.fetch = mockFetch();
const env = { OPENAI_API_KEY: 'test-kljuc', LIMITS: memKV(), MODEL: 'gpt-5.4-mini', PRICE_INPUT_PER_M: '0.75', PRICE_CACHED_INPUT_PER_M: '0.075', PRICE_OUTPUT_PER_M: '4.50', DAILY_BUDGET_USD: '0.50', MAX_REQUESTS_PER_HOUR: '40', REASONING_EFFORT: 'low', ALLOWED_ORIGINS: 'http://localhost:8765' };
http.createServer(async (req, res) => {
  const chunks = []; for await (const c of req) chunks.push(c);
  const body = Buffer.concat(chunks);
  const r = await worker.fetch(new Request('http://localhost:8787' + req.url, { method: req.method, headers: Object.assign({}, req.headers, { 'cf-connecting-ip': '127.0.0.1' }), body: ['GET', 'HEAD', 'OPTIONS'].includes(req.method) ? undefined : body }), env);
  res.writeHead(r.status, Object.fromEntries(r.headers)); res.end(Buffer.from(await r.arrayBuffer()));
  if (req.url === '/chat' && req.method === 'POST') console.log('zahtev', r.status, 'poziva modela:', calls.length, 'poslednji input:', JSON.stringify(calls.at(-1)?.input).slice(0, 160));
}).listen(8787, () => console.log('worker na 8787'));
