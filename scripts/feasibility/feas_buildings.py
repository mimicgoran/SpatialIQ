# Skripta početne provere izvodljivosti (4.12.2026). Putanje su iz radnog okruženja u oblaku; za lokalni rad zameniti RAW i /home/claude/out putanjama projekta.
import pandas as pd, geopandas as gpd, numpy as np, warnings
warnings.filterwarnings('ignore')
from load_osm import admin, buildings
from shapely.validation import explain_validity
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 20); pd.set_option('display.max_rows', 80)

A = admin()
A['name_lat'] = A.get('name:sr-Latn').fillna(A['name'])
lvl9 = A[A['admin_level'] == '9'][['name_lat', 'ref:RS:naselje', 'geometry']]
lvl10 = A[A['admin_level'] == '10'][['name_lat', 'geometry']]
# kandidat obuhvata: leva obala
left_mz = lvl10[lvl10.name_lat.isin(['Dunavski venac', 'Kotež', 'Bara reva'])]
print('Kotež within Dunavski venac:', lvl10[lvl10.name_lat=='Kotež'].geometry.iloc[0].within(lvl10[lvl10.name_lat=='Dunavski venac'].geometry.iloc[0].buffer(1)))
bp = lvl9[lvl9.name_lat=='Beograd (Palilula)'].geometry.iloc[0]
lb = left_mz.unary_union
print('Beograd(Palilula) area km2', round(bp.area/1e6,2), '| left-bank MZ union area', round(lb.area/1e6,2), '| left MZ inside BP share', round(lb.intersection(bp).area/lb.area,3))
units = pd.concat([
    lvl9[lvl9.name_lat.isin(['Borča', 'Ovča', 'Kovilovo', 'Padinska Skela', 'Dunavac'])].assign(kind='naselje'),
    gpd.GeoDataFrame({'name_lat': ['Beograd (Palilula) – leva obala (MZ Dunavski venac, Kotež, Bara reva)'], 'geometry': [lb.intersection(bp)]}, crs=A.crs).assign(kind='deo naselja'),
    lvl9[lvl9.name_lat=='Beograd (Palilula)'].assign(kind='naselje (cela)'),
], ignore_index=True)
units['km2'] = units.area/1e6
units.to_file('/home/claude/out/units.gpkg', driver='GPKG')

B = buildings()
print('\nUkupno zgrada (dedup):', len(B), '| relacije:', (B.osm_type=='relation').sum())
B = B[B.geometry.type.isin(['Polygon', 'MultiPolygon'])]
B['valid'] = B.is_valid
B['area'] = B.area
B['pt'] = B.representative_point()
pts = gpd.GeoDataFrame(B.drop(columns='geometry'), geometry='pt', crs=B.crs)
j = gpd.sjoin(pts, units[['name_lat', 'kind', 'geometry']], predicate='within', how='left')
B['unit'] = j.groupby(level=0)['name_lat'].first()  # first match (naselje pre 'cela')
B['in_bp_whole'] = j[j.kind=='naselje (cela)'].groupby(level=0).size().reindex(B.index).fillna(0) > 0
B['unit'] = j[j.kind!='naselje (cela)'].groupby(level=0)['name_lat'].first().reindex(B.index)

def has(col):
    return B[col].notna() if col in B else pd.Series(False, index=B.index)
B['b'] = B['building']
B['has_levels'] = has('building:levels')
B['has_addr'] = has('addr:housenumber')
B['has_use'] = has('building:use')
B['has_height'] = has('height')
B['small_lt20'] = B['area'] < 20
B['small_lt40'] = B['area'] < 40
print('Neispravne geometrije:', (~B.valid).sum())
S = B[B.unit.notna()]
print('Zgrade u kandidatskim jedinicama leve obale:', len(S))
g = S.groupby('unit').agg(n=('osm_id', 'size'), area_m2=('area', 'sum'),
    yes=('b', lambda s: (s=='yes').mean()), levels=('has_levels','mean'), addr=('has_addr','mean'),
    lt20=('small_lt20','mean'), lt40=('small_lt40','mean'))
g['area_ha'] = g.area_m2/1e4
g.index = [i[:30] for i in g.index]; print(g.drop(columns='area_m2').round(3).to_string())
print('\nVrednosti building=* (leva obala):')
vc = S['b'].value_counts(); print(pd.concat([vc, (vc/vc.sum()).round(3)], axis=1).head(30))
print('\nUdeo sa building:levels po tipu (top):')
print(S.groupby('b')['has_levels'].agg(['size','mean']).sort_values('size', ascending=False).head(12).round(3))
lv = pd.to_numeric(S['building:levels'], errors='coerce')
print('\nbuilding:levels raspodela:', lv.describe().round(2).to_dict())
print('levels>=4:', int((lv>=4).sum()), ' levels non-numeric:', int(S['has_levels'].sum() - lv.notna().sum()))
print('building:part u skupu:', int(has('building:part').sum()), ' | building=roof/garage/shed/...:', int(S.b.isin(['roof','garage','garages','shed','hut','greenhouse','carport','service','construction','ruins']).sum()))
print('Zgrade sa adresom i building=yes:', int(((S.b=='yes') & S.has_addr).sum()), 'bez adrese i building=yes:', int(((S.b=='yes') & ~S.has_addr).sum()))
# duplikati: identicne geometrije ili veliko preklapanje
Sg = S[['osm_id','geometry','area']].reset_index(drop=True)
pairs = gpd.sjoin(Sg, Sg, predicate='intersects')
pairs = pairs[pairs.index < pairs.index_right]
inter = [Sg.geometry.iloc[i].intersection(Sg.geometry.iloc[k]).area for i,k in zip(pairs.index, pairs.index_right)] if len(pairs) else []
pairs['inter'] = inter
pairs['ov'] = pairs['inter'] / np.minimum(pairs['area_left'], pairs['area_right'])
print('Parovi zgrada koji se preklapaju >50% manje površine:', int((pairs.ov>0.5).sum()), '| >10%:', int((pairs.ov>0.1).sum()))
B.drop(columns=['pt']).to_parquet('/home/claude/out/buildings.parquet')
