"""Model rasporeda stanovništva po zgradama (Faza 1).

Početna jedinica: ćelija 1 km² RZS (Popis 2022). Svaka zgrada pripada tačno jednoj ćeliji
(po reprezentativnoj tački), pa nema duplog računanja. Zbir svake ćelije se čuva.

Varijante težina (scenariji osetljivosti, ne intervali pouzdanosti):
  V1_povrsina  : težina = površina osnove stambene zgrade
  V2_spratnost : težina = površina × etaže × stambeni udeo; etaže iz OSM, inače pravilo,
                 a nepoznata spratnost višeporodičnih zgrada kalibrisana na zvaničnu
                 površinu stanova naselja (RZS)
  V3_stanovi   : težina = procenjeni broj stanova; parametri (stanova po kući, stanova po m²
                 osnove višeporodične zgrade) ocenjeni iz zvaničnog broja stanova po ćelijama
"""
import json, warnings
import numpy as np, pandas as pd, geopandas as gpd
from scipy.optimize import nnls
warnings.filterwarnings('ignore')
from load_osm import landuse_addr_water, pois

OUT = '/home/claude/out'
B = gpd.read_parquet(f'{OUT}/buildings_all.parquet')
G = gpd.read_file(f'{OUT}/grid.gpkg')
U = gpd.read_file(f'{OUT}/units.gpkg')
left = U[U.kind != 'naselje (cela)']
leftall = left.union_all()
cells = G[G.intersects(leftall)].copy()
B = B[B.grd.isin(cells.grd)].copy()
print('zgrade u ćelijama koje dodiruju levu obalu:', len(B))

# ---------- 1. Klasifikacija zgrada ----------
RES = {'house', 'apartments', 'residential', 'detached', 'semidetached_house', 'terrace', 'dormitory', 'bungalow'}
NONRES = {'commercial', 'industrial', 'retail', 'warehouse', 'school', 'kindergarten', 'hospital', 'church', 'chapel',
          'mosque', 'garage', 'garages', 'shed', 'greenhouse', 'roof', 'hangar', 'service', 'transformer_tower', 'kiosk',
          'office', 'supermarket', 'train_station', 'sports_hall', 'grandstand', 'parking', 'construction', 'ruins',
          'barn', 'farm_auxiliary', 'stable', 'cowshed', 'silo', 'storage_tank', 'public', 'civic', 'government',
          'university', 'college', 'hotel', 'prison', 'religious', 'toilets', 'carport', 'hut', 'bunker', 'container',
          'manufacture', 'sty', 'pavilion', 'boathouse', 'gatehouse', 'tower', 'water_tower', 'fire_station',
          'cabin', 'shelter', 'bridge', 'stadium', 'digester', 'yes;church', 'ship', 'tent', 'static_caravan'}
L = landuse_addr_water()
LU = L[L.landuse.notna() & L.geometry.type.isin(['Polygon', 'MultiPolygon'])][['landuse', 'geometry']]
NONRES_LU = {'industrial', 'commercial', 'retail', 'cemetery', 'military', 'railway', 'construction', 'garages',
             'landfill', 'brownfield', 'religious', 'education', 'quarry', 'depot'}
rp = gpd.GeoDataFrame({'i': B.index}, geometry=B.geometry.representative_point().values, crs=B.crs)
jl = gpd.sjoin(rp, LU, predicate='within').drop_duplicates('i').set_index('i')
B['landuse'] = jl['landuse'].reindex(B.index)
P = pois()
Ppoly = P[P.geometry.type.isin(['Polygon', 'MultiPolygon']) & (P.get('amenity').notna() | P.get('shop').notna())]
Ppt = P[P.geometry.type.eq('Point') & (P.get('amenity').notna() | P.get('shop').notna() | P.get('healthcare').notna())]
# zgrade koje sadrže tačku sadržaja (prizemlje) ili su obuhvaćene poligonom sadržaja (kompleks)
jp = gpd.sjoin(Ppt[['geometry']], B[['geometry']], predicate='within')
B['n_poi'] = jp.groupby('index_right').size().reindex(B.index).fillna(0)
jc = gpd.sjoin(rp, Ppoly[['amenity', 'geometry']], predicate='within').drop_duplicates('i').set_index('i')
B['in_complex'] = jc['amenity'].reindex(B.index)
has_addr = B['addr:housenumber'].notna()
own_tag = B['amenity'].notna() | B['shop'].notna()

