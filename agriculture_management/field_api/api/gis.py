"""Endpoint peta & monitoring Geotag DAS, membaca DocType nyata."""

import json
import os

import frappe
from frappe.utils import add_days, cstr, flt, getdate

from ._utils import (
    bbox_intersects,
    clamp_limit,
    cluster_points,
    gdal_available,
    parse_json,
    point_feature,
    point_in_bbox,
    point_in_polygon,
    polygon_feature,
    rows,
    valid_bbox,
)

# Role yang boleh memutuskan validasi geotag. Surveyor boleh menulis data
# tanaman, tetapi tidak boleh menyetujui/menolak hasil kerjanya sendiri.
REVIEW_ROLES = frozenset({"Administrator", "System Manager", "Master Admin", "Admin"})
BOUNDARY_WRITE_ROLES = frozenset({"Administrator", "System Manager", "Master Admin", "Admin"})

LAYER_FIELDS = {
    "farm": (
        "Farm",
        ["name", "farm_name", "farm_code", "total_area", "status", "boundary", "bbox"],
        "polygon",
    ),
    "farm_plot": (
        "Farm Plot",
        ["name", "plot_name", "plot_code", "farm", "area", "boundary", "bbox"],
        "polygon",
    ),
    "plant_geotag": (
        "Plant Geotag",
        [
            "name",
            "kode",
            "farm_plot",
            "crop",
            "kondisi",
            "status_validasi",
            "longitude",
            "latitude",
        ],
        "point",
    ),
    "waypoint": (
        "Waypoint",
        ["name", "kode", "nama", "tipe", "longitude", "latitude", "catatan"],
        "point",
    ),
    "farm_activity": (
        "Farm Activity",
        [
            "name",
            "activity_type",
            "farm",
            "farm_plot",
            "activity_date",
            "status",
            "longitude",
            "latitude",
        ],
        "point",
    ),
    "harvest_record": (
        "Harvest Record",
        [
            "name",
            "crop",
            "farm",
            "farm_plot",
            "harvest_date",
            "status",
            "total_net_weight",
            "longitude",
            "latitude",
        ],
        "point",
    ),
    "irrigation_log": (
        "Irrigation Log",
        ["name", "farm_plot", "irrigation_date", "method", "water_volume"],
        "point",
    ),
    "farm_expense": (
        "Farm Expense",
        ["name", "farm", "expense_date", "expense_category", "amount", "status"],
        "point",
    ),
    "crop_observation": (
        "Crop Observation",
        [
            "name",
            "farm",
            "farm_plot",
            "observation_date",
            "condition",
            "growth_stage",
            "plant_height_cm",
            "longitude",
            "latitude",
        ],
        "point",
    ),
    "soil_test": (
        "Soil Test",
        ["name", "farm", "farm_plot", "test_date", "ph", "nitrogen", "phosphorus", "potassium"],
        "point",
    ),
    "plant_health": (
        "Plant Health Assessment",
        [
            "name",
            "farm",
            "farm_plot",
            "assessment_date",
            "health_status",
            "health_score",
            "longitude",
            "latitude",
        ],
        "point",
    ),
}


def _normalise_filters(filters):
    """Terima list/dict filter Frappe; teruskan apa adanya bila valid."""
    if not filters:
        return None
    if isinstance(filters, (list, tuple)):
        return list(filters)
    if isinstance(filters, dict):
        return filters
    return None


def _with_doctype(row, doctype):
    data = dict(row)
    data["doctype"] = doctype
    return data


def _display_name(doctype, row):
    """Nama tampilan manusiawi (bukan `name` hash) untuk label marker/popup."""

    def g(key):
        if isinstance(row, dict):
            return row.get(key)
        return getattr(row, key, None)

    if doctype == "Farm":
        return cstr(g("farm_name") or g("name") or "")
    if doctype == "Farm Plot":
        return cstr(g("plot_name") or g("plot_code") or g("name") or "")
    if doctype == "Plant Geotag":
        return cstr(g("kode") or g("name") or "")
    if doctype == "Waypoint":
        return cstr(g("nama") or g("kode") or g("name") or "")
    if doctype == "Farm Activity":
        return cstr(g("activity_type") or g("name") or "")
    if doctype == "Harvest Record":
        return cstr(g("crop") or g("name") or "")
    if doctype == "Irrigation Log":
        return cstr(g("farm_plot") or g("name") or "")
    if doctype == "Farm Expense":
        return cstr(g("expense_category") or g("name") or "")
    if doctype in ("Crop Observation", "Plant Health Assessment"):
        return cstr(g("farm_plot") or g("name") or "")
    if doctype == "Soil Test":
        return cstr(g("farm_plot") or g("farm") or g("name") or "")
    if doctype == "Device":
        return cstr(g("device_id") or g("name") or "")
    return cstr(g("name") or "")


