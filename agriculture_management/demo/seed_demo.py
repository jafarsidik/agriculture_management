# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

"""Seed data demo Agriculture Management untuk mencoba WebGIS.

Jalankan:
    bench --site dev16.local execute agriculture_management.demo.seed_demo.run

Idempoten: berhenti bila Farm demo sudah ada. Membuat Perizinan, Farm + Farm Plot
(berpolygon), Crop, Plant Geotag (dengan foto placeholder), Waypoint, Surveyor,
Device (+ Titik Track agar muncul di layer Device), Penugasan, dan Share WebGIS.
"""

import json

import frappe

FARM_NAME = "DEMO-FARM"

# Farm: kotak 114.00..114.10 x -3.00..-2.90
FARM_BOUNDARY = {
	"type": "Polygon",
	"coordinates": [
		[
			[114.00, -3.00],
			[114.10, -3.00],
			[114.10, -2.90],
			[114.00, -2.90],
			[114.00, -3.00],
		]
	],
}
FARM_BBOX = "114.00,-3.00,114.10,-2.90"

PLOTS = [
	("PLOT-A", 114.00, -3.00, 114.03, -2.93, 40, "Meranti"),
	("PLOT-B", 114.04, -3.00, 114.07, -2.93, 35, "Sengon"),
	("PLOT-C", 114.07, -2.97, 114.10, -2.90, 30, "Rambutan"),
]

CROPS = [
	("Meranti", "CRP-MERANTI", "Kayu Keras"),
	("Sengon", "CRP-SENGON", "Kayu Cepat Tumbuh"),
	("Rambutan", "CRP-RAMBUTAN", "MPTS"),
]

KONDISI = ["Baik", "Tumbuh", "Sedang", "Mati"]
VALIDASI = ["Disetujui", "Disetujui", "Perlu Review", "Ditolak"]


def _rect(w, s, e, n):
	return {
		"type": "Polygon",
		"coordinates": [[[w, s], [e, s], [e, n], [w, n], [w, s]]],
	}


def _insert(doc):
	return frappe.get_doc(doc).insert(
		ignore_permissions=True, ignore_mandatory=True, ignore_links=True
	)


def run():
	if frappe.db.exists("Farm", {"farm_code": FARM_NAME}):
		print(f"Seed dilewati: Farm {FARM_NAME} sudah ada.")
		return

	perizinan = _insert(
		{
			"doctype": "Perizinan",
			"nomor_sk": "IPPKH-DEMO-001",
			"jenis": "IPPKH",
			"entitas": "PT Demo Lestari",
		}
	)

	farm = _insert(
		{
			"doctype": "Farm",
			"farm_name": "Kebun Demo",
			"farm_code": FARM_NAME,
			"farm_type": "Field",
			"status": "Active",
			"total_area": 100,
			"province": "Kalimantan Selatan",
			"location": "Barito Kuala",
			"perizinan": perizinan.name,
			"boundary": json.dumps(FARM_BOUNDARY),
			"bbox": FARM_BBOX,
		}
	)

	crops = {}
	for name, code, kategori in CROPS:
		crops[name] = _insert(
			{
				"doctype": "Crop",
				"crop_name": name,
				"crop_code": code,
				"kategori": kategori,
			}
		).name

	plots = []
	index = 0
	for plot_code, w, s, e, n, target, crop_name in PLOTS:
		plot = _insert(
			{
				"doctype": "Farm Plot",
				"plot_name": plot_code,
				"plot_code": plot_code,
				"farm": farm.name,
				"area": 6,
				"target_plants": target,
				"boundary": json.dumps(_rect(w, s, e, n)),
				"bbox": f"{w},{s},{e},{n}",
			}
		)
		plots.append((plot, w, s, e, n, crop_name))
		index += 1

	# Sebar titik tanaman di tiap plot (grid deterministik).
	point_no = 0
	for plot, w, s, e, n, crop_name in plots:
		cols, rows = 4, 3
		for r in range(rows):
			for c in range(cols):
				lon = w + (e - w) * (c + 1) / (cols + 1)
				lat = s + (n - s) * (r + 1) / (rows + 1)
				point_no += 1
				_insert(
					{
						"doctype": "Plant Geotag",
						"kode": f"PG-DEMO-{point_no:03d}",
						"farm_plot": plot.name,
						"crop": crops[crop_name],
						"kondisi": KONDISI[point_no % len(KONDISI)],
						"status_validasi": VALIDASI[point_no % len(VALIDASI)],
						"longitude": round(lon, 6),
						"latitude": round(lat, 6),
						"waktu_tanam": "2026-11-20 08:00:00",
						"foto": [
							{
								"keterangan": f"Demo capture {point_no}",
								"waktu": "2026-11-20 08:00:00",
								"longitude": round(lon, 6),
								"latitude": round(lat, 6),
							}
						],
					}
				)

	# Waypoint referensi (patok).
	for i, (lon, lat) in enumerate([(114.005, -2.995), (114.065, -2.995), (114.095, -2.915)]):
		_insert(
			{
				"doctype": "Waypoint",
				"kode": f"WP-DEMO-{i + 1}",
				"nama": f"Patok {i + 1}",
				"tipe": "Patok",
				"longitude": lon,
				"latitude": lat,
				"catatan": "Waypoint demo",
			}
		)

	surveyor = _insert(
		{
			"doctype": "Surveyor",
			"naming_series": "SRV-.####",
			"nama": "Surveyor Demo",
			"status": "Aktif",
			"device_id": "DEV-DEMO",
		}
	)
	device = _insert(
		{
			"doctype": "Device",
			"device_id": "DEV-DEMO",
			"surveyor": surveyor.name,
			"status": "approved",
		}
	)
	_insert(
		{
			"doctype": "Penugasan",
			"surveyor": surveyor.name,
			"farm": farm.name,
			"wilayah": "Barito Kuala",
			"periode": "2026",
			"status": "Berjalan",
		}
	)
	sesi = _insert(
		{
			"doctype": "Sesi Surveyor",
			"naming_series": "SES-.####",
			"surveyor": surveyor.name,
			"tanggal": "2026-11-20",
			"mulai": "2026-11-20 08:00:00",
			"status": "Selesai",
			"durasi_menit": 60,
			"jarak_km": 1.2,
			"jumlah_titik": 3,
		}
	)
	for i, (lon, lat) in enumerate([(114.01, -2.98), (114.05, -2.96), (114.09, -2.93)]):
		_insert(
			{
				"doctype": "Titik Track",
				"sesi": sesi.name,
				"surveyor": surveyor.name,
				"waktu": f"2026-11-20 08:{10 + i}:00",
				"longitude": lon,
				"latitude": lat,
				"akurasi": 5,
				"kecepatan": 1.2,
			}
		)

	_insert(
		{
			"doctype": "Share WebGIS",
			"naming_series": "SHR-.####",
			"token": "demo-pertanian",
			"judul": "Peta Demo Pertanian",
			"aktif": 1,
			"layer_aktif": json.dumps(["farm", "farm_plot", "plant_geotag"]),
			"bbox": "[114.0,-3.0,114.1,-2.9]",
		}
	)

	frappe.db.commit()
	print(
		f"Seed demo selesai: Farm {farm.name}, {len(plots)} plot, ~{point_no} tanaman, "
		f"device {device.name}. Share token: demo-pertanian"
	)