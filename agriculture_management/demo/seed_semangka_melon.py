# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

"""Data demo studi kasus: budidaya SEMANGKA & MELON di Jawa Barat.

Mengisi seluruh doctype Agriculture Management (master + transaksi + WebGIS).
Idempoten: berhenti bila Farm penanda sudah ada.

Jalankan:
    bench --site dev16.local execute agriculture_management.demo.seed_semangka_melon.run
"""

import json

import frappe
from frappe.utils import add_days

from agriculture_management.demo.seed_identity import (
	demo_employee,
	demo_field_officer,
	demo_user,
)

MARKER_CODE = "WF-SEMANGKA-INDRAMAYU"
SHARE_TOKEN = "demo-semangka-melon"

REGIONS = [
	# (kabupaten, longitude, latitude, komoditas)
	("Indramayu", 108.32, -6.33, "Semangka"),
	("Subang", 107.75, -6.57, "Melon"),
	("Majalengka", 108.23, -6.84, "Semangka"),
	("Cianjur", 107.14, -6.82, "Melon"),
	("Garut", 107.91, -7.21, "Semangka"),
]

KONDISI = ["Baik", "Tumbuh", "Sedang", "Mati"]
VALIDASI = ["Disetujui", "Disetujui", "Perlu Review", "Ditolak"]


def _rect(lon, lat, r=0.01):
	return {
		"type": "Polygon",
		"coordinates": [
			[
				[lon - r, lat - r],
				[lon + r, lat - r],
				[lon + r, lat + r],
				[lon - r, lat + r],
				[lon - r, lat - r],
			]
		],
	}


def _bbox(lon, lat, r=0.01):
	return f"{lon - r},{lat - r},{lon + r},{lat + r}"


def ins(doc):
	return frappe.get_doc(doc).insert(
		ignore_permissions=True, ignore_mandatory=True, ignore_links=True
	)


def goc(doctype, filters, doc):
	"""Get-or-create master: reuse existing by any candidate filter (name or code)."""
	candidates = filters if isinstance(filters, list) else [filters]
	for candidate in candidates:
		name = frappe.db.get_value(doctype, candidate, "name")
		if name:
			return frappe.get_doc(doctype, name)
	return ins(doc)


def _seed_post_harvest(harvest_name, grades):
	"""Get-or-create rantai pasca-panen demo (traceability)."""
	if frappe.db.exists("Post Harvest Batch", {"notes": "Contoh batch pasca-panen (demo)."}):
		return
	# ── Pasca-panen (demo traceability) ─────────────────────
	storage = goc(
		"Storage Location",
		{"location_name": "Gudang Demo"},
		{
			"doctype": "Storage Location",
			"location_name": "Gudang Demo",
			"location_code": "GD-DEMO",
			"location_type": "Gudang",
			"is_active": 1,
		},
	)
	batch = ins(
		{
			"doctype": "Post Harvest Batch",
			"harvest_record": harvest_name,
			"batch_date": "2026-04-06",
			"quantity": 400,
			"unit": "Kg",
			"grade": grades["A"],
			"storage_location": storage.name,
			"status": "Available",
			"notes": "Contoh batch pasca-panen (demo).",
		}
	)
	ins(
		{
			"doctype": "Harvest Quality Inspection",
			"post_harvest_batch": batch.name,
			"inspection_date": "2026-04-06",
			"grade": grades["A"],
			"result": "Lulus",
			"moisture": 12,
			"defects": 2,
			"appearance": "Baik",
		}
	)
	ins(
		{
			"doctype": "Packaging Record",
			"post_harvest_batch": batch.name,
			"packaging_date": "2026-04-06",
			"status": "Completed",
			"items": [
				{
					"package_type": "Karung 25kg",
					"grade": grades["A"],
					"units": 16,
					"qty_per_unit": 25,
					"unit": "Kg",
				}
			],
			"notes": "Demo.",
		}
	)
	ins(
		{
			"doctype": "Storage Movement",
			"movement_date": "2026-04-06",
			"direction": "In",
			"post_harvest_batch": batch.name,
			"to_location": storage.name,
			"quantity": 400,
			"unit": "Kg",
			"reference": "Demo",
		}
	)