def _is_missing_coordinate(lng, lat):
    """(0,0) dipakai sebagai sentinel data kosong pada data lama."""
    return abs(lng) < 1e-9 and abs(lat) < 1e-9


def _first_ring(boundary):
    """Ring terluar dari GeoJSON Polygon/MultiPolygon (atau None)."""
    if not isinstance(boundary, dict):
        return None
    coords = boundary.get("coordinates")
    if isinstance(coords, list) and coords and isinstance(coords[0], list):
        ring = coords[0]
        if len(ring) > 0 and isinstance(ring[0], list):
            return ring
        # MultiPolygon: [[[ [x,y], ... ]]]
        if ring and isinstance(ring[0], list) and ring[0] and isinstance(ring[0][0], list):
            return ring[0]
    return None


def _bbox_or_none(value):
    """`valid_bbox` untuk JSON, plus kompatibilitas teks "w,s,e,n" lama."""
    box = valid_bbox(value)
    if box:
        return box
    if isinstance(value, str) and "," in value:
        return valid_bbox(value.split(","))
    return None


def _centroid_for(doctype, name):
    """Pusat geometri dokumen (Farm/Farm Plot): pusat bbox, lalu rata-rata ring."""
    if not name:
        return None
    row = frappe.db.get_value(doctype, name, ["boundary", "bbox"], as_dict=True)
    if not row:
        return None
    box = _bbox_or_none(row.get("bbox"))
    if box:
        return [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]
    boundary = parse_json(row.get("boundary")) if row.get("boundary") else None
    ring = _first_ring(boundary)
    if not ring:
        return None
    try:
        lon = sum(float(point[0]) for point in ring) / len(ring)
        lat = sum(float(point[1]) for point in ring) / len(ring)
    except (TypeError, ValueError, IndexError):
        return None
    return [lon, lat]


def _plot_centroid(plot_name):
    return _centroid_for("Farm Plot", plot_name)


def _farm_centroid(farm_name):
    return _centroid_for("Farm", farm_name)


def _translate_farm_filter(doctype, filters):
    """Petakan filter `farm` ke kolom yang benar.

    Plant Geotag tidak punya kolom `farm`; agar scope Farm/Provinsi konsisten,
    terjemahkan `farm = X` / `farm in [..]` menjadi `farm_plot in [plot X]`.
    """
    if not isinstance(filters, (list, tuple)) or not filters:
        return filters
    farm_filter = None
    rest = []
    for item in filters:
        if isinstance(item, (list, tuple)) and len(item) == 3 and item[0] == "farm":
            farm_filter = item
        else:
            rest.append(item)
    if farm_filter is None or doctype not in ("Plant Geotag", "Irrigation Log"):
        return list(filters)

    op, value = farm_filter[1], farm_filter[2]
    if op == "=":
        farms = [value]
    elif op == "in":
        farms = list(value or [])
    else:
        return list(filters)

    plots = []
    for farm in farms:
        plots.extend(_plot_names_for_farm(farm))
    if not plots:
        rest.append(["farm_plot", "=", "__none__"])
    else:
        rest.append(["farm_plot", "in", plots])
    return rest


def collect_features(
    layer,
    box=None,
    zoom_value=12,
    filters=None,
    limit_value=None,
    fields=None,
    ignore_permissions=False,
):
    """Bangun FeatureCollection untuk satu layer.

    Dipakai endpoint privat (`get_features`) dan endpoint publik
    (`share.get_public_features`) agar logika bbox/klaster tidak berbeda.
    """
    if layer not in LAYER_FIELDS:
        frappe.throw(f"Layer peta tidak dikenal: {layer}", frappe.ValidationError)

    doctype, default_fields, geometry = LAYER_FIELDS[layer]
    limit_value = clamp_limit(limit_value)
    filters = _translate_farm_filter(doctype, filters)
    records = rows(
        doctype,
        fields or default_fields,
        filters=filters,
        limit=limit_value,
        ignore_permissions=ignore_permissions,
    )
    # `rows` dibatasi sebelum penyaringan bbox; penanda ini memberi tahu klien
    # bahwa hasil mungkin terpotong, bukan bahwa seluruh viewport sudah termuat.
    truncated = len(records) >= limit_value

    features = []
    for row in records:
        props = _with_doctype(row, doctype)
        props["label"] = _display_name(doctype, row)

        if geometry == "polygon":
            row_box = valid_bbox(row.get("bbox"))
            if box and not bbox_intersects(row_box, box):
                continue
            feature = polygon_feature(row.get("boundary"), props)
            if feature:
                features.append(feature)
            continue

        lng = flt(row.get("longitude"))
        lat = flt(row.get("latitude"))
        # Aktivitas/panen boleh tidak menyimpan koordinat: pakai pusat plotnya.
        if _is_missing_coordinate(lng, lat):
            centroid = _plot_centroid(row.get("farm_plot"))
            if not centroid and row.get("farm"):
                centroid = _farm_centroid(row.get("farm"))
            if centroid:
                lng, lat = centroid
        if _is_missing_coordinate(lng, lat):
            continue
        if not point_in_bbox(lng, lat, box):
            continue
        props["posisi"] = [lng, lat]
        features.append(point_feature(lng, lat, props))

    if geometry == "point":
        collection = cluster_points(features, zoom_value or 12)
    else:
        collection = {"type": "FeatureCollection", "features": features}
    collection["meta"] = {"limit": limit_value, "truncated": truncated}
    return collection


