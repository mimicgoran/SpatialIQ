# Skripta početne provere izvodljivosti (4.12.2026). Putanje su iz radnog okruženja u oblaku; za lokalni rad zameniti RAW i /home/claude/out putanjama projekta.
import pandas as pd, geopandas as gpd, numpy as np, re, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import box
pd.set_option('display.width', 250)
d = pd.read_csv('/mnt/user-data/outputs/rzs_grid_1km_2022_levaobala_bbox.csv')
def cell(g):
    n, e = re.match(r'N(\d+)E(\d+)', g).groups(); n, e = int(n), int(e)
    return box(e, n, e + 1000, n + 1000)
G = gpd.GeoDataFrame(d, geometry=[cell(g) for g in d.grd], crs=3035).to_crs(32634)
U = gpd.read_file('/home/claude/out/units.gpkg')
left = U[U.kind != 'naselje (cela)']
core_names = ['Borča', 'Ovča'] + [n for n in left.name_lat if n.startswith('Beograd (Palilula) –')]
core = left[left.name_lat.isin(core_names)].union_all()
leftall = left.union_all()
G['frac_left'] = G.geometry.intersection(leftall).area / 1e6
G['frac_core'] = G.geometry.intersection(core).area / 1e6
B = gpd.read_parquet('/home/claude/out/buildings.parquet')
res = B[B.building.isin(['house', 'apartments', 'yes', 'residential', 'detached', 'semidetached_house', 'terrace'])].copy()
res['pt'] = res.representative_point()
rp = gpd.GeoDataFrame(res[['osm_id', 'building', 'area', 'unit']], geometry=res.pt, crs=res.crs)
j = gpd.sjoin(rp, G[['grd', 'geometry']], predicate='within')
agg = j.groupby('grd').agg(n_res=('osm_id', 'size'), fp_m2=('area', 'sum'), n_left=('unit', lambda s: s.notna().sum()))
G = G.merge(agg, on='grd', how='left').fillna({'n_res': 0, 'fp_m2': 0, 'n_left': 0})
T = G[G.frac_left > 0].copy()
T['share_bld_left'] = np.where(T.n_res > 0, T.n_left / T.n_res, np.nan)
print('Ćelije koje dodiruju levu obalu:', len(T), '| sa pop>0:', int((T['pop'] > 0).sum()), '| poverljive (C) za pop:', int((T.pop_s == 'C').sum()))
full = T[T.frac_left > 0.999]
print('Ćelije potpuno na levoj obali:', len(full), '| pop zbir:', int(full['pop'].sum()))
part = T[T.frac_left <= 0.999]
print('Ćelije delimično na levoj obali:', len(part), '| pop zbir (cele ćelije):', int(part['pop'].sum()))
# procena leve obale: pop * udeo stambenih zgrada iz ćelije koje su na levoj obali (gruba, samo za proveru)
T['pop_left_est'] = T['pop'].fillna(0) * T.share_bld_left.fillna(T.frac_left)
print('Gruba procena stanovnika leve obale (grid × udeo zgrada):', int(T.pop_left_est.sum()))
# problemi pokrivenosti
pp = T[(T['pop'] >= 50) & (T.n_res == 0)]
print('\nĆelije sa >=50 stanovnika a bez stambenih OSM zgrada unutar preuzetog obuhvata zgrada:', len(pp))
print(pp[['grd', 'pop', 'dw', 'frac_left']].to_string(index=False))
T['pop_per_bld'] = T['pop'] / T.n_res.replace(0, np.nan)
T['pop_per_1000m2'] = T['pop'] / (T.fp_m2.replace(0, np.nan) / 1000)
q = T[(T['pop'] >= 100) & (T.frac_left > 0.999)]
print('\nStanovnika po 1000 m2 osnove (ćelije potpuno na levoj obali, pop>=100): ', q.pop_per_1000m2.describe().round(1).to_dict())
print('Najviše i najniže vrednosti:')
print(q.sort_values('pop_per_1000m2')[['grd', 'pop', 'dw', 'n_res', 'fp_m2', 'pop_per_1000m2']].iloc[list(range(4)) + list(range(-4, 0))].round(1).to_string(index=False))
G.to_file('/home/claude/out/grid.gpkg', driver='GPKG')
# poredjenje sa naseljima: ćelije čiji je centroid u naselju
G['c'] = G.centroid
cc = gpd.sjoin(gpd.GeoDataFrame(G[['grd', 'pop']], geometry=G.c, crs=G.crs), left[['name_lat', 'geometry']], predicate='within')
print('\nZbir grid pop po jedinici (ćelije sa centroidom u jedinici; samo orijentaciono):')
print(cc.groupby('name_lat')['pop'].sum().to_string())
