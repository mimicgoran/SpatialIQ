# Skripta početne provere izvodljivosti (4.12.2026). Putanje su iz radnog okruženja u oblaku; za lokalni rad zameniti RAW i /home/claude/out putanjama projekta.
import pandas as pd, geopandas as gpd, numpy as np, networkx as nx, warnings
warnings.filterwarnings('ignore')
from load_osm import highways, landuse_addr_water
pd.set_option('display.width', 250)
U = gpd.read_file('/home/claude/out/units.gpkg')
core = U[U.name_lat.isin(['Borča', 'Ovča']) | U.name_lat.str.startswith('Beograd (Palilula) –')].unary_union
left = U[U.kind != 'naselje (cela)'].unary_union
H = highways()
H = H[H.geometry.type == 'LineString']
print('Highway ways:', len(H))
H['len_km'] = H.length / 1000
inleft = H[H.intersects(left)]
print('\nTipovi puteva na levoj obali (km):')
print(inleft.groupby('highway')['len_km'].agg(['count', 'sum']).sort_values('sum', ascending=False).round(1).head(25).to_string())
def c(col): return inleft[col].notna().mean() if col in inleft else 0
print('\nUdeo sa tagovima: sidewalk', round(c('sidewalk'), 3), '| foot', round(c('foot'), 3), '| access', round(c('access'), 3), '| maxspeed', round(c('maxspeed'), 3), '| surface', round(c('surface'), 3), '| lit', round(c('lit'), 3))
# pesacki graf
nofoot_hw = {'motorway', 'motorway_link', 'trunk', 'trunk_link', 'construction', 'proposed', 'raceway', 'bus_guideway', 'platform'}
def walkable(r):
    if r['highway'] in nofoot_hw: return False
    if str(r.get('foot', '')) in ('no', 'private'): return False
    if str(r.get('access', '')) in ('no', 'private') and str(r.get('foot', '')) not in ('yes', 'designated', 'permissive'): return False
    return True
W = H[H.apply(walkable, axis=1)].copy()
W['area'] = None
G = nx.Graph()
for idx, geom in zip(W.index, W.geometry):
    cs = list(geom.coords)
    for a, b in zip(cs[:-1], cs[1:]):
        ka = (round(a[0], 1), round(a[1], 1)); kb = (round(b[0], 1), round(b[1], 1))
        G.add_edge(ka, kb, w=((a[0]-b[0])**2 + (a[1]-b[1])**2) ** 0.5)
comps = sorted(nx.connected_components(G), key=len, reverse=True)
print('\nPešački graf (ceo bbox): čvorova', G.number_of_nodes(), '| komponenti', len(comps), '| najveća', len(comps[0]))
from shapely.geometry import Point
big = comps[0]
nodes_left = [n for n in G.nodes if left.contains(Point(n))]
iso = [n for n in nodes_left if n not in big]
print('Čvorovi na levoj obali:', len(nodes_left), '| van najveće komponente:', len(iso), f'({len(iso)/len(nodes_left):.1%})')
# duzina u malim komponentama na levoj obali
small_len = 0
for comp in comps[1:]:
    sub = G.subgraph(comp)
    if any(left.contains(Point(n)) for n in list(comp)[:3]):
        small_len += sum(d['w'] for _, _, d in sub.edges(data=True))
print('Dužina mreže u izolovanim komponentama na levoj obali (km):', round(small_len / 1000, 1))
# mostovi preko Dunava: bridge segmenti duzi od 300 m
br = H[(H.get('bridge').notna()) & (H.length > 300)]
print('\nDuži mostovi (>300 m) u bbox:')
for _, r in br.iterrows():
    print('  ', r.osm_id, r.highway, '|', r.get('name'), '|', round(r.geometry.length), 'm | foot:', r.get('foot'), 'sidewalk:', r.get('sidewalk'))