@frappe.whitelist()
def get_features(layer="plant_geotag", bbox=None, zoom=12, filters=None, limit=None):
    """GeoJSON fitur untuk satu layer pada viewport + zoom tertentu."""
    box = None
    if bbox not in (None, "", []):
        box = valid_bbox(bbox)
        if box is None:
            frappe.throw(
                "BBox tidak valid; gunakan [barat, selatan, timur, utara] pada EPSG:4326.",
                frappe.ValidationError,
            )
    return collect_features(
        layer,
        box=box,
        zoom_value=flt(zoom) or 12,
        filters=_normalise_filters(filters),
        limit_value=clamp_limit(limit),
    )


def _count(doctype, filters):
    return frappe.db.count(doctype, filters or None)


def _validasi_summary(doctype, filters):
    total = _count(doctype, filters)
    if not total:
        return None
    if _count(doctype, {**(filters or {}), "status_validasi": "Disetujui"}) == total:
        return "Disetujui"
    return "Perlu Review"


def _plot_names_for_farm(farm):
    return [item.name for item in rows("Farm Plot", ["name"], filters={"farm": farm})]


def _foto_rows(doc):
    photos = []
    for row in doc.get("foto") or []:
        item = row.as_dict() if hasattr(row, "as_dict") else dict(row)
        photos.append(
            {
                "url": item.get("foto"),
                "tanggal": cstr(item.get("waktu") or "")[:10] or None,
                "status_validasi": doc.get("status_validasi"),
                "catatan": item.get("keterangan") or "",
            }
        )
    return photos


