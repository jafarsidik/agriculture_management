"""Tes backend sinkronisasi mobile (model Agriculture Management).

Dijalankan dengan:

    bench --site dev16.local run-tests --module agriculture_management.field_api.tests.test_mobile_api
"""

import hashlib
import json
from io import BytesIO

import frappe
from frappe.tests import IntegrationTestCase
from werkzeug.test import EnvironBuilder

from agriculture_management.field_api.api import _mobile, gis, mobile
from agriculture_management.field_api.api._utils import haversine_m, point_in_polygon

SQUARE = {
	"type": "Polygon",
	"coordinates": [
		[[114.0, -3.0], [114.1, -3.0], [114.1, -2.9], [114.0, -2.9], [114.0, -3.0]]
	],
}


class TestMobileGeo(IntegrationTestCase):
	def test_haversine_matches_known_distance(self):
		self.assertAlmostEqual(haversine_m(114.0, -3.0, 114.0, -2.999), 111.2, delta=1.0)

	def test_haversine_is_symmetric(self):
		self.assertAlmostEqual(
			haversine_m(114.0, -3.0, 114.1, -2.9),
			haversine_m(114.1, -2.9, 114.0, -3.0),
			places=6,
		)

	def test_point_in_polygon_inside_and_outside(self):
		self.assertTrue(point_in_polygon(114.05, -2.95, SQUARE))
		self.assertFalse(point_in_polygon(114.2, -2.95, SQUARE))


PASSWORD = "RahasiaUji#2026"
DEVICE_ID = "DEV-MOB-001"
BOUNDARY = {
	"type": "Polygon",
	"coordinates": [
		[[114.0, -3.0], [114.1, -3.0], [114.1, -2.9], [114.0, -2.9], [114.0, -3.0]]
	],
}
BBOX = [113.9, -3.1, 114.2, -2.8]


