"""Pešačka i automobilska mreža iz OSM (scipy sparse grafovi)."""
import glob, warnings
import numpy as np, pandas as pd, geopandas as gpd
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
warnings.filterwarnings('ignore')
from load_osm import load, RAW

OUT = '/home/claude/out'
NOFOOT = {'motorway', 'motorway_link', 'trunk', 'trunk_link', 'construction', 'proposed', 'raceway', 'bus_guideway',
          'platform', 'abandoned', 'razed', 'bridleway', 'corridor', 'elevator', 'busway', 'via_ferrata'}
CAR = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'service',
       'road', 'motorway_link', 'trunk_link', 'primary_link', 'secondary_link', 'tertiary_link'}
# Ilustrativne brzine (km/h) po klasi puta kada maxspeed nije upisan; gradski uslovi, bez gužve
SPEED = {'motorway': 90, 'motorway_link': 50, 'trunk': 70, 'trunk_link': 40, 'primary': 50, 'primary_link': 35,
         'secondary': 40, 'secondary_link': 30, 'tertiary': 35, 'tertiary_link': 25, 'unclassified': 30,
         'residential': 25, 'living_street': 10, 'service': 15, 'road': 25}
WALK_KMH = 4.5


def _edges(H, mode):
    rows = []
    for r in H.itertuples(index=False):
        g = r.geometry
        hw = r.highway
        tags = r._asdict()
        if mode == 'walk':
            if hw in NOFOOT: continue
            if str(tags.get('foot')) in ('no', 'private'): continue
            if str(tags.get('access')) in ('no', 'private') and str(tags.get('foot')) not in ('yes', 'designated', 'permissive'): continue
            ow = False
        else:
            if hw not in CAR: continue
            if str(tags.get('access')) in ('no', 'private', 'agricultural', 'forestry', 'delivery'): continue
            if str(tags.get('motor_vehicle')) in ('no', 'private', 'agricultural') or str(tags.get('motorcar')) in ('no', 'private'): continue
            if hw == 'service' and str(tags.get('service')) in ('parking_aisle', 'drive-through'): pass
            ow = str(tags.get('oneway')) in ('yes', '1', 'true') or str(tags.get('junction')) == 'roundabout' or hw in ('motorway',)
            rev = str(tags.get('oneway')) == '-1'
            ms = pd.to_numeric(str(tags.get('maxspeed')).split(' ')[0], errors='coerce')
            v = ms if (np.isfinite(ms) and ms > 0) else SPEED.get(hw, 25)
            v = min(v, SPEED.get(hw, 25) * 1.2)  # konzervativno: ne brže od 1,2 × ilustrativne brzine klase
        cs = list(g.coords)
        for a, b in zip(cs[:-1], cs[1:]):
            L = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
            if mode == 'walk':
                rows.append((a, b, L, False))
            else:
                t = L / (v / 3.6) / 60.0  # minuta
                if rev: rows.append((b, a, t, True))
                else: rows.append((a, b, t, ow))
    return rows


def build(mode):
    if mode == 'walk':
        files = sorted(glob.glob(f'{RAW}/highways_tile*.json')) + sorted(glob.glob(f'{RAW}/ext/highways_strip*.json'))
    else:
        files = sorted(glob.glob(f'{RAW}/highways_tile*.json')) + sorted(glob.glob(f'{RAW}/ext/highways_strip*.json')) + sorted(glob.glob(f'{RAW}/ext/car_tile*.json'))
    H = load(files, as_area=False)
    H = H[H.geometry.type == 'LineString']
    for c in ['foot', 'access', 'oneway', 'junction', 'maxspeed', 'motor_vehicle', 'motorcar', 'service']:
        if c not in H: H[c] = None
    H = H[['highway', 'foot', 'access', 'oneway', 'junction', 'maxspeed', 'motor_vehicle', 'motorcar', 'service', 'geometry']]
    E = _edges(H, mode)
    keys = {}
    def kid(p):
        k = (round(p[0], 1), round(p[1], 1))
        if k not in keys: keys[k] = len(keys)
        return keys[k]
    u = np.array([kid(a) for a, _, _, _ in E]); v = np.array([kid(b) for _, b, _, _ in E])
    w = np.array([x for _, _, x, _ in E]); ow = np.array([o for _, _, _, o in E])
    n = len(keys)
    # neusmeren za pešačenje; za automobil dodaj obrnut smer gde nije jednosmerno
    uu = np.concatenate([u, v[~ow]]); vv = np.concatenate([v, u[~ow]]); ww = np.concatenate([w, w[~ow]])
    ww = np.maximum(ww, 1e-6)
    M = coo_matrix((ww, (uu, vv)), shape=(n, n)).tocsr()
    xy = np.array(list(keys.keys()))
    return M, xy


if __name__ == '__main__':
    import pickle
    from scipy.sparse.csgraph import connected_components
    for mode in ['walk', 'car']:
        M, xy = build(mode)
        nc, lab = connected_components(M, directed=(mode == 'car'), connection='strong' if mode == 'car' else 'weak')
        big = np.bincount(lab).argmax()
        print(mode, 'čvorova', M.shape[0], 'grana', M.nnz, 'komponenti', nc, 'u najvećoj', round((lab == big).mean(), 4))
        pickle.dump({'M': M, 'xy': xy, 'lab': lab, 'big': big}, open(f'{OUT}/net_{mode}.pkl', 'wb'))
