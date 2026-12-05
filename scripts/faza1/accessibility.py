"""Mrežna dostupnost po kategoriji: pešačenje (m) i automobil (min), pokazatelji za jezgro obuhvata."""
import pickle, warnings, json
import numpy as np, pandas as pd, geopandas as gpd
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
warnings.filterwarnings('ignore')
from taxonomy import CATS, COLS

OUT = '/home/claude/out'
T = pd.DataFrame(CATS, columns=COLS).set_index('id')
B = gpd.read_parquet(f'{OUT}/buildings_pop.parquet')
U = gpd.read_file(f'{OUT}/units.gpkg')
left = U[U.kind != 'naselje (cela)']
core = left[left.name_lat.isin(['Borča', 'Ovča']) | left.name_lat.str.startswith('Beograd (Palilula) –')].union_all()

# ---------- starosne grupe (ravnomeran udeo unutar naselja; petogodišnje grupe dele se linearno) ----------
age = pd.read_csv('/mnt/user-data/outputs/rzs_popis2022_starost_naselja_palilula.csv', dtype={'IDTer': str})
A = age.pivot_table(index='IDTer', columns='starost', values='vrednost', aggfunc='sum')
tot = A['0']
grp = pd.DataFrame({
    'deca_0_6': A['00-4'] + 0.4 * A['05-9'],
    'deca_7_14': 0.6 * A['05-9'] + A['10-14'],
    'mladi_15_18': 0.8 * A['15-19'],
    'deca_0_14': A['00-4'] + A['05-9'] + A['10-14'],
    'stariji_65': A[['65-69', '70-74', '75-79', '80-84', '85']].sum(axis=1),
    'odrasli_18': A['P18'],
})
grp['mladi_7_18'] = grp.deca_7_14 + grp.mladi_15_18
share = grp.div(tot, axis=0)
share['ukupno'] = 1.0
share.to_csv(f'{OUT}/age_shares.csv')
print('Udeli ciljnih grupa po naselju (RZS 2022, linearna podela petogodišnjih grupa):')
print(share.round(4).to_string())

D = B[B.unit.notna() & (B[['pop_V1', 'pop_V2', 'pop_V3']].fillna(0).sum(axis=1) > 0)].copy()
D['jezgro'] = D.geometry.representative_point().within(core)
D['nas_age_A'] = D.naselje  # varijanta A: Krnjača i Kotež dobijaju strukturu naselja Beograd (Palilula)
D['nas_age_B'] = D.naselje.replace({'791075': '704865'})  # varijanta B: struktura Borče
D['kolektivno'] = D.klasa.eq('kolektivno')
rp = D.geometry.representative_point()
dx, dy = rp.x.values, rp.y.values


def snap(net, X, Y):
    xy, lab, big = net['xy'], net['lab'], net['big']
    main = np.where(lab == big)[0]
    t_main = cKDTree(xy[main]); t_all = cKDTree(xy)
    d_m, i_m = t_main.query(np.c_[X, Y]); d_a, i_a = t_all.query(np.c_[X, Y])
    iso = (lab[i_a] != big) & (d_m - d_a > 50)
    return main[i_m], d_m, iso


