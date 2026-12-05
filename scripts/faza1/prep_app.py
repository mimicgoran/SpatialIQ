"""Priprema podataka za veb aplikaciju (MapLibre, proračuni u pregledaču).

Izlaz u /home/claude/app/data:
  walk.bin, car.bin      uprošćeni grafovi (čvorovi, grane) kao binarni nizovi
  demand.bin             zgrade sa stanovnicima: vezivanje na mrežu, stanovništvo V1..V3, naselje, heksagon
  facilities.json        sadržaji sa pristupnim tačkama
  edges.geojson          pešačke ulice za prikaz (id = indeks grane)
  buildings.geojson      zgrade jezgra za prikaz (id = indeks potražnje ili -1)
  hex.geojson            H3 heksagoni (rezolucija 9) sa stanovništvom
  grid.geojson, water.geojson, units.geojson, meta.json
"""
import glob, json, math, struct, warnings
import numpy as np, pandas as pd, geopandas as gpd, networkx as nx, osmnx as ox, h3
from shapely.geometry import LineString, Point, mapping, box
from shapely import STRtree
from scipy.spatial import cKDTree
from pyproj import Transformer
warnings.filterwarnings('ignore')
from load_osm import load, RAW
from networks import NOFOOT, CAR, SPEED
from taxonomy import CATS, COLS

OUT = '/home/claude/out'; APP = '/home/claude/app/data'
import os; os.makedirs(APP, exist_ok=True)
to_ll = Transformer.from_crs(32634, 4326, always_xy=True).transform
U = gpd.read_file(f'{OUT}/units.gpkg')
left = U[U.kind != 'naselje (cela)']
core = left[left.name_lat.isin(['Borča', 'Ovča']) | left.name_lat.str.startswith('Beograd (Palilula) –')].union_all()
walk_area = core.buffer(3500)
disp_area = core.buffer(700)

def ll(x, y):
    lon, lat = to_ll(x, y); return [round(lon, 6), round(lat, 6)]

# ---------- grafovi ----------
def raw_graph(mode):
    files = sorted(glob.glob(f'{RAW}/highways_tile*.json')) + sorted(glob.glob(f'{RAW}/ext/highways_strip*.json'))
    if mode == 'car': files += sorted(glob.glob(f'{RAW}/ext/car_tile*.json'))
    H = load(files, as_area=False)
    H = H[H.geometry.type == 'LineString']
    for c in ['foot', 'access', 'oneway', 'junction', 'maxspeed', 'motor_vehicle', 'motorcar', 'name']:
        if c not in H: H[c] = None
    if mode == 'walk':
        H = H[H.intersects(walk_area)]
    G = nx.MultiDiGraph(crs='EPSG:32634')
    key = {}
    def nid(p):
        k = (round(p[0], 1), round(p[1], 1))
        if k not in key:
            key[k] = len(key); G.add_node(key[k], x=k[0], y=k[1])
        return key[k]
    for r in H.itertuples(index=False):
        hw = r.highway
        if mode == 'walk':
            if hw in NOFOOT or str(r.foot) in ('no', 'private'): continue
            if str(r.access) in ('no', 'private') and str(r.foot) not in ('yes', 'designated', 'permissive'): continue
        else:
            if hw not in CAR: continue
            if str(r.access) in ('no', 'private', 'agricultural', 'forestry', 'delivery'): continue
            if str(r.motor_vehicle) in ('no', 'private', 'agricultural') or str(r.motorcar) in ('no', 'private'): continue
            ms = pd.to_numeric(str(r.maxspeed).split(' ')[0], errors='coerce')
            v = ms if (np.isfinite(ms) and ms > 0) else SPEED.get(hw, 25)
            v = min(v, SPEED.get(hw, 25) * 1.2)
            ow = str(r.oneway) in ('yes', '1', 'true') or str(r.junction) == 'roundabout' or hw == 'motorway'
            rev = str(r.oneway) == '-1'
        cs = list(r.geometry.coords)
        for a, b in zip(cs[:-1], cs[1:]):
            u, w = nid(a), nid(b)
            if u == w: continue
            L = math.dist(a, b)
            if mode == 'walk':
                G.add_edge(u, w, length=L); G.add_edge(w, u, length=L)
            else:
                t = L / (v / 3.6) / 60.0
                if rev: G.add_edge(w, u, length=L, time=t)
                else:
                    G.add_edge(u, w, length=L, time=t)
                    if not ow: G.add_edge(w, u, length=L, time=t)
    return G

