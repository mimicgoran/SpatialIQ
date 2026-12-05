# Skripta početne provere izvodljivosti (4.12.2026). Putanje su iz radnog okruženja u oblaku; za lokalni rad zameniti RAW i /home/claude/out putanjama projekta.
"""Učitavanje sirovih Overpass JSON fajlova u GeoDataFrame-ove (EPSG:32634)."""
import json, glob, sys, os
import geopandas as gpd
from shapely.geometry import Point, LineString, Polygon
sys.path.insert(0, os.path.dirname(__file__))
from osm_geom import relation_to_polygon

RAW = "/mnt/user-data/uploads/AI planer/data/raw/osm"
CRS = 32634


def _geom(e, as_area=True):
    t = e['type']
    if t == 'node':
        return Point(e['lon'], e['lat'])
    if t == 'way':
        coords = [(p['lon'], p['lat']) for p in e.get('geometry', [])]
        if len(coords) < 2:
            return None
        if as_area and len(coords) >= 4 and coords[0] == coords[-1]:
            return Polygon(coords)
        return LineString(coords)
    if t == 'relation':
        return relation_to_polygon(e)
    return None


def load(files, as_area=True, dedupe=True):
    rows, seen = [], set()
    for f in files:
        d = json.load(open(f, encoding='utf-8'))
        for e in d['elements']:
            key = (e['type'], e['id'])
            if dedupe and key in seen:
                continue
            seen.add(key)
            g = _geom(e, as_area)
            if g is None:
                continue
            r = {'osm_type': e['type'], 'osm_id': e['id'], 'geometry': g}
            r.update({k: v for k, v in e.get('tags', {}).items()})
            rows.append(r)
    gdf = gpd.GeoDataFrame(rows, geometry='geometry', crs=4326)
    return gdf.to_crs(CRS)


def admin():
    return load([f"{RAW}/admin_palilula.json"])


def buildings():
    return load(sorted(glob.glob(f"{RAW}/buildings_tile*.json")))


def highways():
    return load(sorted(glob.glob(f"{RAW}/highways_tile*.json")), as_area=False)


def pois():
    return load([f"{RAW}/poi_wide.json"])


def landuse_addr_water():
    return load([f"{RAW}/landuse_addr_water.json"])
