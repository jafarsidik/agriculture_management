"""Tes integrasi endpoint peta Geotag DAS terhadap DocType nyata (model baru).

Dijalankan dengan:

    bench --site dev16.local run-tests --module agriculture_management.geotag_das.tests.test_api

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

	def setUp(self):
		frappe.set_user("Administrator")
		from agriculture_management.geotag_das.api import gis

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