CROP_ACTIVITY_STAGES = {
	"Semangka": [
		("Persiapan Lahan", 0, 7, "Pengolahan lahan, pembersihan gulma", "Land Preparation"),
		("Persemaian & Penanaman", 7, 14, "Penyemaian bibit, penanaman", "Planting"),
		("Pemupukan Dasar", 14, 21, "Pemupukan NPK", "Fertilizing"),
		("Pemeliharaan Awal", 21, 35, "Penyiraman, penyiangan gulma", ""),
		("Pengendalian Hama & Penyakit", 35, 50, "Penyemprotan hama dan penyakit", "Pesticide Application"),
		("Panen", 60, 70, "Panen dan sortir", "Harvesting"),
	],
	"Melon": [
		("Persiapan Lahan", 0, 7, "Pengolahan lahan, pembersihan gulma", "Land Preparation"),
		("Persemaian & Penanaman", 7, 14, "Penyemaian bibit, penanaman", "Planting"),
		("Pemupukan Dasar", 14, 21, "Pemupukan NPK", "Fertilizing"),
		("Pemeliharaan Awal", 21, 35, "Penyiraman, penyiangan gulma", ""),
		("Pengendalian Hama & Penyakit", 35, 50, "Penyemprotan hama dan penyakit", "Pesticide Application"),
		("Panen", 55, 65, "Panen dan sortir", "Harvesting"),
	],
}


def _ensure_activity_types():
	"""Get-or-create Farm Activity Type demo; kembalikan mapping kategori -> name."""
	result = {}
	for name, cat in [
		("Pengolahan Lahan", "Land Preparation"),
		("Penanaman", "Planting"),
		("Pemupukan", "Fertilizing"),
		("Penyemprotan", "Pesticide Application"),
		("Penyiraman", "Irrigation"),
		("Penyiangan", "Weeding"),
		("Panen", "Harvesting"),
	]:
		result[cat] = goc(
			"Farm Activity Type",
			{"activity_name": name},
			{
				"doctype": "Farm Activity Type",
				"activity_name": name,
				"activity_category": cat,
			},
		).name
	return result


def _ensure_crop_plan_templates(activity_types):
	"""Isi Growth Stage + rekomendasi pupuk untuk Crop demo (idempoten)."""
	inputs = {
		row.input_code: row.name
		for row in frappe.get_all("Farm Input", fields=["name", "input_code"])
		if row.input_code
	}
	for crop_name, stages in CROP_ACTIVITY_STAGES.items():
		crop_id = frappe.db.get_value("Crop", {"crop_name": crop_name}, "name")
		if not crop_id:
			continue
		crop = frappe.get_doc("Crop", crop_id)
		if not crop.get("crop_growth_stage"):
			for idx, (stage_name, days_from, days_to, key_activities, category) in enumerate(
				stages, start=1
			):
				crop.append(
					"crop_growth_stage",
					{
						"stage_name": stage_name,
						"stage_order": idx,
						"days_from": days_from,
						"days_to": days_to,
						"key_activities": key_activities,
						"activity_type": activity_types.get(category),
					},
				)
			crop.save(ignore_permissions=True)
			crop.reload()

		if inputs.get("IN-NPK") and not crop.get("crop_fertilizer_rec"):
			fertilizing_stage = None
			for stage in crop.get("crop_growth_stage") or []:
				if "Pemupukan" in (stage.stage_name or ""):
					fertilizing_stage = stage.name
					break
			if fertilizing_stage:
				crop.append(
					"crop_fertilizer_rec",
					{
						"growth_stage": fertilizing_stage,
						"fertilizer": inputs["IN-NPK"],
						"dose_per_ha": 200,
						"unit": "Kg",
						"application_method": "Broadcast",
					},
				)
				if inputs.get("IN-KANDANG"):
					crop.append(
						"crop_fertilizer_rec",
						{
							"growth_stage": fertilizing_stage,
							"fertilizer": inputs["IN-KANDANG"],
							"dose_per_ha": 5000,
							"unit": "Kg",
							"application_method": "Broadcast",
						},
					)
				crop.save(ignore_permissions=True)


