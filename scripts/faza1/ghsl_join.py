import numpy as np, pandas as pd, geopandas as gpd
from pyproj import Transformer
q = np.load('/home/claude/out/ghsl_anbh_q.npy')
R0, C0 = 36613, 196833
B = gpd.read_parquet('/home/claude/out/buildings_all.parquet')
rp = B.geometry.representative_point().to_crs(4326)
X, Y = Transformer.from_crs(4326, 'ESRI:54009', always_xy=True).transform(rp.x.values, rp.y.values)
col = np.floor((X + 18041000) / 100).astype(int) - C0
row = np.floor((9000000 - Y) / 100).astype(int) - R0
ok = (row >= 0) & (row < q.shape[0]) & (col >= 0) & (col < q.shape[1])
h = np.full(len(B), np.nan)
h[ok] = q[row[ok], col[ok]] / 2.0
B['ghsl_h'] = h
B['ghsl_px'] = np.where(ok, (row + R0).astype(str) + '_' + (col + C0).astype(str), None)
B.to_parquet('/home/claude/out/buildings_all.parquet')
lv = pd.to_numeric(B['building:levels'], errors='coerce')
K = B[lv.notna() & B.ghsl_h.notna() & B.unit.notna()].assign(lv=lv)
print('zgrade sa OSM spratnošću i GHSL vrednošću (leva obala):', len(K))
print(K.groupby(pd.cut(K.lv, [0, 1, 2, 3, 5, 8, 20]))['ghsl_h'].describe()[['count', 'mean', '50%']].round(1).to_string())
print('korelacija lv~ghsl_h:', round(K[['lv', 'ghsl_h']].corr().iloc[0, 1], 2))
A = B[B.unit.notna()]
print('\nGHSL visina po tipu zgrade (leva obala):')
print(A.groupby('building')['ghsl_h'].describe()[['count', 'mean', '50%', 'max']].sort_values('count', ascending=False).head(5).round(1).to_string())
