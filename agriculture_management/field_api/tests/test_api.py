"""Tes integrasi endpoint peta Geotag DAS terhadap DocType nyata (model baru).

Dijalankan dengan:

    bench --site dev16.local run-tests --module agriculture_management.field_api.tests.test_api

Record uji dibuat di dalam transaksi kelas dan di-rollback oleh
``IntegrationTestCase`` sehingga data operasional tidak berubah.
"""

import json

import frappe
from frappe.tests import IntegrationTestCase

BOUNDARY = {
	"type": "Polygon",
	"coordinates": [
		[
			[114.0, -3.0],
			[114.1, -3.0],
			[114.1, -2.9],
			[114.0, -2.9],
			[114.0, -3.0],
		]
	],
}
BBOX_STR = "114.0,-3.0,114.1,-2.9"
BBOX = [113.9, -3.1, 114.2, -2.8]


class TestGisLayers(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		cls.farm = frappe.get_doc(
			{
				"doctype": "Farm",
				"farm_name": "FARM-UJI-GIS",
				"farm_code": "FARM-UJI-GIS",
				"farm_type": "Field",
				"total_area": 1,
				"boundary": json.dumps(BOUNDARY),
				"bbox": BBOX_STR,
			}
		).insert(ignore_mandatory=True, ignore_links=True)
		cls.plot = frappe.get_doc(
			{
				"doctype": "Farm Plot",
				"plot_name": "PLOT-UJI",
				"plot_code": "PLOT-UJI",
				"farm": cls.farm.name,
				"area": 1,
				"boundary": json.dumps(BOUNDARY),
				"bbox": BBOX_STR,
			}
		).insert(ignore_mandatory=True, ignore_links=True)
		cls.bad_plot = frappe.get_doc(
			{
				"doctype": "Farm Plot",
				"plot_name": "PLOT-BAD",
				"plot_code": "PLOT-BAD",
				"farm": cls.farm.name,
				"area": 1,
				"boundary": "{",
				"bbox": BBOX_STR,
			}
		).insert(ignore_mandatory=True, ignore_links=True)
		cls.plant = frappe.get_doc(
			{
				"doctype": "Plant Geotag",
				"kode": "PG-UJI",
				"farm_plot": cls.plot.name,
				"latitude": -2.95,
				"longitude": 114.05,
				"kondisi": "Baik",
				"status_validasi": "Perlu Review",
			}
		).insert(ignore_mandatory=True, ignore_links=True)
		cls.field_officer = frappe.get_doc(
			{
				"doctype": "AG Field Officer",
				"naming_series": "SRV-.####",
				"nama": "AG Field Officer Uji",
				"status": "Aktif",
				"device_id": "DEV-UJI",
			}
		).insert(ignore_mandatory=True, ignore_links=True)
		frappe.get_doc(
			{
				"doctype": "Device",
				"device_id": "DEV-UJI",
				"field_officer": cls.field_officer.name,
				"status": "approved",
			}
		).insert(ignore_mandatory=True, ignore_links=True)
		frappe.get_doc(
			{
				"doctype": "Device",
				"device_id": "DEV-NOTRACK",
				"status": "approved",
			}
		).insert(ignore_mandatory=True, ignore_links=True)
		frappe.get_doc(
			{
				"doctype": "Titik Track",
				"field_officer": cls.field_officer.name,
				"waktu": "2026-12-01 10:00:00",
				"longitude": 114.05,
				"latitude": -2.95,
				"akurasi": 5,
				"kecepatan": 1.2,
			}
		).insert(ignore_mandatory=True, ignore_links=True)

	def setUp(self):
		frappe.set_user("Administrator")
		from agriculture_management.field_api.api import gis

		self.gis = gis

	def test_get_features_returns_plot_polygon(self):
		fc = self.gis.get_features(layer="farm_plot", bbox=BBOX)
		names = [f["properties"]["plot_name"] for f in fc["features"]]
		assert "PLOT-UJI" in names

	def test_get_features_skips_malformed_boundary(self):
		fc = self.gis.get_features(layer="farm_plot", bbox=BBOX)
		names = [f["properties"]["plot_name"] for f in fc["features"]]
		assert "PLOT-BAD" not in names

	def test_get_features_plant_geotag_returns_points(self):
		fc = self.gis.get_features(layer="plant_geotag", bbox=BBOX, zoom=15)
		props = {f["properties"]["name"]: f["properties"] for f in fc["features"]}
		assert "PG-UJI" in props
		assert props["PG-UJI"]["kondisi"] == "Baik"

	def test_feature_detail_farm_plot_has_plant_count(self):
		detail = self.gis.get_feature_detail("Farm Plot", self.plot.name)
		assert detail["doctype"] == "Farm Plot"
		assert detail["plant_count"] == 1

	def test_feature_detail_plant_geotag_has_foto_list(self):
		detail = self.gis.get_feature_detail("Plant Geotag", self.plant.name)
		assert detail["doctype"] == "Plant Geotag"
		assert isinstance(detail["foto"], list)
		assert detail["posisi"] == [114.05, -2.95]

	def test_review_validation_approves_plant_geotag(self):
		res = self.gis.review_validation("Plant Geotag", self.plant.name, "setujui")
		assert res["status_validasi"] == "Disetujui"
		assert (
			frappe.db.get_value("Plant Geotag", self.plant.name, "status_validasi")
			== "Disetujui"
		)

	def test_review_validation_rejects_other_doctype(self):
		with self.assertRaises(frappe.ValidationError):
			self.gis.review_validation("Waypoint", "anything", "setujui")

	def test_get_devices_returns_last_track_position(self):
		devices = {d["device_id"]: d for d in self.gis.get_devices()}
		assert devices["DEV-UJI"]["latitude"] == -2.95
		assert devices["DEV-UJI"]["longitude"] == 114.05
		assert devices["DEV-NOTRACK"]["latitude"] is None

	def test_public_share_returns_farm_plot_layer(self):
		from agriculture_management.field_api.api import share

		if not frappe.db.exists("Share WebGIS", {"token": "test-token-1"}):
			frappe.get_doc(
				{
					"doctype": "Share WebGIS",
					"naming_series": "SHR-.####",
					"token": "test-token-1",
					"judul": "Uji",
					"aktif": 1,
					"layer_aktif": json.dumps(["farm_plot"]),
					"bbox": "[113.9,-3.1,114.2,-2.8]",
				}
			).insert(ignore_mandatory=True, ignore_links=True)
		fc = share.get_public_features("test-token-1", "farm_plot", json.dumps(BBOX))
		names = [f["properties"]["plot_name"] for f in fc["features"]]
		assert "PLOT-UJI" in names

	def test_new_activity_layers_registered(self):
		assert "farm_activity" in self.gis.LAYER_FIELDS
		assert "harvest_record" in self.gis.LAYER_FIELDS
		assert "irrigation_log" in self.gis.LAYER_FIELDS
		assert "farm_expense" in self.gis.LAYER_FIELDS

	def test_irrigation_and_expense_layers_use_centroids(self):
		irrigation = frappe.get_doc(
			{
				"doctype": "Irrigation Log",
				"farm_plot": self.plot.name,
				"irrigation_date": "2026-12-13",
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)
		expense = frappe.get_doc(
			{
				"doctype": "Farm Expense",
				"farm": self.farm.name,
				"expense_date": "2026-12-13",
				"expense_category": "Miscellaneous",
				"amount": 1000,
				"status": "Draft",
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)
		irrigation_features = self.gis.get_features(layer="irrigation_log", bbox=BBOX, zoom=15)
		irrigation_props = {
			feature["properties"]["name"]: feature["properties"]
			for feature in irrigation_features["features"]
		}
		assert irrigation.name in irrigation_props
		expense_features = self.gis.get_features(layer="farm_expense", bbox=BBOX, zoom=15)
		expense_props = {
			feature["properties"]["name"]: feature["properties"]
			for feature in expense_features["features"]
		}
		assert expense.name in expense_props

	def _activity(self):
		return frappe.get_doc(
			{
				"doctype": "Farm Activity",
				"activity_type": "AGRI-TEST",
				"farm": self.farm.name,
				"farm_plot": self.plot.name,
				"activity_date": "2026-12-13",
				"status": "Completed",
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)

	def test_farm_activity_layer_falls_back_to_plot_centroid(self):
		activity = self._activity()
		fc = self.gis.get_features(layer="farm_activity", bbox=BBOX, zoom=15)
		props = {f["properties"]["name"]: f["properties"] for f in fc["features"]}
		assert activity.name in props
		# Tanpa lat/lon, aktivitas muncul di dalam batas plot (pusat plot).
		pos = props[activity.name]["posisi"]
		assert 114.0 <= pos[0] <= 114.1 and -3.0 <= pos[1] <= -2.9

	def test_farm_filter_scopes_plant_geotag_through_plot(self):
		matched = self.gis.get_features(
			layer="plant_geotag", bbox=BBOX, zoom=15, filters=[["farm", "=", self.farm.name]]
		)
		assert "PG-UJI" in [f["properties"]["name"] for f in matched["features"]]
		empty = self.gis.get_features(
			layer="plant_geotag", bbox=BBOX, zoom=15, filters=[["farm", "=", "FARM-LAIN"]]
		)
		assert empty["features"] == []

	def test_feature_detail_farm_activity(self):
		activity = self._activity()
		detail = self.gis.get_feature_detail("Farm Activity", activity.name)
		assert detail["doctype"] == "Farm Activity"
		pos = detail["posisi"]
		assert 114.0 <= pos[0] <= 114.1 and -3.0 <= pos[1] <= -2.9
		assert detail["farm_plot_label"]

	def test_export_job_fields_use_farm(self):
		from agriculture_management.field_api.api import report

		assert "farm" in report.EXPORT_FIELDS
		assert "sk_rehab_das" not in report.EXPORT_FIELDS

	def test_save_boundary_updates_plot_and_warns_overlap(self):
		sibling = frappe.get_doc(
			{
				"doctype": "Farm Plot",
				"plot_name": "PLOT-SIB",
				"plot_code": "PLOT-SIB",
				"farm": self.farm.name,
				"area": 1,
				"boundary": json.dumps(BOUNDARY),
				"bbox": json.dumps(BBOX),
			}
		).insert(ignore_mandatory=True, ignore_links=True)
		new_boundary = {
			"type": "Polygon",
			"coordinates": [[[114.02, -2.98], [114.08, -2.98], [114.08, -2.92], [114.02, -2.92]]],
		}
		result = self.gis.save_boundary("Farm Plot", self.plot.name, new_boundary)
		assert result["bbox"][0] == 114.02
		stored = json.loads(frappe.db.get_value("Farm Plot", self.plot.name, "boundary"))
		# Ring ditutup otomatis.
		assert stored["coordinates"][0][0] == stored["coordinates"][0][-1]
		# Tumpang tindih dengan PLOT-SIB → peringatan non-blocking.
		assert any("PLOT-SIB" in warning for warning in result["warnings"])
		# Bersihkan agar tidak memengaruhi uji lain (state kelas dipakai bersama).
		frappe.delete_doc("Farm Plot", sibling.name, force=True)

	def test_save_boundary_rejects_polygon_with_too_few_points(self):
		with self.assertRaises(frappe.ValidationError):
			self.gis.save_boundary(
				"Farm Plot",
				self.plot.name,
				{"type": "Polygon", "coordinates": [[[114.0, -3.0], [114.1, -3.0]]]},
			)

	def test_save_boundary_rejects_unknown_doctype(self):
		with self.assertRaises(frappe.ValidationError):
			self.gis.save_boundary(
				"Waypoint",
				"anything",
				{"type": "Polygon", "coordinates": [[[114.0, -3.0], [114.1, -3.0], [114.1, -2.9]]]},
			)

	def test_data_quality_reports_backlog_and_empty_plots(self):
		quality = self.gis.get_data_quality()
		assert quality["perlu_review"]["count"] >= 1
		assert any("PG-UJI" in item["label"] for item in quality["perlu_review"]["items"])
		# PLOT-BAD tidak punya tanaman → terdeteksi sebagai plot kosong.
		assert quality["empty_plot"]["count"] >= 1

	def test_bulk_review_updates_selected_plants(self):
		second = frappe.get_doc(
			{
				"doctype": "Plant Geotag",
				"kode": "PG-UJI-2",
				"farm_plot": self.plot.name,
				"latitude": -2.95,
				"longitude": 114.05,
				"kondisi": "Baik",
				"status_validasi": "Perlu Review",
			}
		).insert(ignore_mandatory=True, ignore_links=True)
		result = self.gis.bulk_review_validation([self.plant.name, second.name], "setujui")
		assert result["updated"] == 2
		assert (
			frappe.db.get_value("Plant Geotag", self.plant.name, "status_validasi") == "Disetujui"
		)
		assert (
			frappe.db.get_value("Plant Geotag", second.name, "status_validasi") == "Disetujui"
		)
		# Bersihkan: uji lain berbagi state kelas (tidak rollback per tes).
		frappe.db.set_value("Plant Geotag", self.plant.name, "status_validasi", "Perlu Review")
		frappe.delete_doc("Plant Geotag", second.name, force=True)

	def test_plot_metrics_aggregates_harvest_and_cost(self):
		harvest = frappe.get_doc(
			{
				"doctype": "Harvest Record",
				"farm_plot": self.plot.name,
				"total_net_weight": 120,
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)
		# total_net_weight dihitung ulang saat insert; set langsung untuk uji agregasi.
		frappe.db.set_value("Harvest Record", harvest.name, "total_net_weight", 120)
		activity = self._activity()
		frappe.db.set_value("Farm Activity", activity.name, "total_cost", 500)

		metrics = self.gis.get_plot_metrics(farm=self.farm.name)
		by_id = {row["id"]: row for row in metrics["plots"]}
		assert by_id[self.plot.name]["yield_kg"] == 120
		assert by_id[self.plot.name]["cost"] == 500
		assert by_id[self.plot.name]["planted"] >= 1

	def test_geofence_alerts_when_outside_assignment(self):
		penugasan = frappe.get_doc(
			{
				"doctype": "Penugasan",
				"field_officer": self.field_officer.name,
				"farm": self.farm.name,
				"status": "Berjalan",
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)
		inside = [
			alert
			for alert in self.gis.get_geofence_alerts()["alerts"]
			if alert["field_officer"] == self.field_officer.name
		]
		assert inside == []

		outside = frappe.get_doc(
			{
				"doctype": "Titik Track",
				"field_officer": self.field_officer.name,
				"waktu": "2026-12-03 10:00:00",
				"longitude": 114.5,
				"latitude": -2.5,
				"akurasi": 5,
				"kecepatan": 1,
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)
		alerts = [
			alert
			for alert in self.gis.get_geofence_alerts()["alerts"]
			if alert["field_officer"] == self.field_officer.name
		]
		assert alerts
		assert alerts[0]["farms"] == [self.farm.name]

		frappe.delete_doc("Titik Track", outside.name, force=True)
		frappe.delete_doc("Penugasan", penugasan.name, force=True)
