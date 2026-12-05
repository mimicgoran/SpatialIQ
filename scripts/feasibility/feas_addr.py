# Skripta početne provere izvodljivosti (4.12.2026). Putanje su iz radnog okruženja u oblaku; za lokalni rad zameniti RAW i /home/claude/out putanjama projekta.
import pandas as pd, geopandas as gpd, numpy as np, warnings
warnings.filterwarnings('ignore')
from load_osm import landuse_addr_water
U = gpd.read_file('/home/claude/out/units.gpkg'); U = U[U.kind != 'naselje (cela)']
B = gpd.read_parquet('/home/claude/out/buildings.parquet')
L = landuse_addr_water()
A = L[(L.osm_type == 'node') & L['addr:housenumber'].notna()]
A = gpd.sjoin(A[['osm_id', 'geometry']], U[['name_lat', 'geometry']], predicate='within').drop(columns='index_right')
Bs = B[B.unit.notna()][['osm_id', 'building', 'geometry']]
inb = gpd.sjoin(A, Bs.rename(columns={'osm_id': 'bid'}), predicate='within', how='left')
A['in_building'] = inb.groupby(level=0)['bid'].first().notna()
near = gpd.sjoin_nearest(A[~A.in_building][['osm_id', 'geometry']], Bs[['geometry']], distance_col='dist', how='left')
A.loc[~A.in_building, 'dist'] = near.groupby(level=0)['dist'].min()
A['status'] = np.select([A.in_building, A.dist <= 15, A.dist > 15], ['u zgradi', 'do 15 m od zgrade', 'dalje od 15 m (moguće nemapirana zgrada)'], default='?')
print('Adresne tačke (node) po jedinici i statusu:')
print(pd.crosstab(A.name_lat.str[:30], A.status, margins=True).to_string())
# landuse pokrivenost
LU = L[L.landuse.notna() & L.geometry.type.isin(['Polygon', 'MultiPolygon'])]
for nm, g in U.groupby('name_lat'):
    geom = g.unary_union
    lu = LU[LU.intersects(geom)]
    res = lu[lu.landuse == 'residential'].intersection(geom).union_all() if len(lu) else None
    print(nm[:30], '| landuse=residential km2:', round(res.area / 1e6, 2) if res is not None and not res.is_empty else 0)
# zgrade izvan landuse=residential
res_all = LU[LU.landuse.isin(['residential'])].union_all()
Bs2 = B[B.unit.notna()].copy()
Bs2['in_res'] = Bs2.representative_point().within(res_all)
print('\nUdeo zgrada unutar landuse=residential po tipu:')
print(Bs2.groupby('building')['in_res'].agg(['size', 'mean']).sort_values('size', ascending=False).head(6).round(3).to_string())