@frappe.whitelist()
def get_feature_detail(doctype, name):
    """Detail satu fitur; bentuknya menyesuaikan doctype."""
    if not frappe.has_permission(doctype, "read", doc=name):
        frappe.throw("Tidak punya akses membaca data ini.", frappe.PermissionError)

    doc = frappe.get_doc(doctype, name)

    if doctype == "Plant Geotag":
        data = doc.as_dict()
        data["posisi"] = [flt(doc.longitude), flt(doc.latitude)]
        data["foto"] = _foto_rows(doc)
        data["label"] = cstr(doc.kode)
        if doc.crop:
            data["crop_label"] = cstr(
                frappe.db.get_value("Crop", doc.crop, "crop_name") or doc.crop
            )
        if doc.farm_plot:
            plot = frappe.db.get_value(
                "Farm Plot",
                doc.farm_plot,
                ["plot_name", "plot_code", "farm"],
                as_dict=True,
            )
            if plot:
                data["farm_plot_label"] = cstr(
                    plot.plot_name or plot.plot_code or doc.farm_plot
                )
                if plot.farm:
                    data["farm_label"] = cstr(
                        frappe.db.get_value("Farm", plot.farm, "farm_name") or plot.farm
                    )
        return data

    if doctype == "Farm":
        plot_names = _plot_names_for_farm(name)
        plant_filter = {"farm_plot": ["in", plot_names]} if plot_names else None
        return {
            "name": name,
            "doctype": "Farm",
            "label": cstr(doc.farm_name),
            "farm_name": doc.farm_name,
            "total_area": flt(doc.total_area),
            "status": doc.status,
            "jumlah_plot": _count("Farm Plot", {"farm": name}),
            "jumlah_tanaman": _count("Plant Geotag", plant_filter) if plant_filter else 0,
            "status_validasi": _validasi_summary("Plant Geotag", plant_filter) if plant_filter else None,
            "foto": [],
        }

    if doctype == "Farm Plot":
        plant_filter = {"farm_plot": name}
        return {
            "name": name,
            "doctype": "Farm Plot",
            "label": cstr(doc.plot_name),
            "farm": doc.farm,
            "farm_label": cstr(
                frappe.db.get_value("Farm", doc.farm, "farm_name") or doc.farm
            )
            if doc.farm
            else None,
            "area": flt(doc.area),
            "plant_count": _count("Plant Geotag", plant_filter),
            "status_validasi": _validasi_summary("Plant Geotag", plant_filter),
            "foto": [],
        }

    if doctype in (
        "Farm Activity",
        "Harvest Record",
        "Irrigation Log",
        "Farm Expense",
        "Crop Observation",
        "Soil Test",
        "Plant Health Assessment",
    ):
        data = doc.as_dict()
        lng = flt(doc.get("longitude"))
        lat = flt(doc.get("latitude"))
        if _is_missing_coordinate(lng, lat):
            centroid = _plot_centroid(doc.get("farm_plot"))
            if not centroid and doc.get("farm"):
                centroid = _farm_centroid(doc.get("farm"))
            if centroid:
                lng, lat = centroid
        if not _is_missing_coordinate(lng, lat):
            data["posisi"] = [lng, lat]
        data["label"] = _display_name(doctype, doc)
        data.setdefault("foto", [])
        if doc.get("farm_plot"):
            data["farm_plot_label"] = cstr(
                frappe.db.get_value("Farm Plot", doc.get("farm_plot"), "plot_name")
                or doc.get("farm_plot")
            )
        if doc.get("farm"):
            data["farm_label"] = cstr(
                frappe.db.get_value("Farm", doc.get("farm"), "farm_name") or doc.get("farm")
            )
        return data

    data = doc.as_dict()
    if doctype == "Waypoint":
        data["posisi"] = [flt(doc.longitude), flt(doc.latitude)]
    data["label"] = _display_name(doctype, doc)
    data.setdefault("foto", [])
    return data


@frappe.whitelist()
def save_boundary(doctype, name, boundary):
    """Simpan batas Farm/Farm Plot yang digambar di WebGIS.

    Hanya Admin/Master Admin. Mengembalikan bbox + peringatan tumpang tindih
    (perkiraan bbox) untuk plot dalam farm yang sama.
    """
    if doctype not in ("Farm", "Farm Plot"):
        frappe.throw("Hanya batas Farm/Farm Plot yang bisa disimpan.", frappe.ValidationError)
    if not frappe.has_permission(doctype, "write", doc=name):
        frappe.throw("Tidak punya akses mengubah batas ini.", frappe.PermissionError)
    if not set(frappe.get_roles()).intersection(BOUNDARY_WRITE_ROLES):
        frappe.throw(
            "Hanya Admin/Master Admin yang boleh mengubah batas.", frappe.PermissionError
        )

    polygon = _normalise_polygon(boundary)
    west, south, east, north = _ring_bbox(polygon["coordinates"][0])
    warnings = []
    if doctype == "Farm Plot":
        warnings = _boundary_overlap_warnings(name, [west, south, east, north])

    frappe.db.set_value(
        doctype,
        name,
        {"boundary": json.dumps(polygon), "bbox": f"{west},{south},{east},{north}"},
    )
    frappe.get_doc(doctype, name).add_comment(
        "Info", f"Batas diperbarui dari WebGIS oleh {frappe.session.user}."
    )
    frappe.clear_cache(doctype=doctype)
    return {
        "doctype": doctype,
        "name": name,
        "bbox": [west, south, east, north],
        "warnings": warnings,
    }


def _normalise_polygon(value):
    """Validasi + rapikan GeoJSON Polygon (ring ditutup, koordinat wajar)."""
    data = parse_json(value) if isinstance(value, str) else value
    if isinstance(data, dict) and data.get("type") == "Feature":
        data = data.get("geometry")
    if not isinstance(data, dict) or data.get("type") != "Polygon":
        frappe.throw("Batas harus GeoJSON Polygon.", frappe.ValidationError)
    coords = data.get("coordinates")
    if not isinstance(coords, list) or not coords or not isinstance(coords[0], list):
        frappe.throw("Koordinat polygon tidak valid.", frappe.ValidationError)
    points = []
    for point in coords[0]:
        if not isinstance(point, (list, tuple)) or len(point) < 2:
            frappe.throw("Titik polygon tidak valid.", frappe.ValidationError)
        lng, lat = flt(point[0]), flt(point[1])
        if not (-180 <= lng <= 180 and -90 <= lat <= 90):
            frappe.throw("Koordinat di luar rentang EPSG:4326.", frappe.ValidationError)
        points.append([lng, lat])
    if len(points) >= 2 and points[0] == points[-1]:
        points = points[:-1]
    if len(points) < 3:
        frappe.throw("Polygon butuh minimal 3 titik.", frappe.ValidationError)
    points.append([points[0][0], points[0][1]])
    return {"type": "Polygon", "coordinates": [points]}