def simplify(G, mode):
    aggs = {'length': sum} if mode == 'walk' else {'length': sum, 'time': sum}
    S = ox.simplify_graph(G, edge_attr_aggs=aggs)
    if mode == 'walk':
        comp = max(nx.weakly_connected_components(S), key=len)
        S = S.subgraph(comp).copy()
    else:
        comp = max(nx.strongly_connected_components(S), key=len)
        S = S.subgraph(comp).copy()
    nodes = list(S.nodes)
    idx = {n: i for i, n in enumerate(nodes)}
    xy = np.array([[S.nodes[n]['x'], S.nodes[n]['y']] for n in nodes])
    E = []
    for u, v, k, d in S.edges(keys=True, data=True):
        if mode == 'walk' and u > v: continue  # neusmereno: jedna grana po paru smerova
        geom = d.get('geometry') or LineString([(S.nodes[u]['x'], S.nodes[u]['y']), (S.nodes[v]['x'], S.nodes[v]['y'])])
        E.append((idx[u], idx[v], float(d['length']), float(d.get('time', 0.0)), geom))
    return xy, E

walk_G = raw_graph('walk'); print('pešački sirovi graf', walk_G.number_of_nodes(), walk_G.number_of_edges())
wxy, wE = simplify(walk_G, 'walk'); print('pešački uprošćen: čvorova', len(wxy), 'grana', len(wE))
car_G = raw_graph('car'); print('automobilski sirovi graf', car_G.number_of_nodes(), car_G.number_of_edges())
cxy, cE = simplify(car_G, 'car'); print('automobilski uprošćen: čvorova', len(cxy), 'grana', len(cE))
del walk_G, car_G

def write_graph(path, xy, E, mode):
    n, m = len(xy), len(E)
    lonlat = np.array([to_ll(x, y) for x, y in xy], dtype=np.float64)
    u = np.array([e[0] for e in E], dtype=np.int32); v = np.array([e[1] for e in E], dtype=np.int32)
    w = np.array([e[2] if mode == 'walk' else e[3] for e in E], dtype=np.float32)
    with open(path, 'wb') as f:
        f.write(struct.pack('<II', n, m))
        f.write(lonlat.astype(np.float32).tobytes()); f.write(u.tobytes()); f.write(v.tobytes()); f.write(w.tobytes())
write_graph(f'{APP}/walk.bin', wxy, wE, 'walk')
write_graph(f'{APP}/car.bin', cxy, cE, 'car')

# ---------- vezivanje tačaka na pešačke grane ----------
wgeoms = [e[4] for e in wE]
tree = STRtree(wgeoms)
def attach_walk(pts):
    idx = tree.query_nearest(pts, all_matches=False, return_distance=False)
    ei = idx[1][np.argsort(idx[0])] if idx.ndim == 2 else idx
    res = []
    for p, k in zip(pts, ei):
        g = wgeoms[k]; s = g.project(p); L = wE[k][2]
        frac = s / g.length if g.length else 0
        res.append((int(k), float(frac * L), float((1 - frac) * L), float(p.distance(g))))
    return res
ctree = cKDTree(cxy)