class MobileTestBase(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.set_user("Administrator")
		if not frappe.db.exists("OAuth Client", {"app_name": "Geotag DAS Mobile"}):
			frappe.get_doc(
				{
					"doctype": "OAuth Client",
					"app_name": "Geotag DAS Mobile",
					"scopes": "all",
					"grant_type": "Authorization Code",
					"response_type": "Code",
					"redirect_uris": "http://localhost",
					"default_redirect_uri": "http://localhost",
				}
			).insert(ignore_permissions=True, ignore_mandatory=True)
		cls.user = frappe.get_doc(
			{
				"doctype": "User",
				"email": "srv-mobile2@example.com",
				"first_name": "Sari",
				"send_welcome_email": 0,
				"new_password": PASSWORD,
			}
		).insert(ignore_permissions=True)
		cls.surveyor = frappe.get_doc(
			{
				"doctype": "Surveyor",
				"nama": "Sari Uji",
				"user": cls.user.name,
				"status": "Aktif",
				"device_id": DEVICE_ID,
			}
		).insert(ignore_permissions=True)
		cls.perizinan = frappe.get_doc(
			{
				"doctype": "Perizinan",
				"nomor_sk": "IPPKH-MOB-001",
				"jenis": "IPPKH",
				"entitas": "PT Uji Lestari",
			}
		).insert(ignore_permissions=True, ignore_mandatory=True)
		cls.farm = frappe.get_doc(
			{
				"doctype": "Farm",
				"farm_name": "Kebun Uji Mobile",
				"farm_code": "FARM-MOB-001",
				"farm_type": "Field",
				"total_area": 10,
				"province": "Kalimantan Selatan",
				"location": "Barito Kuala",
				"perizinan": cls.perizinan.name,
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)
		cls.plot = frappe.get_doc(
			{
				"doctype": "Farm Plot",
				"plot_name": "PLOT-01",
				"plot_code": "PLOT-01",
				"farm": cls.farm.name,
				"area": 0.5,
				"target_plants": 10,
				"boundary": json.dumps(BOUNDARY),
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)
		cls.plot_kosong = frappe.get_doc(
			{
				"doctype": "Farm Plot",
				"plot_name": "PLOT-02",
				"plot_code": "PLOT-02",
				"farm": cls.farm.name,
				"area": 0.5,
				"target_plants": 5,
				"boundary": json.dumps(BOUNDARY),
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)
		cls.crop = frappe.get_doc(
			{
				"doctype": "Crop",
				"crop_name": "Meranti Uji",
				"crop_code": "CRP-UJI",
				"kategori": "Kayu Keras",
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)
		cls.activity_type = frappe.get_doc(
			{
				"doctype": "Farm Activity Type",
				"activity_name": "Pemupukan Uji",
				"activity_category": "Fertilizing",
			}
		).insert(ignore_permissions=True, ignore_mandatory=True)
		cls.season = frappe.get_doc(
			{
				"doctype": "Crop Season",
				"season_name": "Musim Uji",
				"season_code": "SEASON-UJI",
				"farm": cls.farm.name,
				"year": 2026,
				"season_type": "Dry Season",
				"start_date": "2026-01-01",
				"end_date": "2026-12-31",
				"status": "Active",
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)
		cls.planting_record = frappe.get_doc(
			{
				"doctype": "Planting Record",
				"farm": cls.farm.name,
				"farm_plot": cls.plot.name,
				"crop": cls.crop.name,
				"season": cls.season.name,
				"planting_date": "2026-01-05",
				"area_planted": 0.5,
				"planting_method": "Transplanting",
				"status": "Active",
				"expected_harvest": "2026-06-01",
				"seed_qty": 100,
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)
		cls.device = frappe.get_doc(
			{
				"doctype": "Device",
				"device_id": DEVICE_ID,
				"surveyor": cls.surveyor.name,
				"status": "approved",
			}
		).insert(ignore_permissions=True, ignore_mandatory=True)
		cls.penugasan = frappe.get_doc(
			{
				"doctype": "Penugasan",
				"surveyor": cls.surveyor.name,
				"farm": cls.farm.name,
				"wilayah": "Barito Kuala",
				"periode": "2026",
				"status": "Berjalan",
			}
		).insert(ignore_permissions=True, ignore_mandatory=True)
		cls.petani_user = frappe.get_doc(
			{
				"doctype": "User",
				"email": "petani-uji@example.com",
				"first_name": "Petani Uji",
				"new_password": PASSWORD,
				"send_welcome_email": 0,
			}
		).insert(ignore_permissions=True)
		cls.petani_no_farm = frappe.get_doc(
			{
				"doctype": "User",
				"email": "petani-kosong@example.com",
				"first_name": "Petani Kosong",
				"new_password": PASSWORD,
				"send_welcome_email": 0,
			}
		).insert(ignore_permissions=True)
		if not frappe.db.exists("Role", "Petani"):
			frappe.get_doc({"doctype": "Role", "role_name": "Petani"}).insert(
				ignore_permissions=True
			)
		frappe.get_doc("User", cls.petani_no_farm.name).add_roles("Petani")
		frappe.db.set_value("Farm", cls.farm.name, "owner_user", cls.petani_user.name)

	def setUp(self):
		frappe.db.savepoint("mobile_test_case")
		frappe.set_user(self.user.name)

	def tearDown(self):
		frappe.db.rollback(save_point="mobile_test_case")
		frappe.set_user("Administrator")
		frappe.local.request = None
		super().tearDown()

	def _fake_request(self, client_uuid, index, total, data):
		builder = EnvironBuilder(
			method="POST",
			data={
				"client_uuid": client_uuid,
				"chunk_index": str(index),
				"total_chunks": str(total),
				"data": (BytesIO(data), "chunk.bin"),
			},
		)
		frappe.local.request = builder.get_request()
		frappe.local.form_dict = frappe._dict(frappe.local.request.form)


class TestLoginDevice(MobileTestBase):
	def test_unknown_device_is_registered_as_pending_without_token(self):
		result = mobile.login_device(self.user.name, PASSWORD, "DEV-BARU-9", {"model": "Pixel 7"})
		self.assertEqual(result["device"]["status"], "Pending")
		self.assertEqual(result["token"], "")
		self.assertEqual(frappe.db.get_value("Device", "DEV-BARU-9", "status"), "pending")

	def test_approved_device_gets_token_and_company_from_perizinan(self):
		result = mobile.login_device(self.user.name, PASSWORD, DEVICE_ID, {"model": "Pixel 7"})
		self.assertEqual(result["device"]["status"], "Disetujui")
		self.assertTrue(result["token"])
		self.assertEqual(result["user"]["company"], "PT Uji Lestari")
		self.assertEqual(result["user"]["province"], "Kalimantan Selatan")
		self.assertEqual(result["user"]["kabupaten"], "Barito Kuala")

	def test_wrong_password_is_rejected(self):
		with self.assertRaises(frappe.AuthenticationError):
			mobile.login_device(self.user.name, "salah-total", DEVICE_ID)


class TestGetBundle(MobileTestBase):
	def _plant(self, kode, plot, status="Perlu Review", kondisi="Baik", lng=114.05, lat=-2.95):
		return frappe.get_doc(
			{
				"doctype": "Plant Geotag",
				"kode": kode,
				"farm_plot": plot,
				"crop": self.crop.name,
				"kondisi": kondisi,
				"status_validasi": status,
				"longitude": lng,
				"latitude": lat,
			}
		).insert(ignore_permissions=True, ignore_mandatory=True, ignore_links=True)

	def test_bundle_uses_real_data(self):
		self._plant("PG-BDL-1", self.plot.name)
		self._plant("PG-BDL-2", self.plot.name, status="Ditolak")

		bundle = mobile.get_bundle()

		self.assertEqual(bundle["assignment"]["farm"], self.farm.name)
		self.assertEqual(bundle["assignment"]["company"], "PT Uji Lestari")
		self.assertEqual(bundle["assignment"]["province"], "Kalimantan Selatan")
		plots = {row["id"]: row for row in bundle["plots"]}
		self.assertEqual(plots[self.plot.name]["target"], 10)
		self.assertEqual(plots[self.plot.name]["planted"], 1)
		self.assertEqual(plots[self.plot_kosong.name]["planted"], 0)
		self.assertIn(self.crop.name, [row["id"] for row in bundle["crops"]])
		self.assertEqual(bundle["rkp_summary"]["target"], 15)
		self.assertEqual(bundle["rkp_summary"]["planted"], 1)
		self.assertEqual(bundle["rkp_summary"]["remaining"], 14)

	def test_bundle_maps_crops_to_plot(self):
		bundle = mobile.get_bundle()
		plots = {row["id"]: row for row in bundle["plots"]}
		# The Planting Record from setUpClass links the plot to a crop.
		assert self.crop.name in plots[self.plot.name]["crop_ids"]
		assert plots[self.plot.name]["crop_id"] == self.crop.name

	def test_existing_plants_exclude_rejected(self):
		self._plant("PG-BDL-3", self.plot.name)
		self._plant("PG-BDL-4", self.plot.name, status="Ditolak")
		ids = [row["id"] for row in mobile.get_bundle()["existing_plants"]]
		self.assertIn("PG-BDL-3", ids)
		self.assertNotIn("PG-BDL-4", ids)

	def test_bundle_version_is_stable_until_data_changes(self):
		first = mobile.get_bundle()["bundle_version"]
		self.assertEqual(first, mobile.get_bundle()["bundle_version"])
		self._plant("PG-BDL-5", self.plot.name)
		self.assertNotEqual(first, mobile.get_bundle()["bundle_version"])

	def test_surveyor_without_assignment_is_rejected(self):
		frappe.db.delete("Penugasan", {"surveyor": self.surveyor.name})
		with self.assertRaises(frappe.ValidationError):
			mobile.get_bundle()

	def test_unapproved_device_cannot_fetch_bundle(self):
		frappe.db.set_value("Device", DEVICE_ID, "status", "blocked")
		with self.assertRaises(frappe.PermissionError):
			mobile.get_bundle()


class TestSyncBatch(MobileTestBase):
	def _payload(self, **overrides):
		base = {
			"farm_plot_id": self.plot.name,
			"crop_id": self.crop.name,
			"captured_wall_time": "2026-11-24T08:15:00Z",
			"lat": -2.95,
			"lon": 114.05,
			"accuracy_m": 4.5,
			"dms": "02S 114E",
			"distance_confirmed_m": 2,
			"photo_sha256": hashlib.sha256(b"foto-uji").hexdigest(),
			"device_id": DEVICE_ID,
			"mock_flagged": False,
		}
		base.update(overrides)
		return base

	def _item(self, client_uuid, **overrides):
		return {
			"client_uuid": client_uuid,
			"doctype": "Plant Geotag",
			"payload": self._payload(**overrides),
		}

	def test_accepted_item_creates_plant_geotag_and_photo_child(self):
		row = mobile.sync_batch([self._item("uuid-accepted-1")])["results"][0]
		self.assertEqual(row["status"], "accepted")
		plant = frappe.get_doc("Plant Geotag", row["server_name"])
		self.assertEqual(plant.client_uuid, "uuid-accepted-1")
		self.assertEqual(plant.farm_plot, self.plot.name)
		self.assertEqual(plant.status_validasi, "Perlu Review")
		self.assertEqual(len(plant.foto), 1)
		self.assertEqual(plant.foto[0].sha256, self._payload()["photo_sha256"])

	def test_retry_is_idempotent(self):
		first = mobile.sync_batch([self._item("uuid-retry-1")])["results"][0]
		second = mobile.sync_batch([self._item("uuid-retry-1")])["results"][0]
		self.assertEqual(second["status"], "duplicate")
		self.assertEqual(second["server_name"], first["server_name"])
		self.assertEqual(frappe.db.count("Plant Geotag", {"client_uuid": "uuid-retry-1"}), 1)

	def test_outside_plot_is_rejected(self):
		row = mobile.sync_batch([self._item("uuid-outside-1", lat=-2.5, lon=114.5)])["results"][0]
		self.assertEqual(row["status"], "rejected")
		self.assertIn("outside_plot", row["reasons"])

	def test_unknown_plot_is_rejected(self):
		row = mobile.sync_batch(
			[self._item("uuid-noplot-1", farm_plot_id="PLOT-TIDAK-ADA")]
		)["results"][0]
		self.assertIn("plot_not_found", row["reasons"])

	def test_unknown_crop_is_rejected(self):
		row = mobile.sync_batch([self._item("uuid-nocrop-1", crop_id="Crop Tidak Ada")])[
			"results"
		][0]
		self.assertIn("plant_type_not_in_plot", row["reasons"])


class TestUploadPhoto(MobileTestBase):
	def _item(self, client_uuid, photo_bytes=b"foto-uji"):
		return {
			"client_uuid": client_uuid,
			"doctype": "Plant Geotag",
			"payload": {
				"farm_plot_id": self.plot.name,
				"crop_id": self.crop.name,
				"captured_wall_time": "2026-11-24T08:15:00Z",
				"lat": -2.95,
				"lon": 114.05,
				"accuracy_m": 4.5,
				"dms": "02S 114E",
				"distance_confirmed_m": 2,
				"photo_sha256": hashlib.sha256(photo_bytes).hexdigest(),
				"device_id": DEVICE_ID,
				"mock_flagged": False,
			},
		}

	def _accepted_plant(self, client_uuid, photo_bytes=b"foto-uji"):
		row = mobile.sync_batch([self._item(client_uuid, photo_bytes)])["results"][0]
		return row["server_name"]

	def test_complete_upload_attaches_private_file(self):
		plant_name = self._accepted_plant("uuid-photo-2", b"abcdefgh")
		self._fake_request("uuid-photo-2", 0, 1, b"abcdefgh")
		result = mobile.upload_photo()
		self.assertTrue(result["complete"])
		self.assertTrue(result["sha256_ok"])
		doc = frappe.get_doc("Plant Geotag", plant_name)
		self.assertTrue(doc.foto[0].foto)
		file_doc = frappe.get_doc("File", {"file_url": doc.foto[0].foto})
		self.assertTrue(file_doc.is_private)
		self.assertEqual(file_doc.attached_to_name, plant_name)

	def test_upload_before_metadata_reports_pending(self):
		self._fake_request("uuid-photo-9", 0, 1, b"abcd")
		result = mobile.upload_photo()
		self.assertEqual(result["reason"], "metadata_pending")
		self.assertFalse(result["complete"])

	def test_hash_mismatch_fails(self):
		self._accepted_plant("uuid-photo-1", b"abcdefgh")
		self._fake_request("uuid-photo-1", 0, 1, b"data-salah")
		result = mobile.upload_photo()
		self.assertFalse(result["complete"])
		self.assertFalse(result["sha256_ok"])
		self.assertEqual(result["reason"], "sha256_mismatch")


class TestMobileHooks(IntegrationTestCase):
	def test_public_names_are_overridden(self):
		overrides = frappe.get_hooks("override_whitelisted_methods")
		expected = {
			"geotag_das.api.auth.login_device": "agriculture_management.field_api.api.mobile.login_device",
			"geotag_das.api.mobile.get_bundle": "agriculture_management.field_api.api.mobile.get_bundle",
			"geotag_das.api.mobile.sync_batch": "agriculture_management.field_api.api.mobile.sync_batch",
			"geotag_das.api.mobile.upload_photo": "agriculture_management.field_api.api.mobile.upload_photo",
		}
		for public, target in expected.items():
			self.assertIn(target, overrides.get(public) or [])
			self.assertTrue(callable(frappe.get_attr(target)), target)

	def test_new_field_api_names_are_aliased(self):
		overrides = frappe.get_hooks("override_whitelisted_methods")
		for name in ("mobile.get_bundle", "mobile.sync_batch", "auth.login_device"):
			new_public = f"field_api.api.{name}"
			old_public = f"geotag_das.api.{name}"
			self.assertTrue(overrides.get(new_public), new_public)
			self.assertEqual(overrides.get(new_public), overrides.get(old_public))


class TestSyncableClientUuid(IntegrationTestCase):
	def test_syncable_doctypes_have_unique_client_uuid(self):
		for doctype in ("Farm Activity", "Harvest Record"):
			field = frappe.get_meta(doctype).get_field("client_uuid")
			self.assertIsNotNone(field, doctype)
			self.assertTrue(field.unique, doctype)


class TestFarmerOwnership(IntegrationTestCase):
	def test_farm_has_owner_user(self):
		field = frappe.get_meta("Farm").get_field("owner_user")
		self.assertIsNotNone(field)
		self.assertEqual(field.options, "User")


class TestHarvestRecordSync(MobileTestBase):
	def _item(self, client_uuid, **overrides):
		payload = {
			"farm": self.farm.name,
			"farm_plot": self.plot.name,
			"crop": self.crop.name,
			"season": self.season.name,
			"planting_record": self.planting_record.name,
			"harvest_date": "2026-12-13",
			"yield_unit": "Kg",
			"net_weight": 120,
			"status": "Draft",
			"device_id": DEVICE_ID,
		}
		payload.update(overrides)
		return {"client_uuid": client_uuid, "doctype": "Harvest Record", "payload": payload}

	def test_harvest_record_synced(self):
		row = mobile.sync_batch([self._item("hr-1")])["results"][0]
		self.assertEqual(row["status"], "accepted", row)
		self.assertTrue(frappe.db.exists("Harvest Record", {"client_uuid": "hr-1"}))

	def test_harvest_record_missing_required_link_rejected(self):
		item = self._item("hr-2")
		del item["payload"]["season"]
		del item["payload"]["planting_record"]
		row = mobile.sync_batch([item])["results"][0]
		self.assertEqual(row["status"], "rejected")
		self.assertIn("missing_required_link", row["reasons"])
		self.assertFalse(frappe.db.exists("Harvest Record", {"client_uuid": "hr-2"}))


class TestFarmActivitySync(MobileTestBase):
	def _item(self, client_uuid, **overrides):
		payload = {
			"farm": self.farm.name,
			"farm_plot": self.plot.name,
			"activity_type": self.activity_type.name,
			"activity_date": "2026-12-13",
			"status": "Completed",
			"device_id": DEVICE_ID,
		}
		payload.update(overrides)
		return {"client_uuid": client_uuid, "doctype": "Farm Activity", "payload": payload}

	def test_farm_activity_synced_and_idempotent(self):
		first = mobile.sync_batch([self._item("fa-1")])["results"][0]
		self.assertEqual(first["status"], "accepted", first)
		self.assertTrue(frappe.db.exists("Farm Activity", {"client_uuid": "fa-1"}))
		again = mobile.sync_batch([self._item("fa-1")])["results"][0]
		self.assertEqual(again["status"], "duplicate")

	def test_farm_activity_foreign_farm_rejected(self):
		row = mobile.sync_batch([self._item("fa-2", farm="FARM-LAIN")])["results"][0]
		self.assertEqual(row["status"], "rejected")
		self.assertIn("farm_not_owned", row["reasons"])
		self.assertFalse(frappe.db.exists("Farm Activity", {"client_uuid": "fa-2"}))


class TestFarmerBundle(MobileTestBase):
	def test_farmer_bundle_for_farm_owner(self):
		frappe.set_user(self.petani_user.name)
		result = mobile.get_bundle()
		self.assertEqual(result["role"], "petani")
		self.assertEqual([f["id"] for f in result["farms"]], [self.farm.name])
		self.assertTrue(result["farms"][0]["plots"])
		self.assertIn(self.crop.name, [row["id"] for row in result["crops"]])
		self.assertTrue(result["activity_types"])

	def test_farmer_with_no_farms_gets_empty_bundle(self):
		frappe.set_user(self.petani_no_farm.name)
		result = mobile.get_bundle()
		self.assertEqual(result["role"], "petani")
		self.assertEqual(result["farms"], [])

	def test_farmer_can_sync_activity_on_owned_farm(self):
		frappe.set_user(self.petani_user.name)
		item = {
			"client_uuid": "fa-petani-1",
			"doctype": "Farm Activity",
			"payload": {
				"farm": self.farm.name,
				"farm_plot": self.plot.name,
				"activity_type": self.activity_type.name,
				"activity_date": "2026-12-13",
				"status": "Completed",
				"device_id": "PETANI-DEV",
			},
		}
		row = mobile.sync_batch([item])["results"][0]
		self.assertEqual(row["status"], "accepted", row)

	def test_surveyor_bundle_has_role(self):
		self.assertEqual(mobile.get_bundle()["role"], "surveyor")


class TestPetaniLogin(MobileTestBase):
	def test_petani_login_auto_approves_device_and_returns_petani_role(self):
		result = mobile.login_device(
			username=self.petani_user.name,
			password=PASSWORD,
			device_id="PETANI-DEV-1",
			device_info={"platform": "android"},
		)
		self.assertEqual(result["role"], "Petani")
		self.assertEqual(result["device"]["status"], "Disetujui")
		self.assertTrue(result["token"])
		self.assertEqual(result["user"]["province"], self.farm.province)
		device = frappe.db.get_value(
			"Device", {"device_id": "PETANI-DEV-1"}, ["status", "surveyor"], as_dict=True
		)
		self.assertEqual(device["status"], "approved")
		self.assertFalse(device["surveyor"])