def _ring_bbox(ring):
    lngs = [point[0] for point in ring]
    lats = [point[1] for point in ring]
    return min(lngs), min(lats), max(lngs), max(lats)


def _boundary_overlap_warnings(name, box):
    plot = frappe.db.get_value("Farm Plot", name, ["farm"], as_dict=True)
    if not plot or not plot.farm:
        return []
    warnings = []
    for other in rows(
        "Farm Plot", ["name", "plot_name", "bbox", "boundary"], filters={"farm": plot.farm}
    ):
        if other.get("name") == name:
            continue
        other_box = _bbox_or_none(other.get("bbox"))
        if not other_box:
            ring = _first_ring(parse_json(other.get("boundary")) if other.get("boundary") else None)
            if ring:
                other_box = _ring_bbox(ring)
        if other_box and bbox_intersects(other_box, box):
            warnings.append(
                f"Tumpang tindih (perkiraan) dengan plot {other.get('plot_name') or other.get('name')}."
            )
    return warnings


@frappe.whitelist()
def review_validation(doctype, name, keputusan, catatan=""):
    """Setujui/tolak validasi geotag Tanaman (review ulang diperbolehkan).

    Otorisasi diperiksa di server: pemilik role tulis (mis. Surveyor) tidak
    otomatis boleh menyetujui hasil kerjanya sendiri. Setiap keputusan dicatat
    sebagai komentar agar jejak audit terbaca di timeline dokumen.
    """
    if doctype != "Plant Geotag":
        frappe.throw("Review validasi hanya untuk Plant Geotag.", frappe.ValidationError)
    if not frappe.has_permission("Plant Geotag", "write", doc=name):
        frappe.throw("Tidak punya akses mengubah validasi.", frappe.PermissionError)
    roles = set(frappe.get_roles())
    if not roles.intersection(REVIEW_ROLES):
        frappe.throw(
            "Hanya Admin/Master Admin yang boleh menyetujui atau menolak validasi.",
            frappe.PermissionError,
        )
    if keputusan not in ("setujui", "tolak"):
        frappe.throw(f"Keputusan validasi tidak dikenal: {keputusan}", frappe.ValidationError)

    status = "Disetujui" if keputusan == "setujui" else "Ditolak"
    doc = frappe.get_doc("Plant Geotag", name)
    previous = doc.status_validasi
    doc.status_validasi = status
    doc.save()
    note = f"Validasi: {previous or '-'} → {status} oleh {frappe.session.user}."
    if catatan:
        note = f"{note} Catatan: {catatan}"
    doc.add_comment(comment_type="Info", text=note)
    return {"doctype": doctype, "name": name, "status_validasi": status, "catatan": catatan}


QUALITY_LIMIT = 5000


@frappe.whitelist()
def get_data_quality(limit=QUALITY_LIMIT):
    """Ringkasan kualitas data lapangan untuk panel WebGIS.

    Kategori: perlu review, tanaman di luar batas plot, dan plot tanpa tanaman.
    """
    limit_value = min(int(limit or QUALITY_LIMIT), QUALITY_LIMIT)

    review_items = [
        {
            "name": row.get("name"),
            "label": cstr(row.get("kode") or row.get("name")),
            "farm_plot": cstr(row.get("farm_plot") or ""),
        }
        for row in rows(
            "Plant Geotag",
            ["name", "kode", "farm_plot"],
            filters={"status_validasi": "Perlu Review"},
            limit=limit_value,
        )
    ]

    outside_items = []
    for plant in rows(
        "Plant Geotag",
        ["name", "kode", "farm_plot", "longitude", "latitude"],
        limit=limit_value,
    ):
        lng, lat = flt(plant.get("longitude")), flt(plant.get("latitude"))
        if _is_missing_coordinate(lng, lat):
            continue
        plot = frappe.db.get_value("Farm Plot", plant.get("farm_plot"), ["boundary"], as_dict=True)
        boundary = parse_json(plot.boundary) if plot and plot.boundary else None
        if boundary and not point_in_polygon(lng, lat, boundary):
            outside_items.append(
                {
                    "name": plant.get("name"),
                    "label": cstr(plant.get("kode") or plant.get("name")),
                    "farm_plot": cstr(plant.get("farm_plot") or ""),
                }
            )

    empty_items = []
    for plot in rows("Farm Plot", ["name", "plot_name", "farm"], limit=limit_value):
        if not frappe.db.count("Plant Geotag", {"farm_plot": plot.get("name")}):
            empty_items.append(
                {
                    "name": plot.get("name"),
                    "label": cstr(plot.get("plot_name") or plot.get("name")),
                    "farm": cstr(plot.get("farm") or ""),
                }
            )

    return {
        "perlu_review": {"count": len(review_items), "items": review_items},
        "outside_plot": {"count": len(outside_items), "items": outside_items},
        "empty_plot": {"count": len(empty_items), "items": empty_items},
    }


