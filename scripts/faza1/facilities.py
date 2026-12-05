"""Sadržaji iz OSM: klasifikacija po taksonomiji, uklanjanje duplikata, pristupne tačke."""
import json, glob, re, warnings
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import Point
warnings.filterwarnings('ignore')
from load_osm import load, RAW
from taxonomy import CATS, COLS, classify_row, ownership

OUT = '/home/claude/out'
# 1) unutrašnji obuhvat sa geometrijom
P1 = load([f'{RAW}/poi_wide.json'])
P1['izvor_obuhvat'] = 'unutrasnji'
# 2) prsten (out center)
rows = []
for f in sorted(glob.glob(f'{RAW}/ext/poi_ring*.json')):
    for e in json.load(open(f, encoding='utf-8'))['elements']:
        if e['type'] == 'node':
            g = Point(e['lon'], e['lat'])
        elif 'center' in e:
            g = Point(e['center']['lon'], e['center']['lat'])
        else:
            continue
        r = {'osm_type': e['type'], 'osm_id': e['id'], 'geometry': g}
        r.update(e.get('tags', {}))
        rows.append(r)
P2 = gpd.GeoDataFrame(rows, geometry='geometry', crs=4326).to_crs(32634)
P2['izvor_obuhvat'] = 'prsten'
P2 = P2[~P2.set_index(['osm_type', 'osm_id']).index.isin(P1.set_index(['osm_type', 'osm_id']).index)]
P = pd.concat([P1, P2], ignore_index=True)
P = P[P.geometry.type.isin(['Point', 'Polygon', 'MultiPolygon'])].copy()
tagcols = [c for c in P.columns if c not in ('geometry', 'osm_type', 'osm_id', 'izvor_obuhvat')]
P['kategorija'] = [classify_row({k: v for k, v in zip(tagcols, vals) if isinstance(v, str)}) for vals in P[tagcols].itertuples(index=False)]
P = P[P.kategorija.notna()].copy()
P['vlasnistvo'] = [ownership({k: r.get(k) if isinstance(r.get(k), str) else None for k in ['operator:type', 'operator', 'name']}, c) for (_, r), c in zip(P.iterrows(), P.kategorija)]
for k in ['name', 'operator', 'opening_hours', 'capacity', 'addr:street', 'addr:housenumber', 'access', 'fee', 'isced:level', 'healthcare:speciality', 'disused', 'opening_date', 'start_date']:
    if k not in P: P[k] = np.nan
P['poligon'] = P.geometry.type.ne('Point')
print('Sadržaji pre uklanjanja duplikata:', len(P))

# 3) duplikati: tačka unutar poligona iste kategorije -> spoji u poligon
pts = P[~P.poligon]; pol = P[P.poligon]
j = gpd.sjoin(pts[['kategorija', 'geometry']], pol[['kategorija', 'geometry']], predicate='within')
j = j[j.kategorija_left == j.kategorija_right]
dup_pt = set(j.index)
for pi, qi in zip(j.index, j.index_right):
    for k in ['name', 'operator', 'opening_hours', 'capacity', 'addr:street', 'addr:housenumber']:
        if pd.isna(P.at[qi, k]) and not pd.isna(P.at[pi, k]):
            P.at[qi, k] = P.at[pi, k]
P['duplikat_od'] = None
for pi, qi in zip(j.index, j.index_right):
    P.at[pi, 'duplikat_od'] = f"{P.at[qi, 'osm_type']}/{P.at[qi, 'osm_id']} (tačka u poligonu)"
# 4) isti naziv i kategorija na < 100 m
def norm(s):
    s = str(s).lower()
    s = re.sub(r'[„”"«»\'.,]', '', s)
    return re.sub(r'\s+', ' ', s).strip()
P['rp'] = P.representative_point()
A = P[P.duplikat_od.isna() & P['name'].notna()].copy()
A['nn'] = A['name'].map(norm)
for (cat, nn), grp in A.groupby(['kategorija', 'nn']):
    if len(grp) < 2: continue
    grp = grp.sort_values('poligon', ascending=False)
    keep = grp.index[0]
    for i in grp.index[1:]:
        if P.at[i, 'rp'].distance(P.at[keep, 'rp']) < 100:
            P.at[i, 'duplikat_od'] = f"{P.at[keep, 'osm_type']}/{P.at[keep, 'osm_id']} (isti naziv < 100 m)"
F = P[P.duplikat_od.isna()].copy()
D = P[P.duplikat_od.notna()].copy()
print('Uklonjeno duplikata:', len(D), D.kategorija.value_counts().to_dict())
F['status_rada'] = np.where(F['disused'].notna(), 'van upotrebe', 'nepoznat')
F['nivo_provere'] = 'samo OSM'
F['izvor'] = 'OpenStreetMap'
U = gpd.read_file(f'{OUT}/units.gpkg')
left = U[U.kind != 'naselje (cela)']
core = left[left.name_lat.isin(['Borča', 'Ovča']) | left.name_lat.str.startswith('Beograd (Palilula) –')].union_all()
F['zona'] = np.where(F.rp.within(core), 'jezgro', np.where(F.rp.within(left.union_all()), 'leva_obala', 'okruzenje'))
F['sid'] = F.osm_type.str[0] + F.osm_id.astype(str)
keep = ['sid', 'osm_type', 'osm_id', 'kategorija', 'vlasnistvo', 'name', 'operator', 'opening_hours', 'capacity', 'addr:street',
        'addr:housenumber', 'access', 'fee', 'isced:level', 'status_rada', 'nivo_provere', 'izvor', 'zona', 'poligon', 'izvor_obuhvat', 'geometry']
F = F[keep]
F.to_file(f'{OUT}/facilities.gpkg', driver='GPKG')
D[['osm_type', 'osm_id', 'kategorija', 'name', 'duplikat_od']].to_csv(f'{OUT}/facilities_duplicates.csv', index=False)
tab = pd.crosstab(F.kategorija, F.zona)
names = {c[0]: c[1] for c in CATS}
tab.index = [f'{i} ({names.get(i, "")})' for i in tab.index]
print(tab.to_string())
print('Vlasništvo (jezgro i leva obala):')
print(pd.crosstab(F[F.zona != 'okruzenje'].kategorija, F[F.zona != 'okruzenje'].vlasnistvo).to_string())
pd.DataFrame(CATS, columns=COLS).to_csv(f'{OUT}/taksonomija.csv', index=False)
