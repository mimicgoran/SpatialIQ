import numpy as np, pandas as pd, geopandas as gpd, matplotlib, json
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
from shapely.geometry import box, LineString
from taxonomy import CATS, COLS
T = pd.DataFrame(CATS, columns=COLS).set_index('id')
D = gpd.read_parquet('/home/claude/out/demand_access.parquet')
D = D[D.jezgro]
sh = pd.read_csv('/home/claude/out/age_shares.csv', dtype={'IDTer': str}).set_index('IDTer')
B = gpd.read_parquet('/home/claude/out/buildings_pop.parquet')[['osm_id', 'naselje']]
D = D.merge(B.drop_duplicates('osm_id'), on='osm_id', how='left', suffixes=('', '_b'))
U = gpd.read_file('/home/claude/out/units.gpkg'); left = U[U.kind != 'naselje (cela)']
core = left[left.name_lat.isin(['Borča', 'Ovča']) | left.name_lat.str.startswith('Beograd (Palilula) –')].union_all()
F = gpd.read_file('/home/claude/out/facilities.gpkg')
rp = D.geometry.representative_point()
S = 250
D['gx'] = (rp.x // S).astype(int); D['gy'] = (rp.y // S).astype(int)
panels = [('predskolska', 'Predškolske ustanove (deca 0 do 6)'), ('osnovna_skola', 'Osnovne škole (deca 7 do 14)'),
          ('zz_primarna_javna', 'Javna primarna zdravstvena zaštita'), ('supermarket', 'Supermarketi')]
seq = ['#cce3fd', '#6aabf1', '#2370cd', '#0e3d7e']
cmap = ListedColormap(seq); norm = BoundaryNorm([0, 0.5, 1, 2, 99], 4)
fig, axes = plt.subplots(2, 2, figsize=(13, 9.2), dpi=150)
xmin, ymin, xmax, ymax = core.bounds
for ax, (cat, title) in zip(axes.ravel(), panels):
    g = T.at[cat, 'ciljna_grupa']; thr = T.at[cat, 'prag_pesacenje_m']
    w = D.pop_V2.fillna(0) * sh[g].reindex(D.naselje).values
    d = D[f'walk_{cat}']
    t = pd.DataFrame({'gx': D.gx, 'gy': D.gy, 'w': w, 'wd': w * d}).groupby(['gx', 'gy']).sum()
    t = t[t.w >= 1]
    t['ratio'] = (t.wd / t.w) / thr
    geo = gpd.GeoDataFrame(t.reset_index(), geometry=[box(x * S, y * S, x * S + S, y * S + S) for x, y in t.index], crs=D.crs)
    gpd.GeoSeries([core], crs=D.crs).plot(ax=ax, facecolor='#f4f4f4', edgecolor='#999999', linewidth=0.6)
    geo.plot(ax=ax, column='ratio', cmap=cmap, norm=norm, edgecolor='#ffffff', linewidth=0.3)
    f = F[F.kategorija == cat].copy(); f['p'] = f.representative_point()
    f = f.set_geometry('p'); f = f[f.within(core.buffer(1500))]
    ax.scatter(f.geometry.x, f.geometry.y, s=26, marker='o', facecolor='#f47230', edgecolor='#ffffff', linewidth=1, zorder=5)
    ax.set_xlim(xmin - 300, xmax + 300); ax.set_ylim(ymin - 300, ymax + 300)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(''); ax.set_ylabel(''); [s.set_visible(False) for s in ax.spines.values()]
    ax.set_title(f'{title}\nprag {int(thr)} m pešice (ilustrativno)', fontsize=10, loc='left', color='#191919')
h = [Patch(facecolor=seq[0], label='do pola praga'), Patch(facecolor=seq[1], label='do praga'), Patch(facecolor=seq[2], label='do dvostrukog praga'),
     Patch(facecolor=seq[3], label='više od dvostrukog praga'), plt.Line2D([], [], marker='o', ls='none', markerfacecolor='#f47230', markeredgecolor='#ffffff', markersize=7, label='postojeći sadržaj (OSM, neprovereno)')]
fig.legend(handles=h, loc='lower center', bbox_to_anchor=(0.5, 0.025), ncol=5, fontsize=8.5, frameon=False, title='Prosečna mrežna udaljenost ciljne grupe u kvadratu 250 m, u odnosu na prag', title_fontsize=9)
fig.suptitle('Pešačka dostupnost u jezgru obuhvata (Borča, Ovča, Krnjača, Kotež, Reva)', fontsize=13, x=0.01, ha='left', color='#191919')
fig.text(0.01, 0.005, 'Stanovništvo: model V2 (RZS mreža 1 km² raspoređena na OSM zgrade). Ciljne grupe: ravnomeran udeo u naselju. Mreža i sadržaji: © OpenStreetMap saradnici. Stanje 4.12.2026.', fontsize=7, color='#666666')
plt.tight_layout(rect=(0, 0.07, 1, 0.95))
plt.savefig('/mnt/user-data/outputs/dostupnost_pesacenje_4_kategorije.png', facecolor='#ffffff')
print('ok')