# ---------- potražnja ----------
D = gpd.read_parquet(f'{OUT}/demand_access.parquet')
Bp = gpd.read_parquet(f'{OUT}/buildings_pop.parquet')[['osm_id', 'naselje']].drop_duplicates('osm_id')
D = D.merge(Bp, on='osm_id', how='left', suffixes=('', '_b'))
D = D.reset_index(drop=True)
rp = D.geometry.representative_point()
att = attach_walk(list(rp.values))
cd, ci = ctree.query(np.c_[rp.x.values, rp.y.values])
nas_codes = ['704865', '704903', '791075', '704911', '704890', '704881']
lon, lat = to_ll(rp.x.values, rp.y.values)
D['hex'] = [h3.latlng_to_cell(la, lo, 9) for la, lo in zip(lat, lon)]
hex_ids = sorted(set(D.hex)); hex_idx = {h: i for i, h in enumerate(hex_ids)}
nd = len(D)
arr = {
    'edge': np.array([a[0] for a in att], np.int32), 'offu': np.array([a[1] for a in att], np.float32),
    'offv': np.array([a[2] for a in att], np.float32), 'perp': np.array([a[3] for a in att], np.float32),
    'cnode': ci.astype(np.int32), 'csnap': cd.astype(np.float32),
    'p1': D.pop_V1.fillna(0).values.astype(np.float32), 'p2': D.pop_V2.fillna(0).values.astype(np.float32), 'p3': D.pop_V3.fillna(0).values.astype(np.float32),
    'nas': np.array([nas_codes.index(x) if x in nas_codes else 0 for x in D.naselje], np.uint8),
    'kol': D.kolektivno.astype(np.uint8).values, 'core': D.jezgro.astype(np.uint8).values,
    'hex': np.array([hex_idx[h] for h in D.hex], np.int32),
    'iso': D.izolovano_walk.astype(np.uint8).values,
}
order = ['edge', 'offu', 'offv', 'perp', 'cnode', 'csnap', 'p1', 'p2', 'p3', 'hex', 'nas', 'kol', 'core', 'iso']
with open(f'{APP}/demand.bin', 'wb') as f:
    f.write(struct.pack('<I', nd))
    for k in order: f.write(arr[k].tobytes())
print('potražnja:', nd, 'zgrada; heksagona', len(hex_ids))

# ---------- heksagoni ----------
feats = []
for h in hex_ids:
    b = h3.cell_to_boundary(h)
    ring = [[round(lo, 6), round(la, 6)] for la, lo in b]; ring.append(ring[0])
    feats.append({'type': 'Feature', 'id': hex_idx[h], 'properties': {'i': hex_idx[h]}, 'geometry': {'type': 'Polygon', 'coordinates': [ring]}})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(f'{APP}/hex.geojson', 'w'), separators=(',', ':'))

# ---------- ulice za prikaz ----------
feats = []; walk_node_show = set()
for k, (u, v, L, t, g) in enumerate(wE):
    if not g.intersects(disp_area): continue
    gs = g.simplify(1.0)
    feats.append({'type': 'Feature', 'id': k, 'properties': {'i': k}, 'geometry': {'type': 'LineString', 'coordinates': [ll(x, y) for x, y in gs.coords]}})
    walk_node_show.update([u, v])
json.dump({'type': 'FeatureCollection', 'features': feats}, open(f'{APP}/edges.geojson', 'w'), separators=(',', ':'))
print('ulica za prikaz:', len(feats))
# pešački čvor -> najbliži automobilski čvor (za bojenje ulica u režimu automobila)
wn = np.array(sorted(walk_node_show))
dd, ii = ctree.query(wxy[wn])
w2c = np.full(len(wxy), -1, np.int32); w2c[wn] = np.where(dd < 150, ii, -1)
with open(f'{APP}/w2c.bin', 'wb') as f: f.write(w2c.tobytes())

# ---------- zgrade za prikaz ----------
Ball = gpd.read_parquet(f'{OUT}/buildings_pop.parquet')
Ball = Ball[Ball.geometry.representative_point().within(core)]
did = pd.Series(np.arange(nd), index=D.osm_id.values)
did = did[~did.index.duplicated()]
feats = []
for r in Ball.itertuples(index=False):
    g = r.geometry.simplify(0.5)
    if g.geom_type == 'MultiPolygon': g = max(g.geoms, key=lambda x: x.area)
    i = int(did.get(r.osm_id, -1))
    cls = {'stambena': 1, 'stambena_verovatno': 1, 'kolektivno': 3, 'pomocna': 2, 'nestambena': 0}.get(r.klasa, 0)
    feats.append({'type': 'Feature', 'id': i if i >= 0 else 1000000 + len(feats), 'properties': {'d': i, 'c': cls},
                  'geometry': {'type': 'Polygon', 'coordinates': [[ll(x, y) for x, y in g.exterior.coords]]}})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(f'{APP}/buildings.geojson', 'w'), separators=(',', ':'))
print('zgrada za prikaz:', len(feats))

