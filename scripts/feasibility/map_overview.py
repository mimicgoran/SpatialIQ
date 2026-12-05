# Skripta početne provere izvodljivosti (4.12.2026). Putanje su iz radnog okruženja u oblaku; za lokalni rad zameniti RAW i /home/claude/out putanjama projekta.
import geopandas as gpd, pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import json
from shapely.geometry import LineString
G = gpd.read_file('/home/claude/out/grid.gpkg')
U = gpd.read_file('/home/claude/out/units.gpkg')
P = gpd.read_file('/home/claude/out/pois_classified.gpkg')
d = json.load(open('/mnt/user-data/uploads/AI planer/data/raw/osm/river.json'))
rl = []
for e in d['elements']:
    t = e.get('tags', {})
    if e['type'] == 'way' and t.get('waterway') == 'river':
        pts = [(p['lon'], p['lat']) for p in e['geometry'] if p]
        rl.append({'name': t.get('name:sr-Latn') or t.get('name'), 'geometry': LineString(pts)})
R = gpd.GeoDataFrame(rl, crs=4326).to_crs(32634)
left = U[U.kind != 'naselje (cela)']
core_names = ['Borča', 'Ovča'] + [n for n in left.name_lat if n.startswith('Beograd (Palilula) –')]
core = left[left.name_lat.isin(core_names)].union_all()
bp_whole = U[U.kind == 'naselje (cela)']
xmin, ymin, xmax, ymax = left[left.name_lat.isin(core_names + ['Kovilovo'])].total_bounds
pad = 2500
seq = ['#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e']
bounds = [1, 100, 500, 1500, 4000, 8000, 12000, 25000]
cmap = ListedColormap(seq); norm = BoundaryNorm(bounds, cmap.N)
fig, ax = plt.subplots(figsize=(13, 8.2), dpi=150)
fig.subplots_adjust(left=0.01, right=0.72, top=0.93, bottom=0.05)
ax.set_facecolor('#ffffff')
Gp = G[G['pop'] > 0]
Gp.plot(ax=ax, column='pop', cmap=cmap, norm=norm, edgecolor='#ffffff', linewidth=0.6, alpha=0.9)
G[G.pop_s == 'C'].plot(ax=ax, facecolor='none', edgecolor='#666666', hatch='///', linewidth=0.4)
R[R.name == 'Dunav'].plot(ax=ax, color='#dfe9f3', linewidth=16, zorder=2, capstyle='round')
R[R.name == 'Dunav'].plot(ax=ax, color='#9bb6cf', linewidth=0.6, zorder=2)
left.boundary.plot(ax=ax, color='#666666', linewidth=0.6, linestyle='--', zorder=3)
bp_whole.boundary.plot(ax=ax, color='#999999', linewidth=0.6, linestyle=':', zorder=3)
gpd.GeoSeries([core], crs=G.crs).boundary.plot(ax=ax, color='#191919', linewidth=2, zorder=4)
marks = [('predskolska', 'o', 'Predškolska ustanova (OSM)'), ('osnovna_skola_ili_neodredjena', 's', 'Škola (OSM)'),
         ('zdravstvo_opste', '^', 'Zdravstvo, opšte (OSM)'), ('supermarket', 'D', 'Supermarket (OSM)')]
P['rp'] = P.representative_point()
P = P[P.set_geometry('rp').within(left.union_all().buffer(1000))]
for cat, m, lab in marks:
    s = P[P.cat == cat].set_geometry('rp')
    ax.scatter(s.geometry.x, s.geometry.y, marker=m, s=46, facecolor='#191919', edgecolor='#ffffff', linewidth=1.2, zorder=6)
labels = {'Borča': 'Borča', 'Ovča': 'Ovča', 'Padinska Skela': 'Padinska Skela', 'Kovilovo': 'Kovilovo'}
for _, r in left.iterrows():
    nm = labels.get(r.name_lat, 'Krnjača, Kotež, Reva\n(deo naselja Beograd)' if r.name_lat.startswith('Beograd') else None)
    if nm:
        p = r.geometry.representative_point()
        if xmin - pad < p.x < xmax + pad and ymin - pad < p.y < ymax + pad:
            ax.annotate(nm, (p.x, p.y), fontsize=9, color='#191919', ha='center', zorder=7,
                        bbox=dict(boxstyle='round,pad=0.2', fc='#ffffff', ec='none', alpha=0.8))
ax.set_xlim(xmin - pad, xmax + pad); ax.set_ylim(ymin - pad, ymax + pad)
ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(''); ax.set_ylabel('')
for s in ax.spines.values(): s.set_visible(False)
handles = [Patch(facecolor=seq[i], edgecolor='none', label=f'{bounds[i]:,} do {bounds[i+1]-1:,}'.replace(',', '.')) for i in range(len(seq))]
handles += [Patch(facecolor='none', edgecolor='#666666', hatch='///', label='poverljivo (C)')]
leg1 = ax.legend(handles=handles, title='Stanovnici u ćeliji 1 km² (RZS, Popis 2022)', loc='upper left', bbox_to_anchor=(1.01, 0.52), fontsize=8, title_fontsize=8.5, frameon=True, framealpha=0.95)
ax.add_artist(leg1)
h3 = [Line2D([], [], color='#dfe9f3', lw=8, label='Dunav (OSM)')]
h2 = [Line2D([], [], color='#191919', lw=2, label='Predloženo jezgro obuhvata'),
      Line2D([], [], color='#666666', lw=0.8, ls='--', label='Granice naselja / MZ leve obale (OSM, iz RGZ)'),
      Line2D([], [], color='#999999', lw=0.8, ls=':', label='Naselje „Beograd (Palilula)” (obe obale)')]
h2 += [Line2D([], [], marker=m, ls='none', markerfacecolor='#191919', markeredgecolor='#ffffff', markersize=7, label=lab) for _, m, lab in marks]
ax.legend(handles=h2 + h3, loc='upper left', bbox_to_anchor=(1.01, 1.0), fontsize=8, frameon=True, framealpha=0.95)
ax.set_title('Leva obala Dunava, Palilula: popisna mreža 1 km² i izabrani OSM sadržaji (leva obala i pojas od 1 km)', fontsize=12, color='#191919', loc='left')
fig.text(0.01, 0.015, 'Izvori: RZS GeoCensus, Popis 2022 (preuzeto 4.12.2026); © OpenStreetMap saradnici, ODbL (stanje 4.12.2026). Sadržaji nisu provereni zvaničnim spiskovima. Ćelije desne obale prikazane su radi konteksta.', fontsize=7, color='#666666')
plt.savefig('/mnt/user-data/outputs/pregled_obuhvata.png', facecolor='#ffffff')
print('ok')