@frappe.whitelist()
def bulk_review_validation(names, keputusan, catatan=""):
    """Setujui/tolak banyak Plant Geotag sekaligus; per item dicatat di komentar."""
    if isinstance(names, str):
        names = json.loads(names)
    if not isinstance(names, list) or not names:
        frappe.throw("names harus berupa list.", frappe.ValidationError)

    results = []
    for name in names:
        try:
            results.append(review_validation("Plant Geotag", name, keputusan, catatan))
        except Exception as error:  # noqa: BLE001 - dilaporkan per item
            results.append({"name": name, "error": str(error)})
    updated = sum(1 for item in results if "error" not in item)
    return {"updated": updated, "results": results}


PLOT_METRIC_LIMIT = 5000


@frappe.whitelist()
def get_plot_metrics(farm=None):
    """Metrik per plot untuk choropleth: panen, biaya/ha, dan progres tanaman."""
    filters = {"farm": farm} if farm else None
    plots = rows(
        "Farm Plot",
        ["name", "plot_name", "area", "target_plants", "farm"],
        filters=filters,
        limit=PLOT_METRIC_LIMIT,
    )
    names = [plot["name"] for plot in plots]
    result = []
    if not names:
        return {"plots": result}

    def aggregate(sql):
        return {
            row["farm_plot"]: flt(row["total"])
            for row in frappe.db.sql(sql, {"plots": tuple(names)}, as_dict=True)
        }

    yield_map = aggregate(
        """
        SELECT farm_plot, SUM(total_net_weight) AS total
        FROM `tabHarvest Record`
        WHERE farm_plot IN %(plots)s
        GROUP BY farm_plot
        """
    )
    cost_map = aggregate(
        """
        SELECT farm_plot, SUM(total_cost) AS total
        FROM `tabFarm Activity`
        WHERE farm_plot IN %(plots)s
        GROUP BY farm_plot
        """
    )
    planted_map = aggregate(
        """
        SELECT farm_plot, COUNT(*) AS total
        FROM `tabPlant Geotag`
        WHERE farm_plot IN %(plots)s AND IFNULL(status_validasi, '') != 'Ditolak'
        GROUP BY farm_plot
        """
    )

    for plot in plots:
        area = flt(plot.get("area"))
        target = int(plot.get("target_plants") or 0)
        planted = int(planted_map.get(plot["name"], 0))
        cost = flt(cost_map.get(plot["name"], 0))
        result.append(
            {
                "id": plot["name"],
                "name": cstr(plot.get("plot_name") or plot["name"]),
                "area": area,
                "target": target,
                "planted": planted,
                "progress_pct": round(planted / target * 100, 1) if target else 0,
                "yield_kg": flt(yield_map.get(plot["name"], 0)),
                "cost": cost,
                "cost_per_ha": round(cost / area, 2) if area else 0,
            }
        )
    return {"plots": result}


@frappe.whitelist()
def get_geofence_alerts():
    """Peringatan bila posisi terakhir surveyor aktif di luar kebun penugasannya."""
    alerts = []
    for surveyor in rows("Surveyor", ["name", "nama", "status"], order_by="name asc"):
        if surveyor.get("status") != "Aktif":
            continue
        farm_names = [
            item.get("farm")
            for item in rows(
                "Penugasan",
                ["farm"],
                filters={"surveyor": surveyor.get("name"), "status": "Berjalan"},
            )
            if item.get("farm")
        ]
        if not farm_names:
            continue
        track = _last_track(surveyor.get("name"))
        if not track:
            continue
        lng, lat = flt(track.get("longitude")), flt(track.get("latitude"))
        if _is_missing_coordinate(lng, lat):
            continue

        inside = False
        has_boundary = False
        for farm_name in farm_names:
            value = frappe.db.get_value("Farm", farm_name, "boundary")
            boundary = parse_json(value) if value else None
            if not boundary:
                continue
            has_boundary = True
            if point_in_polygon(lng, lat, boundary):
                inside = True
                break
        # Kebun tanpa boundary tidak bisa dipakai sebagai geofence.
        if not has_boundary or inside:
            continue

        alerts.append(
            {
                "surveyor": surveyor.get("name"),
                "nama": cstr(surveyor.get("nama")),
                "waktu": cstr(track.get("waktu")),
                "longitude": lng,
                "latitude": lat,
                "farms": farm_names,
                "message": "Posisi surveyor di luar area penugasan.",
            }
        )
    return {"alerts": alerts}


