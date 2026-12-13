"""Utilitas bersama endpoint Geotag DAS.

Semua angka spasial memakai EPSG:4326 (longitude, latitude) dan GeoJSON.
"""

import hashlib
import json
import math
import random
import shutil

import frappe
from frappe.utils import flt

# Batas jumlah fitur per permintaan. Tanpa PostGIS, penyaringan bbox terjadi
# di Python setelah query, jadi query tanpa batas berisiko menarik seluruh tabel.
DEFAULT_FEATURE_LIMIT = 5000
MAX_FEATURE_LIMIT = 20000


def parse_json(value):
    """Terima JSON string (field Code/Small Text) atau objek Python."""
    if value is None or value == "":
        return None
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, str):
        try:
            return json.loads(value)
        except (TypeError, ValueError):
            return None
    return None


def valid_bbox(value):
    """Kembalikan `[west, south, east, north]` atau None bila tidak valid.

    Nilai harus berada di rentang EPSG:4326 dan tersusun barat→timur,
    selatan→utara. Bbox yang melintasi antimeridian belum didukung.
    """
    box = parse_json(value)
    if not isinstance(box, (list, tuple)) or len(box) != 4:
        return None
    try:
        west, south, east, north = [flt(item) for item in box]
    except (TypeError, ValueError):
        return None
    if not all(math.isfinite(item) for item in (west, south, east, north)):
        return None
    if not (-180 <= west <= 180 and -180 <= east <= 180):
        return None
    if not (-90 <= south <= 90 and -90 <= north <= 90):
        return None
    if west > east or south > north:
        return None
    return [west, south, east, north]


def clamp_limit(value, default=DEFAULT_FEATURE_LIMIT, maximum=MAX_FEATURE_LIMIT):
    """Batasi `limit` permintaan ke rentang 1..`maximum`."""
    if value in (None, ""):
        return default
    try:
        requested = int(float(value))
    except (TypeError, ValueError):
        return default
    return max(1, min(requested, maximum))


def bbox_intersects(a, b):
    """True bila dua bbox beririsan (atau bersentuhan)."""
    if not a or not b:
        return True
    return a[2] >= b[0] and a[0] <= b[2] and a[3] >= b[1] and a[1] <= b[3]


def point_in_bbox(lng, lat, box):
    if not box:
        return True
    return box[0] <= lng <= box[2] and box[1] <= lat <= box[3]


def gdal_available() -> bool:
    """True bila `ogr2ogr` dan `gdalinfo` tersedia di server."""
    return all(shutil.which(binary) for binary in ("ogr2ogr", "gdalinfo"))


def seeded_random(seed: str) -> random.Random:
    """PRNG deterministik lintas proses (tidak bergantung PYTHONHASHSEED)."""
    digest = hashlib.md5(str(seed).encode("utf-8")).hexdigest()
    return random.Random(int(digest, 16))


def point_feature(lng, lat, properties):
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [flt(lng), flt(lat)]},
        "properties": properties,
    }


def polygon_feature(boundary, properties):
    geometry = parse_json(boundary)
    if not isinstance(geometry, dict) or not geometry.get("type"):
        return None
    return {"type": "Feature", "geometry": geometry, "properties": properties}


def cluster_points(points, zoom):
    """Klaster grid sederhana untuk zoom rendah (perilaku sama dengan mock)."""
    if zoom >= 12:
        return {"type": "FeatureCollection", "features": points}

    cell_size = 360 / (2 ** (zoom + 2))
    buckets = {}

    for point in points:
        lng, lat = point["geometry"]["coordinates"]
        key = (int(lng // cell_size), int(lat // cell_size))
        bucket = buckets.get(key)
        if bucket:
            bucket["lng"] += lng
            bucket["lat"] += lat
            bucket["count"] += 1
        else:
            buckets[key] = {"lng": lng, "lat": lat, "count": 1}

    features = []
    for bucket in buckets.values():
        count = bucket["count"]
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [bucket["lng"] / count, bucket["lat"] / count],
                },
                "properties": {"cluster": True, "point_count": count},
            }
        )
    return {"type": "FeatureCollection", "features": features}


def rows(doctype, fields, filters=None, limit=None, order_by=None, ignore_permissions=False):
    if ignore_permissions:
        return frappe.get_all(
            doctype,
            fields=fields,
            filters=filters or None,
            order_by=order_by,
            limit_page_length=limit or None,
            ignore_permissions=True,
        )
    return frappe.get_list(
        doctype,
        fields=fields,
        filters=filters or None,
        order_by=order_by,
        limit_page_length=limit or None,
    )


EARTH_RADIUS_M = 6371008.8


def haversine_m(lng1, lat1, lng2, lat2):
    """Jarak great-circle dua titik EPSG:4326 dalam meter."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = phi2 - phi1
    d_lambda = math.radians(lng2 - lng1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(min(1.0, a)))


def _ring_contains(lng, lat, ring):
    """Ray casting untuk satu ring tertutup."""
    inside = False
    count = len(ring)
    if count < 3:
        return False
    for index in range(count):
        x1, y1 = ring[index][0], ring[index][1]
        x2, y2 = ring[(index + 1) % count][0], ring[(index + 1) % count][1]
        crosses = (y1 > lat) != (y2 > lat)
        if crosses:
            x_at = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
            if lng < x_at:
                inside = not inside
    return inside


def point_in_polygon(lng, lat, geometry):
    """True bila (lng, lat) di dalam Polygon/MultiPolygon; lubang = luar."""
    if not isinstance(geometry, dict):
        return False
    geom_type = geometry.get("type")
    coordinates = geometry.get("coordinates")
    if not isinstance(coordinates, (list, tuple)):
        return False

    if geom_type == "Polygon":
        polygons = [coordinates]
    elif geom_type == "MultiPolygon":
        polygons = coordinates
    else:
        return False

    for polygon in polygons:
        if not isinstance(polygon, (list, tuple)) or not polygon:
            continue
        if not _ring_contains(lng, lat, polygon[0]):
            continue
        if any(_ring_contains(lng, lat, hole) for hole in polygon[1:]):
            continue
        return True
    return False