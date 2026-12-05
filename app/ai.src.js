// ---------- AI asistent ----------
// Asistent ne računa ništa sam: alati ispod pozivaju iste funkcije kao panel i vraćaju zaokružene rezultate aktivnog scenarija.
const AI_RULES = __RULES__;
const AI_TOOLS = __TOOLS__;
const NAS_LBL = ['Borča', 'Ovča', 'Krnjača, Kotež i Reva', 'Padinska Skela', 'Kovilovo', 'Dunavac'];
const rP = x => isFinite(x) ? Math.round(x) : null;
const rPct = x => isFinite(x) ? Math.round(x * 1000) / 10 : null;
const rD = x => !isFinite(x) ? null : st.mode === 'walk' ? Math.round(x / 10) * 10 : Math.round(x * 10) / 10;
const unitTxt = () => st.mode === 'walk' ? 'm' : 'min';
const modeTxt = () => st.mode === 'walk' ? 'pešice' : 'automobilom';

function nearPlace(lon, lat) {
  const kx = Math.cos(44.87 * Math.PI / 180) * 111.32, ky = 110.54;
  let b = null;
  PLACES.forEach(([n, x, y]) => { const dx = (lon - x) * kx, dy = (lat - y) * ky, d = Math.hypot(dx, dy); if (!b || d < b.d) b = { n, dx, dy, d }; });
  if (b.d < 0.4) return b.n + ', kod oznake naselja na karti';
  const a = (Math.atan2(b.dx, b.dy) * 180 / Math.PI + 360) % 360;
  const dirs = ['severno', 'severoistočno', 'istočno', 'jugoistočno', 'južno', 'jugozapadno', 'zapadno', 'severozapadno'];
  return b.n + ', oko ' + fmt(b.d, 1) + ' km ' + dirs[Math.round(a / 45) % 8] + ' od oznake naselja na karti';
}
let hexCen = null;
function hexCentroids() {
  if (hexCen) return hexCen;
  hexCen = data.hex.features.map(f => { const r = f.geometry.coordinates[0]; let x = 0, y = 0; for (let i = 0; i < r.length - 1; i++) { x += r[i][0]; y += r[i][1]; } return [x / (r.length - 1), y / (r.length - 1)]; });
  return hexCen;
}
function topHexes(vals, n = 5) {
  const cen = hexCentroids();
  return Array.from(vals).map((v, h) => [v, h]).filter(x => x[0] >= 1).sort((a, b) => b[0] - a[0]).slice(0, n)
    .map(([v, h]) => ({ broj_ljudi: rP(v), mesto: nearPlace(cen[h][0], cen[h][1]) }));
}
function findCat(x) {
  const s = String(x == null ? '' : x).trim().toLowerCase();
  if (!s) throw new Error('Nije navedena kategorija.');
  const cs = S.meta.kategorije;
  const c = cs.find(c => c.id === s) || cs.find(c => c.naziv.toLowerCase() === s) || cs.find(c => c.naziv.toLowerCase().includes(s));
  if (!c) throw new Error('Nepoznata kategorija „' + x + '”. Dozvoljene oznake: ' + cs.map(c => c.id).join(', ') + '.');
  return c;
}
function modeOf(x) {
  const s = String(x == null ? '' : x).toLowerCase();
  if (/pe[sš]|walk|hod/.test(s)) return 'walk';
  if (/auto|car|vo[zž]/.test(s)) return 'car';
  throw new Error('Način kretanja mora biti „pesice” ili „automobil”.');
}
function byArea(dem, w, thr) {
  const a = NAS_LBL.map(() => [0, 0, 0]);
  for (let i = 0; i < S.D.n; i++) { const wi = w[i]; if (!(wi > 0)) continue; const k = S.D.nas[i], x = dem[i]; a[k][0] += wi; if (!isFinite(x)) a[k][2] += wi; else if (x <= thr) a[k][1] += wi; }
  return a.map((v, k) => ({ podrucje: NAS_LBL[k], ciljna_grupa_model: rP(v[0]), u_pragu: rP(v[1]), van_praga: rP(v[0] - v[1] - v[2]), udeo_u_pragu_posto: rPct(v[1] / v[0]) })).filter(r => r.ciljna_grupa_model > 0);
}
function paramsTxt() { const c = catObj(); return c.naziv + '; ' + GROUP[c.ciljna_grupa] + '; ' + modeTxt() + '; prag ' + thrTxt(st.thr) + (st.thr === defThr(c, st.mode) ? ' (ilustrativna podrazumevana vrednost)' : ' (zadao korisnik)') ; }
function analysisSummary(full) {
  const c = catObj(), I = S.indicators(cur.dem, wCur, st.thr);
  const o = {
    analiza: paramsTxt(),
    jezgro: { ciljna_grupa_model: rP(I.ukupno), u_pragu: rP(I.unutar), van_praga: rP(I.van), bez_veze_sa_mrezom: rP(I.nepoznato), udeo_u_pragu_posto: rPct(I.udeo), prosecna_udaljenost: rD(I.prosek), najlosijih_10_posto_dalje_od: rD(I.p90), jedinica: unitTxt() },
    broj_sadrzaja_u_analizi: cur.count,
    provera_podataka: WEAK[c.id] ? 'nedovoljno provereno: ' + WEAK[c.id] : 'samo OSM, bez potvrde zvaničnim spiskom',
  };
  if (st.own !== 'sve') o.vlasnistvo = st.own;
  if (full) {
    o.po_podrucjima = byArea(cur.dem, wCur, st.thr);
    const u3 = ['V1', 'V2', 'V3'].map(v => S.indicators(cur.dem, S.weights(c.ciljna_grupa, v, st.age), st.thr).udeo * 100), r3 = Math.max(...u3) - Math.min(...u3);
    o.provera_pretpostavke_o_stanovnistvu = r3 <= 3 ? 'stabilno' : 'zavisi od pretpostavke (razlika do ' + fmt(r3, 0) + ' procentnih poena)';
    o.mesta_sa_najvise_ljudi_van_praga = topHexes(hexC);
  }
  return o;
}
function locSummary() {
  const m = k => k.metrics ? {
    dodatno_u_pragu_samostalno: rP(k.metrics.dodatno_samostalno), dodatno_uz_prethodne_lokacije: rP(k.metrics.dodatno_uz_prethodne),
    smanjenje_prosecne_udaljenosti: rD(k.metrics.smanjenje_prosecne_udaljenosti), najlosijih_10_posto_pre: rD(k.metrics.p90_pre), najlosijih_10_posto_posle: rD(k.metrics.p90_posle),
    vec_pokriveno_u_dometu_posto: rPct(k.metrics.preklapanje), provera_pretpostavke_o_stanovnistvu: stabTxt(k.metrics.stabilnost_V1_V2_V3),
  } : {};
  const J = st.jointRes;
  return {
    lokacije: st.cands.map((k, i) => Object.assign({ broj: i + 1, izvor: k.src === 'sistem' ? 'predlog sistema' : 'postavio korisnik', mesto: nearPlace(k.lon, k.lat), lon: +k.lon.toFixed(5), lat: +k.lat.toFixed(5) }, m(k))),
    zajednicki_efekat: J ? { udeo_u_pragu_pre_posto: rPct(J.pre), udeo_u_pragu_posle_posto: rPct(J.posle), dodatno_u_pragu_zajedno: rP(J.joint), zbir_samostalnih_efekata: rP(J.sum) } : null,
  };
}
const hist = [];
function pushHistory() {
  if (!S || !cur || !wCur) return;
  const I = S.indicators(cur.dem, wCur, st.thr);
  const key = [st.cat, st.mode, st.thr, st.variant, st.own, st.age].join('|') + '|' + st.cands.map(k => k.src[0] + k.lon.toFixed(4) + k.lat.toFixed(4)).join(',');
  const e = { key, analiza: paramsTxt(), udeo_u_pragu_posto: rPct(I.udeo), u_pragu: rP(I.unutar), prosecna_udaljenost: rD(I.prosek), jedinica: unitTxt(),
    lokacije: st.cands.map((k, i) => ({ broj: i + 1, izvor: k.src === 'sistem' ? 'predlog sistema' : 'postavio korisnik', mesto: nearPlace(k.lon, k.lat), dodatno_uz_prethodne: k.metrics ? rP(k.metrics.dodatno_uz_prethodne) : null })),
    zajednicki_efekat: st.jointRes ? rP(st.jointRes.joint) : null };
  if (hist.length && hist[hist.length - 1].key === key) hist[hist.length - 1] = e; else hist.push(e);
  while (hist.length > 8) hist.shift();
}
function areaMask(name) {
  const n = String(name || 'jezgro').toLowerCase(), m = new Uint8Array(S.D.n);
  if (/ozna|zona/.test(n)) {
    if (!st.zone) throw new Error('Korisnik nije označio zonu na karti. Zamoli ga da u kartici „Označena zona” klikne „Označi zonu” i dva ugla pravougaonika.');
    const [x0, y0, x1, y1] = st.zone;
    for (let i = 0; i < S.D.n; i++) { const lo = data.bLon[i], la = data.bLat[i]; if (S.D.core[i] && lo >= x0 && lo <= x1 && la >= y0 && la <= y1) m[i] = 1; }
    return { m, label: 'zona koju je korisnik označio na karti' };
  }
  if (n === 'jezgro' || /cel|ceo|sve/.test(n)) { for (let i = 0; i < S.D.n; i++) m[i] = S.D.core[i]; return { m, label: 'celo jezgro (Borča, Ovča, Krnjača, Kotež i Reva)' }; }
  const k = /bor/.test(n) ? 0 : /ov[cč]/.test(n) ? 1 : /krnj|kote|rev/.test(n) ? 2 : -1;
  if (k < 0) throw new Error('Nepoznato područje. Dozvoljeno: jezgro, Borča, Ovča, „Krnjača, Kotež i Reva” ili oznacena_zona.');
  for (let i = 0; i < S.D.n; i++) if (S.D.core[i] && S.D.nas[i] === k) m[i] = 1;
  return { m, label: NAS_LBL[k] + (k === 2 ? ' (ova tri dela nemaju zasebne granice u podacima, pa se analiziraju zajedno)' : '') };
}
function showTab(id) { const b = document.querySelector('.tabs [aria-controls="' + id + '"]'); if (b) b.click(); }

