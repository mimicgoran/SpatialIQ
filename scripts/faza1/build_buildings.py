"""Spajanje svih OSM zgrada (pločice i dopunske trake), deduplikacija, osnovni atributi."""
import glob, warnings, pandas as pd, geopandas as gpd, numpy as np
warnings.filterwarnings('ignore')
from load_osm import load, RAW
files = sorted(glob.glob(f"{RAW}/buildings_tile*.json")) + sorted(glob.glob(f"{RAW}/ext/buildings_strip*.json"))
B = load(files)
B = B[B.geometry.type.isin(['Polygon', 'MultiPolygon'])].copy()
B['area'] = B.area
B['rp'] = B.representative_point()
G = gpd.read_file('/home/claude/out/grid.gpkg')
U = gpd.read_file('/home/claude/out/units.gpkg')
left = U[U.kind != 'naselje (cela)']
pts = gpd.GeoDataFrame({'i': B.index}, geometry=B.rp.values, crs=B.crs)
jg = gpd.sjoin(pts, G[['grd', 'geometry']], predicate='within').drop_duplicates('i').set_index('i')
B['grd'] = jg['grd'].reindex(B.index)
ju = gpd.sjoin(pts, left[['name_lat', 'geometry']], predicate='within').drop_duplicates('i').set_index('i')
B['unit'] = ju['name_lat'].reindex(B.index)
keep = ['osm_type', 'osm_id', 'building', 'building:levels', 'building:levels:underground', 'roof:levels', 'height', 'building:use', 'name',
        'amenity', 'shop', 'addr:street', 'addr:housenumber', 'start_date', 'area', 'grd', 'unit', 'geometry']
for k in keep:
    if k not in B: B[k] = np.nan
B = B[keep]
B.to_parquet('/home/claude/out/buildings_all.parquet')
print('zgrada ukupno', len(B), '| u celijama mreze', B.grd.notna().sum(), '| na levoj obali', B.unit.notna().sum())