F = gpd.read_file(f'{OUT}/facilities.gpkg')
F = F[F.status_rada != 'van upotrebe']
res = {}
for mode in ['walk', 'car']:
    net = pickle.load(open(f'{OUT}/net_{mode}.pkl', 'rb'))
    M = net['M']; Mt = M.T.tocsr()
    node, sd, iso = snap(net, dx, dy)
    D[f'snap_{mode}_m'] = sd; D[f'izolovano_{mode}'] = iso
    main = np.where(net['lab'] == net['big'])[0]
    tmain = cKDTree(net['xy'][main])
    for cat in T.index:
        Fc = F[F.kategorija == cat]
        if mode == 'walk' and pd.isna(T.at[cat, 'prag_pesacenje_m']):
            continue
        if len(Fc) == 0:
            continue
        src, src_off = [], []
        for g in Fc.geometry:
            if g.geom_type == 'Point':
                d, i = tmain.query([g.x, g.y]); src.append(main[i]); src_off.append(d)
            else:
                ring = g.boundary
                pts_r = ring.interpolate(np.linspace(0, 1, max(4, int(ring.length // 25))), normalized=True)
                cand = tmain.query_ball_point(np.array([[p.x, p.y] for p in pts_r]), r=25)
                ids = sorted({main[j] for c in cand for j in c})
                if ids:
                    src += ids; src_off += [0.0] * len(ids)
                else:
                    p = g.representative_point(); d, i = tmain.query([p.x, p.y]); src.append(main[i]); src_off.append(d)
        src = np.array(src); src_off = np.array(src_off)
        # najmanji pomak po čvoru
        o = pd.Series(src_off).groupby(src).min()
        src_u = o.index.values
        if mode == 'walk':
            dist = dijkstra(M, directed=False, indices=src_u, min_only=True, limit=8000)
            val = dist[node] + sd  # + pešački prilaz od zgrade do mreže
        else:
            dist = dijkstra(Mt, directed=True, indices=src_u, min_only=True, limit=45)
            val = dist[node]  # vreme vožnje; prilaz pešice nije uključen
        val[~np.isfinite(val)] = np.nan
        D[f'{mode}_{cat}'] = val
    print(mode, 'gotovo')

# ---------- pokazatelji ----------
def wq(x, w, q):
    m = np.isfinite(x) & (w > 0)
    if m.sum() == 0: return np.nan
    o = np.argsort(x[m]); cw = np.cumsum(w[m][o]); return float(x[m][o][np.searchsorted(cw, q * cw[-1])])

rows = []
J = D[D.jezgro]
for cat, t in T.iterrows():
    g = t.ciljna_grupa
    for mode, thr in [('walk', t.prag_pesacenje_m), ('car', t.prag_automobil_min)]:
        col = f'{mode}_{cat}'
        if col not in J or pd.isna(thr): continue
        for v in ['V1', 'V2', 'V3']:
            for av in (['A', 'B'] if g != 'ukupno' else ['A']):
                sh = share[g].reindex(J[f'nas_age_{av}']).values
                w = J[f'pop_{v}'].fillna(0).values * sh
                if g in ('deca_0_6', 'deca_7_14', 'mladi_15_18', 'deca_0_14', 'mladi_7_18'):
                    w = np.where(J.kolektivno.values, 0, w)
                x = J[col].values
                tot_w = w.sum(); unk = w[~np.isfinite(x)].sum()
                inside = w[np.isfinite(x) & (x <= thr)].sum()
                rows.append(dict(kategorija=cat, nacin=mode, prag=thr, varijanta=v, starost_var=av, ciljna_grupa=g,
                                 ciljna_ukupno=tot_w, unutar=inside, van=tot_w - inside - unk, nedostupno_u_mrezi=unk,
                                 udeo_unutar=inside / tot_w if tot_w else np.nan,
                                 prosek_ponderisan=float(np.nansum(np.where(np.isfinite(x), x, 0) * w) / w[np.isfinite(x)].sum()) if w[np.isfinite(x)].sum() else np.nan,
                                 p90=wq(x, w, 0.9)))
R = pd.DataFrame(rows)
R.to_csv(f'{OUT}/indicators_core.csv', index=False)
keepcols = ['osm_id', 'unit', 'jezgro', 'naselje', 'klasa', 'kolektivno', 'pop_V1', 'pop_V2', 'pop_V3', 'snap_walk_m', 'izolovano_walk', 'snap_car_m', 'izolovano_car'] + [c for c in D.columns if c.startswith('walk_') or c.startswith('car_')] + ['geometry']
D[keepcols].to_parquet(f'{OUT}/demand_access.parquet')
print('Zgrade sa stanovnicima (leva obala):', len(D), '| u jezgru:', int(D.jezgro.sum()))
print('Zgrade koje se vezuju na izolovan deo pešačke mreže:', int(D.izolovano_walk.sum()), '| stanovnika (V2):', round(D.loc[D.izolovano_walk, 'pop_V2'].sum()))
S = R[(R.varijanta == 'V2') & (R.starost_var == 'A')].copy()
S['naziv'] = S.kategorija.map(T.naziv)
S = S.pivot_table(index=['kategorija', 'ciljna_grupa'], columns='nacin', values=['udeo_unutar', 'prosek_ponderisan', 'p90', 'ciljna_ukupno'])
print(S.round(2).to_string())
sens = R[(R.starost_var == 'A')].pivot_table(index=['kategorija', 'nacin'], columns='varijanta', values='udeo_unutar')
sens['raspon_pp'] = (sens.max(axis=1) - sens.min(axis=1)) * 100
print('\nOsetljivost udela unutar praga na varijantu raspodele (procentni poeni):')
print(sens.round(3).sort_values('raspon_pp', ascending=False).head(12).to_string())