def run():
	if frappe.db.exists("Farm", {"farm_code": MARKER_CODE}):
		print("Seed dilewati: data studi kasus semangka/melon sudah ada.")
		return

	# ── Master (get-or-create, idempoten) ───────────────────
	customer = goc(
		"Customer",
		{"customer_name": "PT Agro Nusantara"},
		{"doctype": "Customer", "customer_name": "PT Agro Nusantara"},
	)
	supplier = goc(
		"Supplier",
		{"supplier_name": "CV Sarana Tani"},
		{"doctype": "Supplier", "supplier_name": "CV Sarana Tani"},
	)
	perizinan = goc(
		"Perizinan",
		{"nomor_sk": "LAHAN-JABAR-2026"},
		{
			"doctype": "Perizinan",
			"nomor_sk": "LAHAN-JABAR-2026",
			"jenis": "Lainnya",
			"entitas": "PT Agro Nusantara",
			"luas_ha": 50,
		},
	)

	soil = {}
	for name, texture in [("Andosol", "Loamy"), ("Latosol", "Clay"), ("Regosol", "Sandy")]:
		soil[name] = goc(
			"Soil Type",
			{"soil_type_name": name},
			{"doctype": "Soil Type", "soil_type_name": name, "texture": texture},
		).name

	crop_cat = goc(
		"Crop Category",
		{"category_name": "Hortikultura"},
		{"doctype": "Crop Category", "category_name": "Hortikultura"},
	).name
	crops = {}
	for name, code, days, expected in [
		("Semangka", "CRP-SEMANGKA", 70, 20000),
		("Melon", "CRP-MELON", 65, 18000),
	]:
		crops[name] = goc(
			"Crop",
			[{"crop_name": name}, {"crop_code": code}],
			{
				"doctype": "Crop",
				"crop_name": name,
				"crop_code": code,
				"crop_category": crop_cat,
				"season_type": "Annual",
				"growth_duration": days,
				"expected_yield": expected,
				"yield_unit": "Kg",
			},
		).name

	input_cats = {}
	for name, itype in [
		("Benih", "Seed"),
		("Pupuk", "Fertilizer"),
		("Pestisida", "Pesticide"),
	]:
		input_cats[itype] = goc(
			"Farm Input Category",
			{"category_name": name},
			{"doctype": "Farm Input Category", "category_name": name, "input_type": itype},
		).name

	inputs = {}
	for name, code, itype, price in [
		("Benih Semangka", "IN-SEMANGKA", "Seed", 250000),
		("Benih Melon", "IN-MELON", "Seed", 300000),
		("Pupuk NPK", "IN-NPK", "Fertilizer", 12000),
		("Pupuk Kandang", "IN-KANDANG", "Fertilizer", 3000),
		("Pestisida", "IN-PEST", "Pesticide", 85000),
	]:
		inputs[code] = goc(
			"Farm Input",
			[{"input_name": name}, {"input_code": code}],
			{
				"doctype": "Farm Input",
				"input_name": name,
				"input_code": code,
				"input_category": input_cats[itype],
				"input_type": itype,
				"unit_price": price,
				"default_uom": "Kg",
				"supplier": supplier.name,
				"min_stock": 10,
			},
		).name

	activity_types = _ensure_activity_types()
	_ensure_crop_plan_templates(activity_types)

	equip_cat = {}
	for name in ["Alat Berat", "Pompa", "Alat Semprot"]:
		equip_cat[name] = goc(
			"Equipment Category",
			{"equipment_category": name},
			{"doctype": "Equipment Category", "equipment_category": name},
		).name

	grades = {}
	for name, code, mult in [("Grade A", "A", 1.2), ("Grade B", "B", 1.0)]:
		grades[code] = goc(
			"Harvest Grade",
			[{"grade_name": name}, {"grade_code": code}],
			{
				"doctype": "Harvest Grade",
				"grade_name": name,
				"grade_code": code,
				"price_multiplier": mult,
			},
		).name

	workers = []
	for i in range(1, 7):
		workers.append(
			goc(
				"Farm Worker",
				[{"worker_name": f"Pekerja {i}"}, {"worker_code": f"WRK-DEMO-{i}"}],
				{
					"doctype": "Farm Worker",
					"worker_name": f"Pekerja {i}",
					"worker_code": f"WRK-DEMO-{i}",
					"worker_type": "Daily",
					"gender": "Male",
					"date_of_birth": "1990-01-01",
					"id_number": f"320000000{i}",
					"phone": f"08120000000{i}",
					"daily_wage_rate": 120000,
					"hourly_rate": 15000,
					"overtime_rate": 22500,
					"status": "Active",
				},
			).name
		)

	# ── Per kabupaten: Farm + 2 Plot + Season + Planting + transaksi ──
	plant_total = 0
	for idx, (region, lon, lat, komoditas) in enumerate(REGIONS):
		farm_type = "Greenhouse" if komoditas == "Melon" else "Field"
		farm = ins(
			{
				"doctype": "Farm",
				"farm_name": f"Kebun {komoditas} {region}",
				"farm_code": f"WF-{komoditas.upper()}-{region.upper()}",
				"owner_name": customer.name,
				"farm_type": farm_type,
				"status": "Active",
				"total_area": 10,
				"province": "Jawa Barat",
				"location": region,
				"country": "Indonesia",
				"latitude": lat,
				"longitude": lon,
				"soil_type": soil["Andosol"],
				"water_source": "Irrigation Canal",
				"perizinan": perizinan.name,
				"boundary": json.dumps(_rect(lon, lat)),
				"bbox": _bbox(lon, lat),
			}
		)
		season = ins(
			{
				"doctype": "Crop Season",
				"season_name": f"Musim {komoditas} {region} 2026",
				"season_code": f"MS-{region.upper()}-2026",
				"farm": farm.name,
				"year": 2026,
				"season_type": "Wet Season",
				"start_date": "2026-01-15",
				"end_date": "2026-05-15",
				"status": "Active",
				"budget": 50000000,
				"target_plants": 2000,
			}
		)
		crop = crops[komoditas]
		seed_input = inputs["IN-SEMANGKA" if komoditas == "Semangka" else "IN-MELON"]

		equip = ins(
			{
				"doctype": "Farm Equipment",
				"equipment_name": f"Traktor {region}",
				"equipment_code": f"EQ-{region.upper()}-01",
				"category": equip_cat["Alat Berat"],
				"model": "Yanmar YT-01",
				"brand": "Yanmar",
				"purchase_date": "2024-01-01",
				"purchase_value": 150000000,
				"current_value": 120000000,
				"usage_rate": 50000,
				"status": "Available",
				"assigned_farm": farm.name,
				"fuel_type": "Diesel",
				"maintenance_interval": 100,
				"total_usage_hours": 42,
			}
		)

		plots = []
		for p in range(1, 3):
			plon = lon + (p - 1.5) * 0.012
			plot = ins(
				{
					"doctype": "Farm Plot",
					"plot_name": f"{region} Plot {p}",
					"plot_code": f"{region.upper()}-P{p}",
					"farm": farm.name,
					"area": 2,
					"soil_type": soil["Andosol"],
					"plot_status": "Available",
					"irrigation_type": "Drip" if komoditas == "Melon" else "Flood",
					"latitude": lat,
					"longitude": plon,
					"target_plants": 1000,
					"boundary": json.dumps(_rect(plon, lat, 0.005)),
					"bbox": _bbox(plon, lat, 0.005),
				}
			)
			plots.append((plot, plon))

			activity_plan = [
				{
					"activity_type": activity_types["Land Preparation"],
					"planned_date": "2026-01-15",
					"status": "Selesai",
					"actual_date": "2026-01-15",
					"cost_type": "Tenaga Kerja",
					"worker": workers[0],
					"role": "Lead",
					"hours_worked": 25,
					"wage_rate": 15000,
					"notes": "Buka lahan demo.",
				},
				{
					"activity_type": activity_types["Land Preparation"],
					"planned_date": "2026-01-15",
					"status": "Selesai",
					"actual_date": "2026-01-15",
					"cost_type": "Tenaga Kerja",
					"worker": workers[1],
					"role": "Helper",
					"hours_worked": 25,
					"wage_rate": 12000,
					"notes": "Buka lahan demo.",
				},
				{
					"activity_type": activity_types["Land Preparation"],
					"planned_date": "2026-01-15",
					"status": "Selesai",
					"actual_date": "2026-01-15",
					"cost_type": "Alat",
					"equipment": equip.name,
					"usage_hours": 12,
					"usage_rate": 50000,
					"fuel_used": 20,
					"fuel_cost": 300000,
					"notes": "Traktor untuk buka lahan.",
				},
				{
					"activity_type": activity_types["Planting"],
					"planned_date": "2026-01-20",
					"status": "Selesai",
					"actual_date": "2026-01-20",
					"cost_type": "Input",
					"input_item": seed_input,
					"input_type": "Seed",
					"quantity": 500,
					"unit": "Kg",
					"rate": 5000,
					"notes": "Benih demo.",
				},
				{
					"activity_type": activity_types["Fertilizing"],
					"planned_date": "2026-02-10",
					"status": "Selesai",
					"actual_date": "2026-02-10",
					"cost_type": "Input",
					"input_item": inputs["IN-NPK"],
					"input_type": "Fertilizer",
					"quantity": 50,
					"unit": "Kg",
					"rate": 12000,
					"notes": "Pupuk NPK demo.",
				},
				{
					"activity_type": activity_types["Fertilizing"],
					"planned_date": "2026-02-10",
					"status": "Selesai",
					"actual_date": "2026-02-10",
					"cost_type": "Input",
					"input_item": inputs["IN-KANDANG"],
					"input_type": "Fertilizer",
					"quantity": 100,
					"unit": "Kg",
					"rate": 3000,
					"notes": "Pupuk kandang demo.",
				},
				{
					"activity_type": activity_types["Pesticide Application"],
					"planned_date": "2026-03-01",
					"status": "Selesai",
					"actual_date": "2026-03-01",
					"cost_type": "Input",
					"input_item": inputs["IN-PEST"],
					"input_type": "Pesticide",
					"quantity": 4,
					"unit": "Kg",
					"rate": 85000,
					"notes": "Pestisida demo.",
				},
				{
					"activity_type": activity_types["Harvesting"],
					"planned_date": "2026-04-05",
					"status": "Selesai",
					"actual_date": "2026-04-05",
					"notes": "Panen demo.",
				},
			]

			planting = ins(
				{
					"doctype": "Planting Record",
					"farm": farm.name,
					"farm_plot": plot.name,
					"crop": crop,
					"season": season.name,
					"planting_date": "2026-01-20",
					"area_planted": 2,
					"planting_method": "Transplanting",
					"planting_density": "500 tanaman/plot",
					"status": "Harvested",
					"estimated_yield": 8000,
					"expected_harvest": "2026-04-01",
					"actual_harvest": "2026-04-05",
					"budget": 15000000,
					"activity_plan": activity_plan,
				}
			)

			# Irigasi + hama.
			ins(
				{
					"doctype": "Irrigation Log",
					"farm_plot": plot.name,
					"planting_record": planting.name,
					"irrigation_date": "2026-02-15",
					"start_time": "06:00:00",
					"end_time": "07:00:00",
					"duration_minutes": 60,
					"water_volume": 5000,
					"method": "Drip" if komoditas == "Melon" else "Flood",
					"water_source": "Canal",
					"performed_by": workers[2],
				}
			)

			# Panen: 2 baris grade.
			harvest = ins(
				{
					"doctype": "Harvest Record",
					"planting_record": planting.name,
					"farm": farm.name,
					"farm_plot": plot.name,
					"crop": crop,
					"season": season.name,
					"harvest_date": "2026-04-05",
					"yield_unit": "Kg",
					"status": "Sold",
					"harvest_lines": [
						{
							"grade": grades["A"],
							"gross_weight": 500,
							"tare_weight": 10,
							"net_weight": 490,
							"unit": "Kg",
							"market_price": 8000 if komoditas == "Semangka" else 12000,
							"destination": "Market",
						},
						{
							"grade": grades["B"],
							"gross_weight": 300,
							"tare_weight": 10,
							"net_weight": 290,
							"unit": "Kg",
							"market_price": 6000 if komoditas == "Semangka" else 9000,
							"destination": "Market",
						},
					],
					"total_gross_weight": 800,
					"total_net_weight": 780,
					"total_value": 780 * (8000 if komoditas == "Semangka" else 12000),
					"estimated_yield": 800,
					"yield_variance": -2.5,
				}
			)

			# Titik tanaman untuk WebGIS.
			for k in range(1, 7):
				point_total = plant_total + 1
				plant_total = point_total
				pl_lon = plon - 0.004 + 0.008 * ((k - 1) % 3) / 2
				pl_lat = lat - 0.004 + 0.008 * ((k - 1) // 3) / 1
				ins(
					{
						"doctype": "Plant Geotag",
						"kode": f"PG-{region.upper()}-{p}-{k}",
						"farm_plot": plot.name,
						"crop": crop,
						"kondisi": KONDISI[point_total % len(KONDISI)],
						"status_validasi": VALIDASI[point_total % len(VALIDASI)],
						"latitude": round(pl_lat, 6),
						"longitude": round(pl_lon, 6),
						"waktu_tanam": "2026-01-20 08:00:00",
						"foto": [
							{
								"keterangan": f"Capture {komoditas} {region}",
								"waktu": "2026-02-01 09:00:00",
								"longitude": round(pl_lon, 6),
								"latitude": round(pl_lat, 6),
							}
						],
					}
				)

			# Penjualan hasil per plot.
			ins(
				{
					"doctype": "Farm Sales Order",
					"farm": farm.name,
					"season": season.name,
					"customer": customer.name,
					"order_date": "2026-04-06",
					"delivery_date": "2026-04-07",
					"status": "Delivered",
					"payment_status": "Paid",
					"sales_lines": [
						{
							"harvest_record": harvest.name,
							"crop": crop,
							"grade": grades["A"],
							"quantity": 490,
							"unit": "Kg",
							"unit_price": 8000 if komoditas == "Semangka" else 12000,
						}
					],
				}
			)

		# Alat berat per farm (dibuat di atas agar bisa dipakai aktivitas).

		# Pemeliharaan alat.
		ins(
			{
				"doctype": "Equipment Maintenance",
				"equipment": equip.name,
				"maintenance_type": "Preventive",
				"scheduled_date": "2026-03-15",
				"actual_start": "2026-03-15",
				"completion_date": "2026-03-16",
				"technician": workers[3],
				"maintenance_cost": 1500000,
				"parts_cost": 500000,
				"status": "Completed",
				"farm": farm.name,
				"description": "Servis rutin traktor",
				"parts_used": [
					{"part_name": "Oli Mesin", "part_code": "OLI-01", "quantity": 3, "unit_price": 120000}
				],
			}
		)

		# Absensi tenaga kerja.
		for day in ["2026-01-20", "2026-02-10", "2026-04-05"]:
			for i, w in enumerate(workers[:3]):
				ins(
					{
						"doctype": "Labor Attendance",
						"worker": w,
						"attendance_date": add_days(day, idx),
						"farm": farm.name,
						"planting_record": planting.name,
						"status": "Present",
						"days_worked": 1,
						"daily_wage_rate": 120000,
					}
				)

		# Stok input masuk + saldo.
		for code in ("IN-NPK", "IN-PEST"):
			ins(
				{
					"doctype": "Input Stock Record",
					"transaction_type": "In (Purchase)",
					"transaction_date": "2026-01-10",
					"farm": farm.name,
					"input_item": inputs[code],
					"quantity": 100,
					"unit": "Kg",
					"unit_price": 12000,
				}
			)
			ins(
				{
					"doctype": "Input Stock Balance",
					"farm": farm.name,
					"input_item": inputs[code],
					"current_stock": 95,
					"unit": "Kg",
					"min_stock": 10,
					"stock_status": "Normal",
				}
			)

		# Belanja input.
		ins(
			{
				"doctype": "Farm Purchase Order",
				"supplier": supplier.name,
				"order_date": "2026-01-05",
				"expected_delivery": "2026-01-09",
				"farm": farm.name,
				"status": "Received",
				"po_lines": [
					{"input_item": inputs["IN-NPK"], "quantity": 100, "unit": "Kg", "unit_price": 12000}
				],
			}
		)

		# Biaya overhead.
		for cat, amount in [("Land Rent", 5000000), ("Transport", 750000)]:
			ins(
				{
					"doctype": "Farm Expense",
					"farm": farm.name,
					"season": season.name,
					"expense_date": "2026-02-01",
					"expense_category": cat,
					"description": f"Biaya {cat} {region}",
					"amount": amount,
					"status": "Paid",
					"paid_by": workers[4],
				}
			)

		# Survei + device.
		field_officer, field_user = demo_field_officer(region, idx)
		ins(
			{
				"doctype": "Device",
				"device_id": f"DEV-{region.upper()}",
				"user": field_user.name,
				"field_officer": field_officer.name,
				"is_primary": 1,
				"status": "approved",
			}
		)
		field_officer.append(
			"assignments",
			{"farm": farm.name, "wilayah": region, "status": "Aktif"},
		)
		field_officer.save(ignore_permissions=True)
		for i in range(3):
			ins(
				{
					"doctype": "Titik Track",
					"field_officer": field_officer.name,
					"waktu": f"2026-02-01 08:{10 + i * 10}:00",
					"longitude": lon + i * 0.003,
					"latitude": lat + i * 0.002,
					"akurasi": 5,
					"kecepatan": 1.1,
				}
			)

	# Pest and Disease Log (skema kosong; 1 dokumen untuk kelengkapan).
	ins({"doctype": "Pest and Disease Log"})

	# Share WebGIS gabungan.
	ins(
		{
			"doctype": "Share WebGIS",
			"naming_series": "SHR-.####",
			"token": SHARE_TOKEN,
			"judul": "Studi Kasus Semangka & Melon Jawa Barat",
			"aktif": 1,
			"layer_aktif": json.dumps(["farm", "farm_plot", "plant_geotag", "device"]),
			"bbox": "[106.9,-7.4,108.5,-6.2]",
		}
	)

	_seed_post_harvest(harvest.name, grades)

	frappe.db.commit()
	print(
		f"Seed studi kasus selesai: {len(REGIONS)} kebun (Jawa Barat), "
		f"{plant_total} titik tanaman, share token '{SHARE_TOKEN}'."
	)

def run_extras():
	"""Lengkapi situs yang SUDAH ter-seed: akun field officer + pasca-panen.

	Idempoten. Tidak membuat Employee di sini (agar hook tidak membuat AG Field Officer
	kedua); cukup mengikat User ke AG Field Officer lama milik region, lalu menautkan device.
	"""
	_ensure_crop_plan_templates(_ensure_activity_types())

	grades = {}
	for row in frappe.get_all("Harvest Grade", fields=["name", "grade_code"]):
		grades[row.grade_code or row.name] = row.name

	for idx, (region, _lon, _lat, _komoditas) in enumerate(REGIONS):
		full_name = f"Field Officer {region}"
		user = demo_user(f"ag.field{idx + 1}@demo.local", full_name)

		target = frappe.db.get_value("AG Field Officer", {"nama": ["like", f"%{region}%"]}, "name")
		if not target:
			target = frappe.db.get_value("AG Field Officer", {"user": user.name}, "name")
		if not target:
			target = demo_field_officer(region, idx)[0].name

		# Bebaskan kunci unik `user` dari AG Field Officer lain (mis. sisa percobaan gagal).
		for other in frappe.get_all("AG Field Officer", filters={"user": user.name}, pluck="name"):
			if other != target:
				frappe.db.set_value("AG Field Officer", other, {"user": None})

		frappe.db.set_value("AG Field Officer", target, {"user": user.name, "status": "Aktif"})

		for device in frappe.get_all(
			"Device", filters={"field_officer": target}, fields=["name", "user"]
		):
			if not device.user:
				frappe.db.set_value(
					"Device", device.name, {"user": user.name, "is_primary": 1}
				)

	harvest = frappe.get_all(
		"Harvest Record", fields=["name"], order_by="creation asc", limit_page_length=1
	)
	if harvest and grades:
		_seed_post_harvest(harvest[0].name, grades)
	else:
		print("Lewati pasca-panen: butuh Harvest Record & Harvest Grade.")

	frappe.db.commit()
	print("Extras demo selesai: akun field officer + pasca-panen disiapkan.")
