"""Validasi spasial bersama untuk DocType Rehab DAS.

Semua koordinat disimpan sebagai derajat desimal EPSG:4326
(longitude, latitude). Tidak ada transformasi CRS di server; berkas dengan CRS
lain harus dikonversi sebelum disimpan (lihat dokumen audit).
"""

import json
import math

import frappe

POLYGON_TYPES = ("Polygon", "MultiPolygon")


def parse_json(value):
	if value in (None, ""):
		return None
	if isinstance(value, (dict, list)):
		return value
	try:
		return json.loads(value)
	except (TypeError, ValueError):
		return None


def _is_number(value):
	return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate_coordinates(doc, lng_field="longitude", lat_field="latitude"):
	"""Pastikan pasangan longitude/latitude valid bila diisi.

	Nilai 0/None di kedua field dianggap "belum diisi" agar data lama tidak
	langsung gagal saat disunting. Bila hanya satu yang diisi, itu error.
	"""
	lng = doc.get(lng_field)
	lat = doc.get(lat_field)
	has_lng = lng not in (None, "") and float(lng or 0) != 0
	has_lat = lat not in (None, "") and float(lat or 0) != 0

	if not has_lng and not has_lat:
		return
	if has_lng != has_lat:
		frappe.throw(
			f"{lng_field} dan {lat_field} harus diisi bersama.",
			frappe.ValidationError,
		)

	try:
		lng = float(lng)
		lat = float(lat)
	except (TypeError, ValueError):
		frappe.throw("Koordinat harus berupa angka.", frappe.ValidationError)

	if not (_is_number(lng) and _is_number(lat)):
		frappe.throw("Koordinat harus berupa angka finite.", frappe.ValidationError)
	if not -180 <= lng <= 180:
		frappe.throw(f"{lng_field} di luar rentang -180..180.", frappe.ValidationError)
	if not -90 <= lat <= 90:
		frappe.throw(f"{lat_field} di luar rentang -90..90.", frappe.ValidationError)

	doc.set(lng_field, lng)
	doc.set(lat_field, lat)


def validate_boundary(doc, fieldname="boundary", bbox_field="bbox"):
	"""Validasi GeoJSON Polygon/MultiPolygon dan isi bbox yang benar.

	Bbox selalu dihitung ulang dari geometri agar tidak pernah menyimpang dari
	data yang dipakai peta.
	"""
	geometry = parse_json(doc.get(fieldname))
	if geometry is None:
		return

	if not isinstance(geometry, dict):
		frappe.throw(f"{fieldname} harus berupa objek GeoJSON.", frappe.ValidationError)
	geom_type = geometry.get("type")
	if geom_type not in POLYGON_TYPES:
		frappe.throw(
			f"{fieldname} harus Polygon atau MultiPolygon, bukan {geom_type}.",
			frappe.ValidationError,
		)

	coordinates = geometry.get("coordinates")
	if not isinstance(coordinates, (list, tuple)) or not coordinates:
		frappe.throw(f"{fieldname} tidak memiliki coordinates.", frappe.ValidationError)

	if geom_type == "Polygon":
		rings = coordinates
	else:
		rings = [ring for polygon in coordinates for ring in (polygon or [])]

	points = []
	for ring in rings:
		if not isinstance(ring, (list, tuple)) or len(ring) < 4:
			frappe.throw("Ring poligon minimal 4 titik.", frappe.ValidationError)
		if list(ring[0]) != list(ring[-1]):
			frappe.throw("Ring poligon harus tertutup (titik awal = akhir).", frappe.ValidationError)
		for point in ring:
			if not isinstance(point, (list, tuple)) or len(point) < 2:
				frappe.throw("Titik poligon tidak valid.", frappe.ValidationError)
			lng, lat = point[0], point[1]
			if not (_is_number(lng) and _is_number(lat)):
				frappe.throw("Koordinat poligon harus angka finite.", frappe.ValidationError)
			if not (-180 <= lng <= 180 and -90 <= lat <= 90):
				frappe.throw("Koordinat poligon di luar rentang EPSG:4326.", frappe.ValidationError)
			points.append((float(lng), float(lat)))

	if not points:
		frappe.throw(f"{fieldname} tidak memiliki titik.", frappe.ValidationError)

	lngs = [point[0] for point in points]
	lats = [point[1] for point in points]
	doc.set(
		bbox_field,
		json.dumps([min(lngs), min(lats), max(lngs), max(lats)]),
	)