def _surveyor_doc(name):
    if not frappe.db.exists("Surveyor", name):
        frappe.throw(f"Surveyor {name} tidak ditemukan.", frappe.DoesNotExistError)
    return frappe.get_doc("Surveyor", name)


def _last_track(surveyor):
    tracks = rows(
        "Titik Track",
        ["name", "waktu", "longitude", "latitude", "kecepatan"],
        filters={"surveyor": surveyor},
        order_by="waktu desc",
        limit=1,
    )
    return tracks[0] if tracks else None


@frappe.whitelist()
def get_surveyor_live():
    """Posisi terakhir setiap surveyor dari Titik Track."""
    result = []
    for surveyor in rows("Surveyor", ["name", "nama", "status"], order_by="name asc"):
        track = _last_track(surveyor.name)
        result.append(
            {
                "surveyor": surveyor.name,
                "nama": surveyor.nama or surveyor.name,
                "posisi": [flt(track.longitude), flt(track.latitude)] if track else None,
                "kecepatan": flt(track.kecepatan) if track else 0,
                "status_online": surveyor.status == "Aktif",
                "waktu": cstr(track.waktu) if track else "",
            }
        )
    return result


@frappe.whitelist()
def get_devices():
    """Posisi terakhir tiap Device dari Titik Track surveyor-nya.

    Device tanpa surveyor atau tanpa track mengembalikan posisi None (bukan
    error) supaya layer peta tetap dapat dirender.
    """
    result = []
    for device in rows("Device", ["name", "surveyor", "status"], order_by="name asc"):
        track = _last_track(device.surveyor) if device.surveyor else None
        result.append(
            {
                "device_id": device.name,
                "surveyor": device.surveyor,
                "status": device.status,
                "latitude": flt(track.latitude) if track else None,
                "longitude": flt(track.longitude) if track else None,
                "last_seen": cstr(track.waktu) if track else "",
            }
        )
    return result


def _iso_date(value, label):
    try:
        return getdate(value)
    except Exception:
        frappe.throw(f"Tanggal {label} tidak valid: {value}", frappe.ValidationError)


@frappe.whitelist()
def get_surveyor_route(surveyor, tanggal):
    """Rute harian surveyor sebagai satu LineString + ringkasan."""
    doc = _surveyor_doc(surveyor)
    day = _iso_date(tanggal, "rute")
    start = f"{day} 00:00:00"
    end = f"{day} 23:59:59"

    sessions = rows(
        "Sesi Surveyor",
        ["name", "mulai", "selesai", "durasi_menit", "jarak_km", "jumlah_titik"],
        filters={"surveyor": surveyor, "tanggal": day},
        order_by="mulai asc",
    )
    points = rows(
        "Titik Track",
        ["waktu", "longitude", "latitude"],
        filters={"surveyor": surveyor, "waktu": ["between", [start, end]]},
        order_by="waktu asc",
    )
    coordinates = [[flt(point.longitude), flt(point.latitude)] for point in points]

    features = []
    if len(coordinates) >= 2:
        features.append(
            {
                "type": "Feature",
                "properties": {"surveyor": surveyor, "tanggal": cstr(day)},
                "geometry": {"type": "LineString", "coordinates": coordinates},
            }
        )

    return {
        "surveyor": surveyor,
        "nama": doc.nama or surveyor,
        "tanggal": cstr(day),
        "geojson": {"type": "FeatureCollection", "features": features},
        "ringkasan": {
            "jarak_km": round(sum(flt(item.jarak_km) for item in sessions), 1),
            "durasi_menit": sum(int(flt(item.durasi_menit)) for item in sessions),
            "jumlah_titik": sum(int(flt(item.jumlah_titik)) for item in sessions),
            "mulai": cstr(sessions[0].mulai) if sessions else None,
            "selesai": cstr(sessions[-1].selesai) if sessions else None,
        },
    }