const TOOL_IMPL = {
  postavi_analizu(a) {
    const c = findCat(a.kategorija), mode = modeOf(a.nacin);
    if (mode === 'walk' && !c.prag_pesacenje_m) throw new Error('Za kategoriju „' + c.naziv + '” pešačka analiza nije definisana. Koristi automobil.');
    let thr = null;
    if (a.prag != null && a.prag !== '') {
      thr = Number(a.prag); const r = mode === 'walk' ? [100, 4000] : [1, 30];
      if (!(thr >= r[0] && thr <= r[1])) throw new Error('Prag mora biti između ' + r[0] + ' i ' + r[1] + (mode === 'walk' ? ' m.' : ' min.'));
    }
    const own = a.vlasnistvo ? String(a.vlasnistvo) : 'sve';
    if (!['sve', 'javno', 'privatno'].includes(own)) throw new Error('Vlasništvo mora biti sve, javno ili privatno.');
    st.cat = c.id; st.mode = mode; st.thr = thr; st.own = own;
    syncControls(); exitMulti(); recompute();
    return analysisSummary(true);
  },
  async predlozi_lokacije(a) {
    if (!st.cat) throw new Error('Nije izabrana kategorija. Prvo postavi analizu.');
    const k = Math.max(1, Math.min(5, Math.round(Number(a.broj) || 1))), cilj = a.cilj === 'najlosiji' ? 'najlosiji' : 'pokrivenost';
    if (st.multi) { exitMulti(); recompute(); }
    $('#k').value = String(k); $('#obj').value = cilj; showTab('p-loc');
    await suggest();
    const out = Object.assign({ analiza: paramsTxt(), cilj: cilj === 'najlosiji' ? 'prednost najlošije opsluženima' : 'najviše novih ljudi u pragu' }, locSummary());
    if (!st.cands.some(c => c.src === 'sistem')) out.napomena = 'Nijedna lokacija ne poboljšava izabrani cilj.';
    return out;
  },
  stanje_scenarija() {
    if (!cur) return { aktivna_analiza: 'kategorija nije izabrana', istorija_od_starijeg_ka_novijem: hist.slice(-6).map(({ key, ...r }) => r) };
    const z = st.zone && st.zoneRes ? st.zoneRes.slice(0, 6).map(r => ({ kategorija: S.cats[r.kategorija].naziv, udeo_u_pragu_posto: rPct(r.udeo_u_pragu), nedovoljno_provereno: r.nedovoljno_provereno })) : null;
    return Object.assign({ aktivna_analiza: analysisSummary(false) }, locSummary(), {
      oznacena_zona: st.zone ? { postoji: true, najslabije_kategorije: z } : null,
      zajednicki_pregled_ukljucen: st.multi,
      istorija_od_starijeg_ka_novijem: hist.slice(-6).map(({ key, ...r }) => r),
    });
  },
  analiziraj_podrucje(a) {
    const { m, label } = areaMask(a.podrucje), set = ['javno', 'komercijalno'].includes(a.skup) ? a.skup : 'sve';
    const res = areaCats(m).filter(r => set === 'sve' || r.c.tip === set);
    const wt = S.weights('ukupno', st.variant, st.age); let pop = 0; for (let i = 0; i < S.D.n; i++) if (m[i]) pop += wt[i];
    if (/ozna|zona/.test(String(a.podrucje).toLowerCase())) { showTab('p-zone'); zoneResult(st.zone); }
    return {
      podrucje: label, nacin: modeTxt(), stanovnika_model: rP(pop),
      kategorije_od_najslabije: res.map(r => ({ kategorija: r.c.naziv, ciljna_grupa: GROUP[r.c.ciljna_grupa], prag: fmt(r.thr) + ' ' + unitTxt(), udeo_u_pragu_posto: rPct(r.s), van_praga: rP(r.W0 - r.inn), nedovoljno_provereno: r.weak })),
    };
  },
  uporedi_kategorije_za_lokaciju(a) {
    const n = Math.round(Number(a.lokacija)), k = st.cands[n - 1];
    if (!k) throw new Error(st.cands.length ? 'Na karti postoje lokacije 1 do ' + st.cands.length + '.' : 'Na karti nema lokacija. Korisnik može da postavi lokaciju klikom (kartica „Nove lokacije”) ili da zatraži predlog.');
    const cats = (Array.isArray(a.kategorije) ? a.kategorije : [a.kategorije]).slice(0, 6).map(findCat), spec = candSpec(k);
    return {
      lokacija: { broj: n, izvor: k.src === 'sistem' ? 'predlog sistema' : 'postavio korisnik', mesto: nearPlace(k.lon, k.lat) }, nacin: modeTxt(),
      rezultati: cats.map(c => {
        const thr = c.id === st.cat ? st.thr : defThr(c, st.mode);
        if (!thr) return { kategorija: c.naziv, napomena: 'nema praga za ovaj način kretanja' };
        const r = S.current(c.id, st.mode, 'sve'), w = S.weights(c.ciljna_grupa, st.variant, st.age), I0 = S.indicators(r.dem, w, thr);
        const e = S.effect(S.candidateList(spec, st.mode, thr * 2.5), r.dem, w, thr);
        return { kategorija: c.naziv, ciljna_grupa: GROUP[c.ciljna_grupa], prag: fmt(thr) + ' ' + unitTxt(), udeo_u_pragu_pre_posto: rPct(I0.udeo), udeo_u_pragu_posle_posto: rPct((I0.unutar + e.dodatno) / I0.ukupno),
          dodatno_u_pragu: rP(e.dodatno), vec_pokriveno_u_dometu_posto: rPct(e.preklapanje), smanjenje_prosecne_udaljenosti: rD(e.smanjenje / I0.ukupno), postojecih_sadrzaja_u_analizi: r.count, nedovoljno_provereno: !!WEAK[c.id] || r.count === 0 };
      }),
    };
  },
  pregled_vise_kategorija(a) {
    const set = ['javno', 'komercijalno', 'sve'].includes(a.skup) ? a.skup : 'javno';
    st.mset = set; $('#mset').value = set; st.mweak = !!a.ukljuci_nedovoljno_proverene; $('#mweak').checked = st.mweak; renderWeights();
    st.multi = true; $('#btnMulti').setAttribute('aria-pressed', true); $('#btnMulti').textContent = 'Nazad na jednu kategoriju'; showTab('p-multi');
    paintMulti();
    const R = st.multiRes, d = R.udeo_stanovnistva_po_broju_van_praga;
    return {
      skup: set, nacin: modeTxt(), napomena: 'Svaka kategorija je svedena na isti kriterijum: ispunjava ili ne ispunjava svoj podrazumevani prag.',
      ukljucene_kategorije: R.kategorije.map(id => S.cats[id].naziv),
      udeo_stanovnistva_po_broju_kategorija_van_praga_posto: { nijedna: rPct(d[0]), jedna: rPct(d[1]), dve: rPct(d[2]), tri_ili_cetiri: rPct(d[3]), pet_i_vise: rPct(d[4]) },
      po_podrucjima_udeo_sa_tri_ili_vise_van_praga_posto: multiExtra.poNas,
      mesta_sa_najvise_ljudi_kojima_nedostaju_tri_ili_vise: topHexes(multiExtra.hex3),
    };
  },
};
const TOOL_STEP = {
  postavi_analizu: () => 'Analiza: ' + catObj().naziv.toLowerCase() + ', ' + modeTxt() + ', prag ' + thrTxt(st.thr),
  predlozi_lokacije: () => 'Predlog lokacija: ' + st.cands.filter(c => c.src === 'sistem').length + ' na karti',
  stanje_scenarija: () => 'Pročitano stanje scenarija',
  analiziraj_podrucje: a => 'Analiza područja: ' + (/ozna|zona/.test(String(a.podrucje).toLowerCase()) ? 'označena zona' : a.podrucje || 'jezgro'),
  uporedi_kategorije_za_lokaciju: a => 'Poređenje namena za lokaciju ' + a.lokacija,
  pregled_vise_kategorija: () => 'Zajednički pregled više kategorija',
};
async function runTool(name, input, ui) {
  const f = TOOL_IMPL[name]; if (!f) throw new Error('Nepoznat alat: ' + name);
  const a = input && typeof input === 'object' ? input : {};
  const s = ui && ui.step('Računam…');
  await new Promise(r => setTimeout(r, 20));
  try { const out = await f(a); if (s) s.done(TOOL_STEP[name](a)); return out; }
  catch (e) { if (s) s.fail(e.message); throw e; }
}
function aiContext() {
  let t = 'STANJE STRANICE (iz aplikacije, u trenutku pitanja)\n';
  if (cur) { const I = S.indicators(cur.dem, wCur, st.thr); t += 'Aktivna analiza: ' + paramsTxt() + '.\nJezgro: u pragu ' + fmt(I.unutar) + ' od ' + fmt(I.ukupno) + ' (' + pct(I.udeo) + ').\n'; }
  else t += 'Aktivna analiza: kategorija još nije izabrana; karta je neutralna.\n';
  t += 'Lokacije na karti: ' + (st.cands.length ? st.cands.map((k, i) => (i + 1) + ' (' + (k.src === 'sistem' ? 'predlog sistema' : 'postavio korisnik') + ', ' + nearPlace(k.lon, k.lat) + ')').join('; ') : 'nema') + '.\n';
  t += 'Označena zona: ' + (st.zone ? 'postoji' : 'nema') + '. Zajednički pregled više kategorija: ' + (st.multi ? 'uključen' : 'isključen') + '.\n\n';
  t += 'KATEGORIJE (oznaka: naziv; ciljna grupa; prag pešice; prag automobilom; primarni način; provera podataka)\n';
  t += S.meta.kategorije.map(k => k.id + ': ' + k.naziv + '; ' + GROUP[k.ciljna_grupa] + '; ' + (k.prag_pesacenje_m ? fmt(k.prag_pesacenje_m) + ' m' : 'nema') + '; ' + fmt(k.prag_automobil_min) + ' min; ' + (k.primarni_nacin === 'automobil' ? 'automobil' : 'pešice') + '; ' + (WEAK[k.id] || !S.facilities(k.id, 'sve').length ? 'nedovoljno provereno' : 'samo OSM')).join('\n');
  t += '\n\nPODRUČJA: jezgro; Borča; Ovča; Krnjača, Kotež i Reva (zajedno, nemaju zasebne granice u podacima); oznacena_zona (samo ako postoji).';
  return t;
}