# susedstvo: da li u krugu od 20 m postoji veća stambena zgrada sa adresom (za pomoćne objekte)
anchor = B[B.building.isin(RES | {'yes'}) & has_addr & (B.area >= 60)][['area', 'geometry']]
near = gpd.sjoin(rp, gpd.GeoDataFrame(anchor[['area']], geometry=anchor.geometry.buffer(20), crs=B.crs), predicate='within')
near = near[near['i'] != near['index_right']]
B['near_addr_bldg'] = B.index.isin(near['i'])

def classify(r):
    b, a = r.building, r.area
    if r.in_complex in ('prison',):
        return 'kolektivno', 'unutar kompleksa zatvora'
    if b in NONRES:
        return 'nestambena', f'building={b}'
    if r.in_complex in ('school', 'kindergarten', 'hospital', 'clinic', 'university', 'college', 'place_of_worship', 'fire_station', 'police'):
        return 'nestambena', f'unutar kompleksa {r.in_complex}'
    if b in RES:
        if a < 25:
            return 'pomocna', f'building={b}, osnova < 25 m²'
        return 'stambena', f'building={b}'
    # building=yes i ostale neodređene vrednosti
    if own_tag[r.name]:
        return 'nestambena', 'zgrada nosi oznaku sadržaja'
    if r.landuse in NONRES_LU:
        return 'nestambena', f'landuse={r.landuse}'
    if a < 25:
        return 'pomocna', 'neodređena, osnova < 25 m²'
    if (not has_addr[r.name]) and a < 80 and r.near_addr_bldg:
        return 'pomocna', 'neodređena, bez adrese, < 80 m², uz zgradu sa adresom'
    if a > 1500 and r.landuse != 'residential':
        return 'nestambena', 'neodređena, osnova > 1.500 m² van stambene namene'
    return 'stambena_verovatno', 'neodređena, pravilo: verovatno stambena'

cls = B.apply(classify, axis=1, result_type='expand')
B['klasa'], B['klasa_osnov'] = cls[0], cls[1]
# stambeni udeo: prizemlje sa sadržajem kod višeporodičnih zgrada
B['stambeni_udeo'] = np.where(B.klasa.isin(['stambena', 'stambena_verovatno']), 1.0, 0.0)
lv_osm = pd.to_numeric(B['building:levels'], errors='coerce')
mixed = B.klasa.isin(['stambena', 'stambena_verovatno']) & (B.n_poi > 0)
B.loc[mixed & lv_osm.gt(1), 'stambeni_udeo'] = (lv_osm - 1) / lv_osm
B.loc[mixed & lv_osm.isna() & B.building.eq('apartments'), 'stambeni_udeo'] = np.nan  # rešava se posle procene etaža
B.loc[mixed & lv_osm.isna() & ~B.building.eq('apartments'), 'stambeni_udeo'] = 0.5
B['stambeni_udeo_osnov'] = np.where(mixed, 'prizemlje sa sadržajem (tačka sadržaja u zgradi)', np.where(B.stambeni_udeo > 0, 'cela zgrada', ''))
B['res'] = B.klasa.isin(['stambena', 'stambena_verovatno'])