@frappe.whitelist()
def get_surveyor_sessions(surveyor, dari, sampai):
    """Daftar sesi + cakupan harian dalam rentang tanggal (maks. 366 hari)."""
    _surveyor_doc(surveyor)
    start = _iso_date(dari, "awal")
    end = _iso_date(sampai, "akhir")
    if end < start:
        frappe.throw("Rentang tanggal terbalik.", frappe.ValidationError)
    span = (end - start).days + 1
    if span > 366:
        frappe.throw("Rentang tanggal maksimum 366 hari.", frappe.ValidationError)

    sessions = rows(
        "Sesi Surveyor",
        ["name", "surveyor", "tanggal", "mulai", "selesai", "status", "durasi_menit", "jarak_km", "jumlah_titik"],
        filters={"surveyor": surveyor, "tanggal": ["between", [start, end]]},
        order_by="mulai desc",
    )

    dates = []
    cursor = start
    while cursor <= end:
        dates.append(cursor)
        cursor = add_days(cursor, 1)

    cakupan = []
    for day in dates:
        items = [item for item in sessions if getdate(item.tanggal) == day]
        cakupan.append(
            {
                "tanggal": cstr(day),
                "sesi": len(items),
                "jarak_km": round(sum(flt(item.jarak_km) for item in items), 1),
                "durasi_menit": sum(int(flt(item.durasi_menit)) for item in items),
                "jumlah_titik": sum(int(flt(item.jumlah_titik)) for item in items),
            }
        )

    return {
        "sesi": [
            {
                "name": item.name,
                "surveyor": item.surveyor,
                "tanggal": cstr(item.tanggal),
                "mulai": cstr(item.mulai),
                "selesai": cstr(item.selesai) if item.selesai else None,
                "durasi_menit": int(flt(item.durasi_menit)),
                "jarak_km": flt(item.jarak_km),
                "jumlah_titik": int(flt(item.jumlah_titik)),
                "status": item.status,
            }
            for item in sessions
        ],
        "cakupan": cakupan,
    }


def _job_key(job_id):
    return f"geotag_das:import:{job_id}"


ALLOWED_IMPORT_SUFFIXES = frozenset({".zip", ".geojson", ".json", ".kml", ".shp", ".gpkg"})
ALLOWED_IMPORT_CRS = frozenset({"EPSG:4326", "EPSG:32750"})


@frappe.whitelist()
def import_boundary(file=None, crs=None, farm=None):
    """Validasi metadata unggahan boundary lalu buat job.

    Implementasi ini **tidak** mengubah geometri: parser GDAL belum tersedia.
    `import_status` akan melaporkan kegagalan dengan alasan yang jelas alih-alih
    mengaku selesai.
    """
    if not frappe.has_permission("Farm", "write"):
        frappe.throw("Tidak punya akses mengimpor boundary.", frappe.PermissionError)
    if not farm:
        frappe.throw("Farm wajib diisi.", frappe.ValidationError)
    if not frappe.db.exists("Farm", farm):
        frappe.throw(f"Farm {farm} tidak ditemukan.", frappe.DoesNotExistError)
    if crs not in ALLOWED_IMPORT_CRS:
        frappe.throw(f"CRS tidak didukung: {crs}", frappe.ValidationError)
    suffix = os.path.splitext(cstr(file))[1].lower()
    if suffix not in ALLOWED_IMPORT_SUFFIXES:
        frappe.throw(
            "Format berkas tidak didukung. Gunakan .zip, .geojson, .json, .kml, .shp, atau .gpkg.",
            frappe.ValidationError,
        )

    job_id = f"IMP-{frappe.generate_hash(length=8).upper()}"
    frappe.cache.set_value(
        _job_key(job_id),
        {"step": 0, "total": 4, "farm": farm, "file": cstr(file), "crs": crs},
        expires_in_sec=3600,
    )
    return {"job_id": job_id}


@frappe.whitelist()
def import_status(job_id):
    """Status job impor; jujur melaporkan dependency yang belum ada."""
    job = frappe.cache.get_value(_job_key(job_id))
    if not job:
        frappe.throw(f"Job impor {job_id} tidak ditemukan.", frappe.DoesNotExistError)

    total = int(job.get("total") or 4)
    if gdal_available():
        pesan = (
            "GDAL terdeteksi, tetapi pipeline impor boundary belum diimplementasikan; "
            "geometri existing tidak diubah."
        )
    else:
        pesan = (
            "Impor boundary membutuhkan GDAL (ogr2ogr) yang belum terpasang di server; "
            "geometri existing tidak diubah."
        )
    return {
        "job_id": job_id,
        "status": "gagal",
        "progress": total,
        "total": total,
        "pesan": pesan,
    }