// ---------- dobavljači modela ----------
const AI = { kind: null, sample: null, endpoint: null, prev: null, busy: false, ctl: null, turns: [], last: null };
async function detectAI() {
  try {
    if (window.claude && typeof window.claude.use === 'function') {
      const s = await window.claude.use('sample');
      if (s) { const lim = await s.limits().catch(() => null); if (lim && lim.tools) { AI.kind = 'claude'; AI.sample = s; return; } }
    }
  } catch (e) { }
  if (window.claude) { AI.kind = null; return; }  // u Claude prikazu nema spoljnog servera
  try {
    const r = await fetch('ai-config.json', { cache: 'no-store' });
    if (r.ok) { const c = await r.json(); if (c && typeof c.endpoint === 'string' && /^(https:\/\/|http:\/\/(localhost|127\.0\.0\.1)(:\d+)?\/)/.test(c.endpoint)) { AI.kind = 'openai'; AI.endpoint = c.endpoint; return; } }
  } catch (e) { }
  AI.kind = null;
}
async function askClaude(q, ui) {
  const turns = [{ role: 'user', content: AI_RULES + '\n\n' + aiContext() }].concat(AI.turns.slice(-6), [{ role: 'user', content: q }]);
  const tools = AI_TOOLS.map(t => ({ name: t.name, description: t.description, inputSchema: t.parameters, execute: input => runTool(t.name, input, ui) }));
  const r = await AI.sample(turns, { tools, signal: AI.ctl.signal, modelTier: $('#aiDeep').checked ? 'default' : 'quick', onText: ({ text }) => ui.text(text) });
  return { text: r.text, truncated: r.truncated };
}
async function askOpenAI(q, ui) {
  let input = [{ role: 'user', content: q }];
  for (let round = 0; round < 6; round++) {
    const r = await fetch(AI.endpoint, { method: 'POST', headers: { 'content-type': 'application/json' }, signal: AI.ctl.signal,
      body: JSON.stringify({ previous_response_id: AI.prev, input, context: aiContext() }) });
    let j = null; try { j = await r.json(); } catch (e) { }
    if (!r.ok || !j) throw { code: (j && j.code) || 'server', message: (j && j.message) || 'Server asistenta je vratio grešku ' + r.status + '.' };
    AI.prev = j.id;
    if (!j.calls || !j.calls.length) { ui.text(j.text || ''); return { text: j.text || '', truncated: !!j.truncated }; }
    input = [];
    for (const c of j.calls) {
      let args = {}; try { args = JSON.parse(c.arguments || '{}'); } catch (e) { }
      let out; try { out = await runTool(c.name, args, ui); } catch (e) { out = { greska: e.message }; }
      input.push({ type: 'function_call_output', call_id: c.call_id, output: JSON.stringify(out) });
    }
  }
  throw { code: 'rounds', message: 'Pitanje je zahtevalo previše koraka. Postavi uže pitanje.' };
}
const AI_ERR = {
  not_granted: 'Asistent nije odobren u ovom prikazu.', sampling_disabled: 'Claude nije dostupan za ovaj nalog.', rate_limited: 'Dostignuto je ograničenje upotrebe. Pokušaj kasnije.',
  session_expired: 'Prijava je istekla. Prijavi se ponovo.', refused: 'Asistent je odbio ovaj zahtev. Preformuliši pitanje.', empty_completion: 'Asistent nije vratio odgovor. Postavi kraće pitanje.',
  prompt_too_large: 'Razgovor je predugačak. Započni novi razgovor.', tools_unavailable: 'U ovom prikazu asistent ne može da koristi funkcije aplikacije.',
  budget: 'Dnevni limit potrošnje za javni demo je dostignut. Pokušaj sutra.', rate: 'Previše zahteva sa ove adrese. Pokušaj kasnije.',
};

