# Skripta početne provere izvodljivosti (4.12.2026). Putanje su iz radnog okruženja u oblaku; za lokalni rad zameniti RAW i /home/claude/out putanjama projekta.
import pandas as pd, geopandas as gpd, numpy as np, re, warnings
warnings.filterwarnings('ignore')
from load_osm import pois
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30); pd.set_option('display.max_rows', 200)
U = gpd.read_file('/home/claude/out/units.gpkg')
core = U[U.kind != 'naselje (cela)']
core_main = core[core.name_lat.isin(['Borča', 'Ovča']) | core.name_lat.str.startswith('Beograd')].unary_union
core_all = core.unary_union
P = pois()
def t(col): return P[col] if col in P else pd.Series(np.nan, index=P.index)
name = t('name').fillna('').str.lower()
isced = t('isced:level').fillna('').astype(str)
am, sh, hc, le, of = t('amenity'), t('shop'), t('healthcare'), t('leisure'), t('office')
cat = pd.Series(None, index=P.index, dtype=object)
def setc(mask, c):
    m = mask.fillna(False) & cat.isna(); cat[m] = c
setc(am.isin(['kindergarten', 'childcare']), 'predskolska')
school = am.eq('school')
setc(school & (isced.str.contains('3') | name.str.contains('srednj|gimnazij|tehničk|tehnick|средњ|гимназ|техничк|ekonomsk|medicinsk')), 'srednja_skola')
setc(school, 'osnovna_skola_ili_neodredjena')
setc(am.isin(['hospital', 'clinic', 'doctors']) | hc.isin(['hospital', 'clinic', 'doctor', 'centre']), 'zdravstvo_opste')
setc(am.eq('dentist') | hc.eq('dentist'), 'zdravstvo_stomatolog')
setc(am.eq('pharmacy') | hc.eq('pharmacy'), 'apoteka')
setc(hc.notna(), 'zdravstvo_ostalo')
setc(am.isin(['library', 'community_centre', 'arts_centre', 'theatre', 'cinema', 'cultural_centre']), 'kultura')
setc(le.isin(['park']), 'park')
setc(le.isin(['playground']), 'igraliste')
setc(le.isin(['sports_centre', 'stadium', 'fitness_centre', 'swimming_pool', 'sports_hall', 'ice_rink']), 'sportski_objekat')
setc(le.isin(['pitch', 'track']), 'sportski_teren')
setc(am.eq('post_office'), 'posta')
setc(am.isin(['townhall', 'police', 'courthouse', 'social_facility']) | of.isin(['government', 'administrative']), 'admin_javne_usluge')
setc(sh.isin(['supermarket']), 'supermarket')
setc(sh.isin(['convenience', 'general']), 'prodavnica_mesovite_robe')
setc(sh.isin(['greengrocer', 'butcher', 'bakery', 'deli', 'dairy', 'pastry', 'seafood']) | am.eq('marketplace'), 'prehrana_specijalizovana')
setc(am.isin(['bank', 'atm']), 'banka_bankomat')
setc(sh.notna(), 'ostale_prodavnice')
setc(am.isin(['cafe', 'restaurant', 'fast_food', 'bar', 'pub']), 'ugostiteljstvo')
P['cat'] = cat
P = P[P.cat.notna() & P.geometry.type.isin(['Point', 'Polygon', 'MultiPolygon'])]
P['rp'] = P.representative_point()
P['zona'] = np.where(P.rp.within(core_main), 'jezgro (Borča, Ovča, Krnjača/Kotež)', np.where(P.rp.within(core_all), 'ostatak leve obale', 'van obuhvata (bafer/desna obala)'))
cnt = pd.crosstab(P.cat, P.zona); print(cnt.to_string())
C = P[P.zona != 'van obuhvata (bafer/desna obala)']
def frac(col): return C[col].notna() if col in C else pd.Series(False, index=C.index)
q = pd.DataFrame({'cat': C.cat, 'name': frac('name'), 'addr': frac('addr:street') | frac('addr:housenumber'), 'operator': frac('operator'),
                  'operator_type': frac('operator:type'), 'opening_hours': frac('opening_hours'), 'capacity': frac('capacity'),
                  'isced': frac('isced:level'), 'polygon': C.geometry.type.ne('Point')})
print('\nPotpunost atributa na levoj obali (udeo):')
print(q.groupby('cat').agg(['mean']).round(2).droplevel(1, axis=1).assign(n=q.groupby('cat').size()).to_string())
# duplikati: tacka unutar poligona iste kategorije
pts = C[C.geometry.type == 'Point']; pol = C[C.geometry.type != 'Point']
d = gpd.sjoin(pts[['cat', 'geometry']], pol[['cat', 'geometry']], predicate='within')
d = d[d.cat_left == d.cat_right]
print('\nTačke unutar poligona iste kategorije (mogući duplikati):', d.groupby('cat_left').size().to_dict())
# skole i vrtici imenom
for c in ['predskolska', 'osnovna_skola_ili_neodredjena', 'srednja_skola', 'zdravstvo_opste', 'posta', 'kultura', 'supermarket']:
    s = C[C.cat == c]
    print(f'\n== {c} ({len(s)})')
    for _, r in s.iterrows():
        print('  ', r.osm_type[0], r.osm_id, '|', r.get('name'), '|', r.get('amenity') or r.get('healthcare'), '|', r.get('operator'), '|', r.get('operator:type'), '|', r.zona[:6])
P.drop(columns=['rp']).to_file('/home/claude/out/pois_classified.gpkg', driver='GPKG')
