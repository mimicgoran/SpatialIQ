"""Pomoćne funkcije: sklapanje OSM relacija (out geom) u shapely poligone."""
from shapely.geometry import LineString, Polygon, MultiPolygon
from shapely.ops import linemerge, polygonize, unary_union

def relation_to_polygon(rel):
    outers, inners = [], []
    for m in rel.get('members', []):
        if m.get('type') != 'way' or 'geometry' not in m:
            continue
        coords = [(p['lon'], p['lat']) for p in m['geometry']]
        if len(coords) < 2:
            continue
        (inners if m.get('role') == 'inner' else outers).append(LineString(coords))
    def build(lines):
        if not lines:
            return None
        polys = list(polygonize(linemerge(unary_union(lines))))
        return unary_union(polys) if polys else None
    outer = build(outers)
    if outer is None:
        return None
    inner = build(inners)
    return outer.difference(inner) if inner is not None else outer

def way_to_polygon(way):
    coords = [(p['lon'], p['lat']) for p in way.get('geometry', [])]
    if len(coords) >= 4 and coords[0] == coords[-1]:
        return Polygon(coords)
    return None
