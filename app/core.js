/* Računsko jezgro planera: grafovi, Dijkstra, potražnja, pokazatelji, kandidati.
   Bez DOM-a, da bi moglo da se testira i van pregledača. */
var Planer = (function () {
  'use strict';
  function b64buf(s) {
    if (typeof atob === 'function') {
      var bin = atob(s), n = bin.length, u = new Uint8Array(n);
      for (var i = 0; i < n; i++) u[i] = bin.charCodeAt(i);
      return u.buffer;
    }
    var B = Buffer.from(s, 'base64'); return B.buffer.slice(B.byteOffset, B.byteOffset + B.length);
  }
  function graph(buf, directed) {
    var h = new Uint32Array(buf, 0, 2), n = h[0], m = h[1], o = 8;
    var ll = new Float32Array(buf, o, 2 * n); o += 8 * n;
    var u = new Int32Array(buf, o, m); o += 4 * m;
    var v = new Int32Array(buf, o, m); o += 4 * m;
    var w = new Float32Array(buf, o, m);
    var G = { n: n, m: m, ll: ll, u: u, v: v, w: w, directed: directed };
    // CSR: za pešačenje neusmeren; za automobil obrnut (od cilja ka izvorima vožnje)
    var deg = new Int32Array(n + 1), i;
    for (i = 0; i < m; i++) { if (directed) deg[v[i] + 1]++; else { deg[u[i] + 1]++; deg[v[i] + 1]++; } }
    for (i = 0; i < n; i++) deg[i + 1] += deg[i];
    var tot = deg[n], adj = new Int32Array(tot), aw = new Float32Array(tot), ae = new Int32Array(tot), fill = deg.slice(0, n);
    for (i = 0; i < m; i++) {
      if (directed) { var p = fill[v[i]]++; adj[p] = u[i]; aw[p] = w[i]; ae[p] = i; }
      else {
        var a = fill[u[i]]++; adj[a] = v[i]; aw[a] = w[i]; ae[a] = i;
        var b = fill[v[i]]++; adj[b] = u[i]; aw[b] = w[i]; ae[b] = i;
      }
    }
    G.off = deg; G.adj = adj; G.aw = aw; G.ae = ae;
    G.dist = new Float64Array(n); G.heapI = new Int32Array(tot + 4 * n + 65536); G.heapK = new Float64Array(tot + 4 * n + 65536);
    G.reached = new Int32Array(n);
    return G;
  }
  // Dijkstra sa binarnim heap-om; init: niz [čvor, početna vrednost]; vraća broj dosegnutih čvorova
  function dijkstra(G, init, limit, out) {
    var d = out || G.dist, n = G.n, i;
    d.fill(Infinity);
    var hi = G.heapI, hk = G.heapK, size = 0, nr = 0;
    function push(x, k) {
      var j = size++; hi[j] = x; hk[j] = k;
      while (j > 0) { var p = (j - 1) >> 1; if (hk[p] <= k) break; hi[j] = hi[p]; hk[j] = hk[p]; j = p; }
      hi[j] = x; hk[j] = k;
    }
    function pop() {
      var top = hi[0], last = --size; if (size === 0) return top;
      var x = hi[last], k = hk[last], j = 0;
      while (true) {
        var c = 2 * j + 1; if (c >= size) break;
        if (c + 1 < size && hk[c + 1] < hk[c]) c++;
        if (hk[c] >= k) break;
        hi[j] = hi[c]; hk[j] = hk[c]; j = c;
      }
      hi[j] = x; hk[j] = k; return top;
    }
    for (i = 0; i < init.length; i += 2) {
      var x0 = init[i], k0 = init[i + 1];
      if (k0 < d[x0]) { d[x0] = k0; push(x0, k0); }
    }
    var off = G.off, adj = G.adj, aw = G.aw;
    while (size > 0) {
      var kk = hk[0], x = pop();
      if (kk > d[x]) continue;
      G.reached[nr++] = x;
      if (kk > limit) continue;
      for (var e = off[x], E = off[x + 1]; e < E; e++) {
        var y = adj[e], nk = kk + aw[e];
        if (nk < d[y] && nk <= limit * 1.0001) { d[y] = nk; push(y, nk); }
      }
    }
    return nr;
  }
  function demand(buf, nd, order) {
    var o = 4, D = { n: nd }, types = { edge: Int32Array, cnode: Int32Array, hex: Int32Array, nas: Uint8Array, kol: Uint8Array, core: Uint8Array, iso: Uint8Array };
    order.forEach(function (k) { var T = types[k] || Float32Array; D[k] = new T(buf, o, nd); o += nd * T.BYTES_PER_ELEMENT; });
    return D;
  }
  function csrIndex(keys, nkeys) {
    var off = new Int32Array(nkeys + 1), i, n = keys.length;
    for (i = 0; i < n; i++) if (keys[i] >= 0) off[keys[i] + 1]++;
    for (i = 0; i < nkeys; i++) off[i + 1] += off[i];
    var idx = new Int32Array(off[nkeys]), f = off.slice(0, nkeys);
    for (i = 0; i < n; i++) if (keys[i] >= 0) idx[f[keys[i]]++] = i;
    return { off: off, idx: idx };
  }
  function create(data) {
    var meta = data.meta, W = graph(b64buf(data.walk.b64), false), C = graph(b64buf(data.car.b64), true);
    var D = demand(b64buf(data.demand.b64), meta.n_demand, meta.demand_order);
    var F = data.facilities, nd = D.n;
    var edgeDem = csrIndex(D.edge, W.m), nodeDem = csrIndex(D.cnode, C.n);
    var cats = {}; meta.kategorije.forEach(function (c) { cats[c.id] = c; });
    var S = { meta: meta, W: W, C: C, D: D, F: F, cats: cats, edgeDem: edgeDem, nodeDem: nodeDem, cache: {} };

    S.facilities = function (cat, own) {
      return F.filter(function (f) { return f.k === cat && (own === 'sve' || f.o === own); });
    };
    // trenutna udaljenost (m) ili vreme (min) za svaku zgradu potražnje
    S.current = function (cat, mode, own) {
      var key = cat + '|' + mode + '|' + own;
      if (S.cache[key]) return S.cache[key];
      var fs = S.facilities(cat, own), res = { node: null, dem: new Float32Array(nd).fill(Infinity), count: fs.length };
      if (!fs.length) { S.cache[key] = res; return res; }
      var init = [], same = {}, i;
      if (mode === 'walk') {
        fs.forEach(function (f) {
          f.w.forEach(function (a) {
            var e = a[0], ou = a[1], ov = a[2], pp = a[3];
            init.push(W.u[e], ou + pp, W.v[e], ov + pp);
            (same[e] = same[e] || []).push(ou, pp);
          });
        });
        var nr = dijkstra(W, init, 8000), d = W.dist, out = res.dem;
        for (i = 0; i < nd; i++) {
          var e = D.edge[i], best = Math.min(d[W.u[e]] + D.offu[i], d[W.v[e]] + D.offv[i]);
          var s = same[e];
          if (s) for (var j = 0; j < s.length; j += 2) { var c = Math.abs(D.offu[i] - s[j]) + s[j + 1]; if (c < best) best = c; }
          out[i] = best + D.perp[i];
        }
        res.node = new Float32Array(d);
      } else {
        fs.forEach(function (f) { f.c.forEach(function (x) { init.push(x, 0); }); });
        dijkstra(C, init, 45);
        var t = C.dist;
        for (i = 0; i < nd; i++) res.dem[i] = t[D.cnode[i]];
        res.node = new Float32Array(t);
      }
      S.cache[key] = res; return res;
    };
    // težine ciljne grupe po zgradi (samo jezgro)
    S.weights = function (group, variant, ageVar) {
      var p = D[{ V1: 'p1', V2: 'p2', V3: 'p3' }[variant]], sh = (ageVar === 'B' ? meta.udeli_B : meta.udeli)[group];
      var child = /^(deca|mladi)/.test(group), w = new Float32Array(nd);
      for (var i = 0; i < nd; i++) { if (!D.core[i]) continue; if (child && D.kol[i]) continue; w[i] = p[i] * (sh ? sh[D.nas[i]] : 1); }
      return w;
    };
    S.indicators = function (dist, w, thr) {
      var W0 = 0, inn = 0, unk = 0, sw = 0, sd = 0, i, arr = [];
      for (i = 0; i < nd; i++) {
        var wi = w[i]; if (!(wi > 0)) continue;
        W0 += wi; var x = dist[i];
        if (!isFinite(x)) { unk += wi; continue; }
        if (x <= thr) inn += wi;
        sw += wi; sd += wi * x; arr.push(i);
      }
      arr.sort(function (a, b) { return dist[a] - dist[b]; });
      var cum = 0, p90 = NaN, target = 0.9 * sw;
      for (var k = 0; k < arr.length; k++) { cum += w[arr[k]]; if (cum >= target) { p90 = dist[arr[k]]; break; } }
      return { ukupno: W0, unutar: inn, van: W0 - inn - unk, nepoznato: unk, udeo: W0 ? inn / W0 : NaN, prosek: sw ? sd / sw : NaN, p90: p90 };
    };
    // kandidat: vraća listu [indeks zgrade, udaljenost] do granice limit
    S.candWalk = function (init, same, limit) {
      var nr = dijkstra(W, init, limit), d = W.dist, out = [], stamp = S._stamp || (S._stamp = new Int32Array(W.m)), tag = (S._tag = (S._tag || 0) + 1);
      for (var r = 0; r < nr; r++) {
        var x = W.reached[r];
        for (var a = W.off[x], A = W.off[x + 1]; a < A; a++) {
          var e = W.ae[a]; if (stamp[e] === tag) continue; stamp[e] = tag;
          for (var q = edgeDem.off[e], Q = edgeDem.off[e + 1]; q < Q; q++) {
            var i = edgeDem.idx[q], best = Math.min(d[W.u[e]] + D.offu[i], d[W.v[e]] + D.offv[i]);
            if (same && same.e === e) { var c = Math.abs(D.offu[i] - same.s); if (c < best) best = c; }
            best += D.perp[i];
            if (best <= limit) out.push(i, best);
          }
        }
      }
      if (same && stamp[same.e] !== tag) {
        for (var q2 = edgeDem.off[same.e], Q2 = edgeDem.off[same.e + 1]; q2 < Q2; q2++) {
          var i2 = edgeDem.idx[q2], c2 = Math.abs(D.offu[i2] - same.s) + D.perp[i2];
          if (c2 <= limit) out.push(i2, c2);
        }
      }
      return out;
    };
    S.candCar = function (node, limit) {
      var nr = dijkstra(C, [node, 0], limit), t = C.dist, out = [];
      for (var r = 0; r < nr; r++) {
        var x = C.reached[r]; if (t[x] > limit) continue;
        for (var q = nodeDem.off[x], Q = nodeDem.off[x + 1]; q < Q; q++) out.push(nodeDem.idx[q], t[x]);
      }
      return out;
    };
    S.candidateList = function (spec, mode, limit) {
      if (mode === 'walk') {
        if (spec.edge != null) {
          var e = spec.edge, L = W.w[e], s = spec.frac * L;
          return S.candWalk([W.u[e], s, W.v[e], L - s], { e: e, s: s }, limit);
        }
        return S.candWalk([spec.wnode, 0], null, limit);
      }
      return S.candCar(spec.cnode, limit);
    };
    // efekat jednog kandidata u odnosu na zadato stanje cur
    S.effect = function (list, cur, w, thr) {
      var add = 0, red = 0, over = 0, catchW = 0, excess = 0;
      for (var k = 0; k < list.length; k += 2) {
        var i = list[k], d = list[k + 1], wi = w[i]; if (!(wi > 0)) continue;
        var c = cur[i];
        if (d <= thr) { catchW += wi; if (c <= thr) over += wi; else add += wi; }
        if (d < c) {
          var cc = isFinite(c) ? c : 3 * thr;
          red += wi * (cc - d);
          excess += wi * (Math.max(0, cc - thr) - Math.max(0, Math.min(cc, d) - thr));
        }
      }
      return { dodatno: add, smanjenje: red, preklapanje: catchW ? over / catchW : 0, obuhvat: catchW, visak: excess };
    };
    S.apply = function (list, cur) {
      var nxt = new Float32Array(cur);
      for (var k = 0; k < list.length; k += 2) if (list[k + 1] < nxt[list[k]]) nxt[list[k]] = list[k + 1];
      return nxt;
    };
    // pohlepni izbor k lokacija sa korekcijom preklapanja
    S.greedy = function (cands, k, cur, w, thr, objective) {
      var chosen = [], state = cur;
      for (var r = 0; r < k; r++) {
        var best = -1, bestV = 0, bestE = null;
        for (var c = 0; c < cands.length; c++) {
          if (chosen.indexOf(c) >= 0) continue;
          var e = S.effect(cands[c].list, state, w, thr), v = objective === 'najlosiji' ? e.visak : e.dodatno;
          if (v > bestV) { bestV = v; best = c; bestE = e; }
        }
        if (best < 0) break;
        chosen.push(best); state = S.apply(cands[best].list, state);
        cands[best].uzPrethodne = bestE;
      }
      return { chosen: chosen, state: state };
    };
    return S;
  }
  return { create: create, dijkstra: dijkstra, b64buf: b64buf };
})();
if (typeof module !== 'undefined') module.exports = Planer;