# ---------- 2. Etaže ----------
naselje_map = {'Borča': '704865', 'Ovča': '704903', 'Padinska Skela': '704911', 'Kovilovo': '704890', 'Dunavac': '704881'}
B['naselje'] = B.unit.map(lambda u: naselje_map.get(u, '791075' if isinstance(u, str) and u.startswith('Beograd') else None))
B['lv'] = lv_osm
B['lv_izvor'] = np.where(lv_osm.notna(), 'OSM building:levels', '')
B['lv_pouzdanost'] = np.where(lv_osm.notna(), 'visoka', '')
HOUSE_LV = 1.5  # pravilo: prizemlje i delimično sprat ili potkrovlje; raspon 1 do 2 u osetljivosti
st = pd.read_csv('/mnt/user-data/outputs/rzs_popis2022_domacinstva_stanovi_naselja_palilula.csv', dtype={'IDTer': str})
area_total = st[st.pokazatelj == 'povrsina_stanova_ukupno'].set_index('IDTer').vrednost
dw_total = st[st.pokazatelj == 'stanovi_ukupno'].set_index('IDTer').vrednost
NET = 0.75  # odnos korisne površine stana i bruto površine etaže (pretpostavka)
calib = {}
for nid in ['704865', '704903', '704911']:
    S = B[(B.naselje == nid) & B.res]
    known = S.lv.notna()
    house = S.building.ne('apartments') & ~known
    apt = S.building.eq('apartments') & ~known
    fl_known = (S.area[known] * S.lv[known]).sum()
    fl_house = (S.area[house] * HOUSE_LV).sum()
    target = area_total[nid] / NET
    fp_apt = S.area[apt].sum()
    L_apt = (target - fl_known - fl_house) / fp_apt if fp_apt > 0 else np.nan
    calib[nid] = dict(cilj_bruto_m2=target, poznato_m2=fl_known, kuce_m2=fl_house, osnova_visepor_m2=fp_apt, implicitne_etaze_visepor=L_apt)
print('Kalibracija etaža višeporodičnih zgrada na površinu stanova (RZS):')
print(pd.DataFrame(calib).T.round(2).to_string())
# Kalibracija na površinu stanova daje negativne etaže: kuće same (1,5 etaža) premašuju zvaničnu
# korisnu površinu stanova. To je dijagnostika, ne parametar. Za V2 se zato koristi medijana
# poznate OSM spratnosti višeporodičnih zgrada na levoj obali.
known_apt = B[B.building.eq('apartments') & B.lv.notna() & B.unit.notna()].lv
L_APT = float(known_apt.median())
print(f'Medijana OSM spratnosti višeporodičnih zgrada (n={len(known_apt)}): {L_APT}')
B['lv_v2'] = B.lv
m = B.lv.isna() & B.building.eq('apartments')
B.loc[m, 'lv_v2'] = L_APT
B.loc[m, 'lv_izvor'] = f'medijana OSM spratnosti višeporodičnih zgrada leve obale ({L_APT:g})'
B.loc[m, 'lv_pouzdanost'] = 'niska'
m = B.lv.isna() & ~B.building.eq('apartments')
B.loc[m, 'lv_v2'] = HOUSE_LV
B.loc[m, 'lv_izvor'] = 'pravilo za kuće i neodređene zgrade (1,5)'
B.loc[m, 'lv_pouzdanost'] = 'srednja'
um = B.stambeni_udeo.isna()
B.loc[um, 'stambeni_udeo'] = (B.lv_v2[um] - 1) / B.lv_v2[um]

# ---------- 3. Težine ----------
B['w_V1'] = np.where(B.res, B.area * B.stambeni_udeo.clip(lower=0), 0.0)
B['w_V2'] = np.where(B.res, B.area * B.lv_v2 * B.stambeni_udeo.clip(lower=0), 0.0)
# V3: dw_c = a*N_kuca + b*F_visepor (NNLS na ćelijama sa poznatim brojem stanova)
cl = cells.set_index('grd')
R = B[B.res].copy()
R['is_apt'] = R.building.eq('apartments')
R['fl_apt'] = np.where(R.is_apt, R.area * R.lv_v2 * R.stambeni_udeo / L_APT, 0.0)  # osnova ekvivalentna prosečnoj
agg = R.groupby('grd').agg(n_house=('is_apt', lambda s: (~s).sum()), f_apt=('fl_apt', 'sum'))
agg = agg.join(cl[['dw', 'dw_s', 'pop']])
fit = agg[(agg.dw_s == 'F') & (agg.dw > 0) & (agg.n_house + agg.f_apt > 0)]
coef, _ = nnls(fit[['n_house', 'f_apt']].to_numpy(dtype=float), fit.dw.to_numpy(dtype=float))
a_house, b_apt = coef
print(f'V3: stanova po kući a = {a_house:.3f}; stanova po m² ekvivalentne osnove višeporodične zgrade b = {b_apt:.4f}')
B['w_V3'] = np.where(B.res & ~B.building.eq('apartments'), a_house * B.stambeni_udeo, 0.0)
B['w_V3'] = np.where(B.res & B.building.eq('apartments'), b_apt * B.area * B.lv_v2 * B.stambeni_udeo / L_APT, B['w_V3'])