# ---------- sadržaji ----------
F = gpd.read_file(f'{OUT}/facilities.gpkg')
F = F[F.status_rada != 'van upotrebe']
car_box = box(*gpd.GeoSeries([box(20.22, 44.74, 20.74, 45.04)], crs=4326).to_crs(32634).total_bounds)
F = F[F.intersects(car_box)].reset_index(drop=True)
walk_box = walk_area
out = []
for r in F.itertuples(index=False):
    g = r.geometry
    if g.geom_type == 'Point':
        pts = [g]
    else:
        ring = g.exterior if g.geom_type == 'Polygon' else max(g.geoms, key=lambda x: x.area).exterior
        n = max(4, int(ring.length // 30)); pts = [ring.interpolate(i / n, normalized=True) for i in range(n)]
    wa = []
    if g.intersects(walk_box):
        a = attach_walk(pts)
        best = {}
        for k, ou, ov, pp in a:
            if pp > 60 and g.geom_type != 'Point': continue
            if k not in best or pp < best[k][2]: best[k] = (ou, ov, pp)
        if not best:
            k, ou, ov, pp = attach_walk([g.representative_point()])[0]; best[k] = (ou, ov, pp)
        wa = [[k, round(v[0], 1), round(v[1], 1), round(v[2], 1)] for k, v in best.items()]
    cdist, cidx = ctree.query(np.array([[p.x, p.y] for p in pts]))
    ca = sorted(set(int(i) for i, d in zip(cidx, cdist) if d < 300)) or [int(cidx[np.argmin(cdist)])]
    p = g.representative_point()
    out.append({'k': r.kategorija, 'n': r.name if isinstance(r.name, str) else '', 'o': r.vlasnistvo, 'z': r.zona,
                'id': r.sid, 'll': ll(p.x, p.y), 'w': wa, 'c': ca[:8]})
json.dump(out, open(f'{APP}/facilities.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print('sadržaja:', len(out))

# ---------- ostali slojevi ----------
G1 = gpd.read_file(f'{OUT}/grid.gpkg'); G1 = G1[G1.intersects(core.buffer(500))].to_crs(4326)
G1[['grd', 'pop', 'pop_s', 'hh', 'dw', 'geometry']].to_file(f'{APP}/grid.geojson', driver='GeoJSON', COORDINATE_PRECISION=6)
W = gpd.read_file(f'{OUT}/water.gpkg').to_crs(32634)
W['geometry'] = W.geometry.simplify(15).intersection(core.buffer(9000))
W.to_crs(4326).to_file(f'{APP}/water.geojson', driver='GeoJSON', COORDINATE_PRECISION=5)
uu = left[left.name_lat.isin(['Borča', 'Ovča', 'Padinska Skela', 'Kovilovo']) | left.name_lat.str.startswith('Beograd (Palilula) –')].copy()
uu['naziv'] = uu.name_lat.str.replace(r'Beograd \(Palilula\) –.*', 'Krnjača, Kotež i Reva', regex=True)
core_g = gpd.GeoDataFrame({'naziv': ['Jezgro obuhvata']}, geometry=[core], crs=U.crs)
pd.concat([uu[['naziv', 'geometry']], core_g]).to_crs(4326).to_file(f'{APP}/units.geojson', driver='GeoJSON', COORDINATE_PRECISION=6)

age = pd.read_csv(f'{OUT}/age_shares.csv', dtype={'IDTer': str}).set_index('IDTer')
T = pd.DataFrame(CATS, columns=COLS)
params = json.load(open(f'{OUT}/population_params.json'))
meta = {
    'naselja': nas_codes, 'naselja_nazivi': ['Borča', 'Ovča', 'Beograd (Palilula), leva obala', 'Padinska Skela', 'Kovilovo', 'Dunavac'],
    'udeli': {g: [float(age.at[c, g]) if c in age.index else 1.0 for c in nas_codes] for g in age.columns},
    'udeli_B': {g: [float(age.at[('704865' if c == '791075' else c), g]) if c in age.index else 1.0 for c in nas_codes] for g in age.columns},
    'kategorije': json.loads(T.to_json(orient='records', force_ascii=False)),
    'demand_order': order, 'hex_ids': hex_ids, 'n_demand': nd,
    'parametri_stanovnistva': params,
    'datumi': {'osm': '4. decembar 2026', 'popis': 'Popis 2022 (30.9.2022)', 'preuzeto': '4. decembar 2026'},
}
json.dump(meta, open(f'{APP}/meta.json', 'w'), ensure_ascii=False, separators=(',', ':'))
for f in sorted(os.listdir(APP)): print(f, round(os.path.getsize(f'{APP}/{f}') / 1e6, 2), 'MB')