// ---------- prozor za razgovor ----------
const bold = s => s.replace(/\*\*(.+?)\*\*/g, '<b>$1</b>');
function mdLite(t) {
  let h = '', list = false;
  esc(t).split('\n').forEach(l => {
    const m = l.match(/^\s*(\d+)[.)]\s+(.*)$/);
    if (m) { if (!list) { h += '<ol start="' + (+m[1]) + '">'; list = true; } h += '<li>' + bold(m[2]) + '</li>'; return; }
    if (list) { h += '</ol>'; list = false; }
    if (l.trim()) h += '<p>' + bold(l.replace(/^#+\s*/, '')) + '</p>';
  });
  return h + (list ? '</ol>' : '');
}
function addMsg(cls) { const d = document.createElement('div'); d.className = 'msg ' + cls; $('#aiLog').append(d); $('#aiLog').scrollTop = 1e9; return d; }
function aiUI(box) {
  const steps = document.createElement('ol'); steps.className = 'steps'; const body = document.createElement('div'); body.className = 'ans'; body.textContent = 'Razmišljam…';
  box.append(steps, body);
  return {
    step(t) { const li = document.createElement('li'); li.textContent = t; steps.append(li); $('#aiLog').scrollTop = 1e9; return { done: x => { li.textContent = x; li.className = 'ok'; }, fail: x => { li.textContent = 'Nije uspelo: ' + x; li.className = 'bad'; } }; },
    text(t) { body.innerHTML = mdLite(t); $('#aiLog').scrollTop = 1e9; },
    note(t) { const n = document.createElement('div'); n.className = 'note'; n.textContent = t; box.append(n); },
  };
}
async function aiAsk(q) {
  q = String(q || '').trim(); if (!q || AI.busy || !AI.kind || !S) return;
  if (q.length > 1500) q = q.slice(0, 1500);
  AI.busy = true; AI.ctl = new AbortController();
  $('#aiSend').disabled = true; $('#aiStop').hidden = false; $('#aiQ').value = ''; $('#aiEx').hidden = true;
  addMsg('u').textContent = q;
  const ui = aiUI(addMsg('a'));
  try {
    const r = AI.kind === 'claude' ? await askClaude(q, ui) : await askOpenAI(q, ui);
    if (r.truncated) ui.note('Odgovor je skraćen. Postavi uže pitanje.');
    AI.turns.push({ role: 'user', content: q }, { role: 'assistant', content: r.text });
    AI.last = { pitanje: q, odgovor: r.text, model: AI.kind === 'claude' ? 'Claude' : 'OpenAI' };
  } catch (e) {
    const code = e && e.code, partial = e && e.text;
    if (partial) ui.text(partial); else ui.text('');
    if (code === 'cancelled' || (e && e.name === 'AbortError')) ui.note('Zaustavljeno.');
    else ui.note(AI_ERR[code] || (e && e.message) || 'Asistent trenutno nije dostupan.');
    if (code === 'not_granted' || code === 'sampling_disabled' || code === 'tools_unavailable') { AI.kind = null; aiPanelState(); }
  } finally {
    AI.busy = false; $('#aiSend').disabled = !AI.kind; $('#aiStop').hidden = true;
  }
}
const AI_EXAMPLES = ['Koji delovi područja imaju slabu dostupnost osnovnim školama?', 'Gde bi nova srednja škola najviše pomogla mladima?', 'Šta najviše nedostaje u Ovči?', 'Pronađi tri lokacije za supermarkete koje najviše povećavaju pokrivenost.', 'Gde istovremeno nedostaje više javnih usluga?', 'Objasni zašto se predlog promenio.', 'Napiši obrazloženje za aktivni scenario.'];
function aiPanelState() {
  const k = AI.kind;
  $('#aiProv').textContent = k === 'claude' ? 'Claude, preko tvog Claude naloga' : k === 'openai' ? 'OpenAI, preko servera projekta' : 'nije povezan';
  $('#aiDeepWrap').hidden = k !== 'claude';
  $('#aiForm').hidden = !k; $('#aiEx').hidden = !k || AI.turns.length > 0;
  $('#aiOff').hidden = !!k;
}
function aiInit() {
  $('#aiEx').innerHTML = AI_EXAMPLES.map((q, i) => '<button type="button" class="ex" data-ex="' + i + '">' + esc(q) + '</button>').join('');
  $$('[data-ex]').forEach(b => b.addEventListener('click', () => aiAsk(AI_EXAMPLES[+b.dataset.ex])));
  const openAi = o => { $('#ai').hidden = !o; $('#btnAi').setAttribute('aria-expanded', o); document.querySelector('.mapwrap').classList.toggle('aiopen', o); if (o && !$('#aiForm').hidden) $('#aiQ').focus(); };
  $('#btnAi').addEventListener('click', () => openAi($('#ai').hidden));
  $('#aiClose').addEventListener('click', () => openAi(false));
  $('#aiForm').addEventListener('submit', e => { e.preventDefault(); aiAsk($('#aiQ').value); });
  $('#aiQ').addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); aiAsk($('#aiQ').value); } });
  $('#aiStop').addEventListener('click', () => AI.ctl && AI.ctl.abort());
  $('#aiNew').addEventListener('click', () => { if (AI.busy) return; AI.turns = []; AI.prev = null; AI.last = null; $('#aiLog').innerHTML = ''; aiPanelState(); });
  aiPanelState();
  detectAI().then(aiPanelState);
}
window.planerAI = { alati: TOOL_IMPL, kontekst: () => aiContext(), pitaj: q => aiAsk(q), stanje: () => ({ kind: AI.kind, busy: AI.busy }) };