# ---------- 4. Raspodela unutar ćelija ----------
cl['kolektivno'] = (cl['pop'] > 0) & (cl['hh'].fillna(-1) == 0) & (cl['dw'].fillna(-1) == 0)
issues = []
for v in ['V1', 'V2', 'V3']:
    W = B.groupby('grd')[f'w_{v}'].sum()
    B[f'pop_{v}'] = 0.0
    for g, row in cl.iterrows():
        idx = B.index[B.grd == g]
        if row.pop_s == 'C' or pd.isna(row['pop']):
            B.loc[idx, f'pop_{v}'] = np.nan  # nepoznato ostaje nepoznato
            if v == 'V1': issues.append((g, 'poverljiva ćelija (C): broj stanovnika nepoznat', np.nan))
            continue
        if row['pop'] <= 0:
            continue
        if row.kolektivno:
            k = idx[B.loc[idx, 'klasa'].eq('kolektivno')]
            if len(k):
                B.loc[k, f'pop_{v}'] = row['pop'] * B.loc[k, 'area'] / B.loc[k, 'area'].sum()
                if v == 'V1': issues.append((g, 'kolektivno stanovništvo (0 domaćinstava i 0 stanova), raspoređeno na objekte ustanove', row['pop']))
                continue
        w = W.get(g, 0.0)
        if w <= 0:
            if v == 'V1': issues.append((g, 'ćelija ima stanovnike, a nema stambenih OSM zgrada: nije raspoređeno', row['pop']))
            continue
        B.loc[idx, f'pop_{v}'] = row['pop'] * B.loc[idx, f'w_{v}'] / w
B['kolektivno'] = B.klasa.eq('kolektivno')

# ---------- 5. Provere ----------
chk = B.groupby('grd')[['pop_V1', 'pop_V2', 'pop_V3']].sum(min_count=1).join(cl[['pop', 'pop_s']])
okc = chk[(chk.pop_s == 'F') & (chk['pop'] > 0)]
dev = {v: float((okc[f'pop_{v}'] - okc['pop']).abs().max()) for v in ['V1', 'V2', 'V3']}
print('Najveće odstupanje zbira po ćeliji (posle raspodele):', {k: round(x, 6) for k, x in dev.items()})
unalloc = [x for x in issues if 'nije raspoređeno' in x[1]]
print('Ćelije sa nerasporedivim stanovnicima:', [(g, p) for g, _, p in unalloc])
print('Stanovnika na nestambenim zgradama:', {v: float(B.loc[B.klasa.eq('nestambena'), f'pop_{v}'].sum()) for v in ['V1', 'V2', 'V3']})
summ = B[B.unit.notna()].groupby('unit')[['pop_V1', 'pop_V2', 'pop_V3']].sum().round(0)
off = {'Borča': 51862, 'Ovča': 3494, 'Padinska Skela': 8519, 'Kovilovo': 760}
summ['zvanicno_naselje'] = [off.get(u, np.nan) for u in summ.index]
summ.index = [i[:40] for i in summ.index]
print(summ.to_string())
B.drop(columns=[c for c in ['in_complex'] if c in B]).to_parquet(f'{OUT}/buildings_pop.parquet')
pd.DataFrame(issues, columns=['grd', 'problem', 'stanovnika']).to_csv(f'{OUT}/population_issues.csv', index=False)
json.dump({'HOUSE_LV': HOUSE_LV, 'NET': NET, 'L_APT': L_APT, 'calib': calib, 'V3_a_house': a_house, 'V3_b_apt': b_apt,
           'max_dev': dev}, open(f'{OUT}/population_params.json', 'w'), indent=2, default=float)
print('klase (leva obala):'); print(B[B.unit.notna()].klasa.value_counts().to_string())
