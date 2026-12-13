"""Tes backend sinkronisasi mobile (P1). Jalankan dengan CI=1."""

import hashlib
import json
import os
import shutil
import unittest
from io import BytesIO

import frappe
from frappe.tests.utils import FrappeTestCase
from werkzeug.test import EnvironBuilder

from hse_qita.geotag_das.api import _mobile, gis, mobile
from hse_qita.geotag_das.api._utils import haversine_m, point_in_polygon

SQUARE = {
    "type": "Polygon",
    "coordinates": [[[114.0, -3.0], [114.1, -3.0], [114.1, -2.9], [114.0, -2.9], [114.0, -3.0]]],
}


class TestMobileGeo(FrappeTestCase):
    def test_haversine_matches_known_distance(self):
        # 0,001° lintang ≈ 111,2 m.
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

    def test_point_in_polygon_respects_hole(self):
        donut = {
            "type": "Polygon",
            "coordinates": [
                [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]],
                [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]],
            ],
        }
        self.assertTrue(point_in_polygon(1, 1, donut))
        self.assertFalse(point_in_polygon(5, 5, donut))

    def test_point_in_polygon_supports_multipolygon(self):
        multi = {
            "type": "MultiPolygon",
            "coordinates": [
                [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]],
                [[[5, 5], [6, 5], [6, 6], [5, 6], [5, 5]]],
            ],
        }
        self.assertTrue(point_in_polygon(5.5, 5.5, multi))
        self.assertFalse(point_in_polygon(3, 3, multi))

    def test_point_in_polygon_returns_false_without_geometry(self):
        self.assertFalse(point_in_polygon(114.05, -2.95, None))
        self.assertFalse(point_in_polygon(114.05, -2.95, {"type": "Point", "coordinates": [1, 2]}))


class TestMobileSchema(FrappeTestCase):
    def test_custom_fields_exist_in_db(self):
        expected = [
            ("Tanaman", "client_uuid"),
            ("Tanaman", "waktu_tanam"),
            ("Foto Tanaman", "sha256"),
            ("Jenis Tanaman", "max_distance_m"),
            ("Device", "reason"),
            ("Sesi Surveyor", "client_uuid"),
        ]
        for doctype, fieldname in expected:
            self.assertTrue(
                frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": fieldname}),
                f"Custom Field {doctype}.{fieldname} tidak ada",
            )
            self.assertTrue(
                frappe.db.has_column(doctype, fieldname),
                f"Kolom {doctype}.{fieldname} belum ada; jalankan bench migrate lagi",
            )

    def test_client_uuid_has_unique_index(self):
        rows = frappe.db.sql(
            "SHOW INDEX FROM `tabTanaman` WHERE Column_name = 'client_uuid' AND Non_unique = 0"
        )
        self.assertTrue(rows, "client_uuid harus ber-index unik")

    def test_device_status_accepts_rejected(self):
        options = (frappe.get_meta("Device").get_field("status").options or "").split("\n")
        self.assertIn("rejected", options)

    def test_oauth_client_exists(self):
        self.assertTrue(frappe.db.exists("OAuth Client", {"app_name": "Geotag DAS Mobile"}))


PASSWORD = "RahasiaUji#2026"
DEVICE_ID = "DEV-MOB-001"
MOBILE_BOUNDARY = {
    "type": "Polygon",
    "coordinates": [[[114.0, -3.0], [114.1, -3.0], [114.1, -2.9], [114.0, -2.9], [114.0, -3.0]]],
}


class MobileTestBase(FrappeTestCase):
    """Data uji nyata (dibuat di DB, di-rollback oleh FrappeTestCase)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        frappe.set_user("Administrator")
        cls.user = frappe.get_doc(
            {
                "doctype": "User",
                "email": "srv-mobile@example.com",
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
        cls.sk_ippkh = frappe.get_doc(
            {
                "doctype": "SK IPPKH",
                "nomor_sk": "11/IPPKH/UJI",
                "tanggal_sk": "2026-01-10",
                "entitas": "PT Uji Lestari",
                "luas_ha": 100,
            }
        ).insert(ignore_permissions=True)
        cls.sk = frappe.get_doc(
            {
                "doctype": "SK Rehab DAS",
                "nomor_sk": "SK-MOB-2026-001",
                "tahun_sk": 2026,
                "sk_ippkh": cls.sk_ippkh.name,
                "nama_das": "DAS Uji Mobile",
                "provinsi": "Kalimantan Selatan",
                "kabupaten": "Barito Kuala",
                "status": "Sedang Berjalan",
                "luas_kewajiban_ha": 10,
            }
        ).insert(ignore_permissions=True)
        cls.blok = frappe.get_doc(
            {
                "doctype": "Blok",
                "kode": "BLK-MOB",
                "sk_rehab_das": cls.sk.name,
                "luasan_ha": 1,
                "status": "Sedang Ditanam",
                "boundary": json.dumps(MOBILE_BOUNDARY),
            }
        ).insert(ignore_permissions=True)
        cls.petak = frappe.get_doc(
            {
                "doctype": "Petak",
                "kode": "PTK-01",
                "blok": cls.blok.name,
                "luasan_ha": 0.5,
                "jumlah_tanaman": 10,
                "boundary": json.dumps(MOBILE_BOUNDARY),
            }
        ).insert(ignore_permissions=True)
        cls.petak_kosong = frappe.get_doc(
            {
                "doctype": "Petak",
                "kode": "PTK-02",
                "blok": cls.blok.name,
                "luasan_ha": 0.5,
                "jumlah_tanaman": 5,
                "boundary": json.dumps(MOBILE_BOUNDARY),
            }
        ).insert(ignore_permissions=True)
        cls.jenis = frappe.get_doc(
            {
                "doctype": "Jenis Tanaman",
                "nama": "Meranti Uji",
                "kode": "JT-UJI",
                "kategori": "Kayu Keras",
                "max_distance_m": 3,
            }
        ).insert(ignore_permissions=True)
        cls.device = frappe.get_doc(
            {
                "doctype": "Device",
                "device_id": DEVICE_ID,
                "surveyor": cls.surveyor.name,
                "status": "approved",
            }
        ).insert(ignore_permissions=True)
        cls.penugasan = frappe.get_doc(
            {
                "doctype": "Penugasan",
                "surveyor": cls.surveyor.name,
                "sk_rehab_das": cls.sk.name,
                "wilayah": "Barito Kuala",
                "periode": "2026",
                "status": "Berjalan",
            }
        ).insert(ignore_permissions=True)

    def setUp(self):
        # FrappeTestCase hanya rollback di akhir kelas; savepoint per tes menjaga
        # perubahan status Device/Petak tidak bocor ke tes berikutnya.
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
    def test_wrong_password_is_rejected(self):
        with self.assertRaises(frappe.AuthenticationError):
            mobile.login_device(self.user.name, "salah-total", DEVICE_ID)

    def test_unknown_device_is_registered_as_pending_without_token(self):
        result = mobile.login_device(
            self.user.name,
            PASSWORD,
            "DEV-BARU-9",
            {"platform": "android", "model": "Pixel 7", "app_version": "1.0.0"},
        )
        self.assertEqual(result["device"]["status"], "Pending")
        self.assertEqual(result["token"], "")
        self.assertEqual(frappe.db.get_value("Device", "DEV-BARU-9", "status"), "pending")

    def test_approved_device_gets_valid_bearer_token(self):
        result = mobile.login_device(self.user.name, PASSWORD, DEVICE_ID, {"model": "Pixel 7"})
        self.assertEqual(result["device"]["status"], "Disetujui")
        self.assertTrue(result["token"])
        self.assertEqual(result["user"]["company"], "PT Uji Lestari")
        self.assertEqual(result["user"]["province"], "Kalimantan Selatan")
        self.assertEqual(result["user"]["kabupaten"], "Barito Kuala")

        from frappe.oauth import OAuthWebRequestValidator

        self.assertTrue(
            OAuthWebRequestValidator().validate_bearer_token(result["token"], ["all"], frappe._dict())
        )
        self.assertEqual(
            frappe.db.get_value("OAuth Bearer Token", result["token"], "user"), self.user.name
        )

    def test_device_of_another_surveyor_is_rejected(self):
        other = frappe.get_doc(
            {
                "doctype": "Surveyor",
                "nama": "Surveior Lain",
                "status": "Aktif",
                "device_id": "DEV-ORANG-LAIN",
            }
        ).insert(ignore_permissions=True)
        frappe.get_doc(
            {
                "doctype": "Device",
                "device_id": "DEV-ORANG-LAIN",
                "surveyor": other.name,
                "status": "approved",
            }
        ).insert(ignore_permissions=True)
        with self.assertRaises(frappe.PermissionError):
            mobile.login_device(self.user.name, PASSWORD, "DEV-ORANG-LAIN")

    def test_blocked_device_gets_no_token(self):
        frappe.db.set_value("Device", DEVICE_ID, "status", "blocked")
        result = mobile.login_device(self.user.name, PASSWORD, DEVICE_ID)
        self.assertEqual(result["device"]["status"], "Diblokir")
        self.assertEqual(result["token"], "")

    def test_decide_device_tolak_sets_reason(self):
        frappe.set_user("Administrator")
        from hse_qita.geotag_das.api import surveyor

        surveyor.decide_device(DEVICE_ID, "tolak", alasan="IMEI tidak dikenal")
        self.assertEqual(frappe.db.get_value("Device", DEVICE_ID, "status"), "rejected")
        self.assertEqual(frappe.db.get_value("Device", DEVICE_ID, "reason"), "IMEI tidak dikenal")


class TestGetBundle(MobileTestBase):
    def _plant(self, kode, petak, status="Perlu Review", kondisi="Baik", lng=114.05, lat=-2.95, client_uuid=None):
        return frappe.get_doc(
            {
                "doctype": "Tanaman",
                "kode": kode,
                "sk_rehab_das": self.sk.name,
                "petak": petak,
                "blok": self.blok.name,
                "jenis_tanaman": self.jenis.name,
                "kondisi": kondisi,
                "status_validasi": status,
                "longitude": lng,
                "latitude": lat,
                "client_uuid": client_uuid,
            }
        ).insert(ignore_permissions=True)

    def test_bundle_uses_real_data(self):
        self._plant("TNM-BDL-1", self.petak.name)
        self._plant("TNM-BDL-2", self.petak.name, status="Ditolak")

        bundle = mobile.get_bundle()

        self.assertEqual(bundle["assignment"]["sk_rehab_das"], self.sk.name)
        self.assertEqual(bundle["assignment"]["company"], "PT Uji Lestari")
        self.assertEqual(bundle["assignment"]["province"], "Kalimantan Selatan")
        self.assertEqual(len(bundle["blocks"]), 1)
        petaks = {row["id"]: row for row in bundle["blocks"][0]["petaks"]}
        self.assertEqual(petaks[self.petak.name]["target"], 10)
        self.assertEqual(petaks[self.petak.name]["planted"], 1)  # Ditolak tidak dihitung
        self.assertEqual(petaks[self.petak_kosong.name]["planted"], 0)
        self.assertIn(self.jenis.name, [row["id"] for row in bundle["plant_types"]])
        self.assertEqual(bundle["rkp_summary"]["target"], 15)
        self.assertEqual(bundle["rkp_summary"]["planted"], 1)
        self.assertEqual(bundle["rkp_summary"]["remaining"], 14)
        self.assertEqual(bundle["validation_settings"]["max_accuracy_m"], 10)

    def test_existing_plants_exclude_rejected(self):
        self._plant("TNM-BDL-3", self.petak.name)
        self._plant("TNM-BDL-4", self.petak.name, status="Ditolak")
        ids = [row["id"] for row in mobile.get_bundle()["existing_plants"]]
        self.assertIn("TNM-BDL-3", ids)
        self.assertNotIn("TNM-BDL-4", ids)

    def test_bundle_version_is_stable_until_data_changes(self):
        first = mobile.get_bundle()["bundle_version"]
        self.assertEqual(first, mobile.get_bundle()["bundle_version"])
        self._plant("TNM-BDL-5", self.petak.name)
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
            "petak_id": self.petak.name,
            "plant_type_id": self.jenis.name,
            "captured_wall_time": "2026-11-24T08:15:00Z",
            "captured_monotonic_ms": 12000,
            "lat": -2.95,
            "lon": 114.05,
            "accuracy_m": 4.5,
            "heading": 90,
            "dms": "02°57'00.0\"S 114°03'00.0\"E",
            "distance_confirmed_m": 2,
            "distance_checklist": {"nearest_m": 2, "source": "checklist"},
            "photo_sha256": hashlib.sha256(b"foto-uji").hexdigest(),
            "device_id": DEVICE_ID,
            "mock_flagged": False,
        }
        base.update(overrides)
        return base

    def _item(self, client_uuid, **overrides):
        return {"client_uuid": client_uuid, "doctype": "Plant Geotag", "payload": self._payload(**overrides)}

    def _existing_plant(self, kode, petak, lng=114.05, lat=-2.95, status="Disetujui"):
        return frappe.get_doc(
            {
                "doctype": "Tanaman",
                "kode": kode,
                "sk_rehab_das": self.sk.name,
                "petak": petak,
                "blok": self.blok.name,
                "jenis_tanaman": self.jenis.name,
                "kondisi": "Baik",
                "status_validasi": status,
                "longitude": lng,
                "latitude": lat,
            }
        ).insert(ignore_permissions=True)

    def test_accepted_item_creates_plant_and_photo_child(self):
        result = mobile.sync_batch([self._item("uuid-accepted-1")])
        row = result["results"][0]
        self.assertEqual(row["status"], "accepted")
        self.assertTrue(row["server_name"].startswith("TNM-"))

        plant = frappe.get_doc("Tanaman", row["server_name"])
        self.assertEqual(plant.client_uuid, "uuid-accepted-1")
        self.assertEqual(plant.petak, self.petak.name)
        self.assertEqual(plant.status_validasi, "Perlu Review")
        self.assertEqual(str(plant.waktu_tanam), "2026-11-24 08:15:00")
        self.assertEqual(len(plant.foto), 1)
        self.assertEqual(plant.foto[0].client_uuid, "uuid-accepted-1")
        self.assertEqual(plant.foto[0].sha256, self._payload()["photo_sha256"])

    def test_retry_is_idempotent(self):
        first = mobile.sync_batch([self._item("uuid-retry-1")])["results"][0]
        second = mobile.sync_batch([self._item("uuid-retry-1")])["results"][0]
        self.assertEqual(second["status"], "duplicate")
        self.assertEqual(second["server_name"], first["server_name"])
        self.assertEqual(frappe.db.count("Tanaman", {"client_uuid": "uuid-retry-1"}), 1)

    def test_outside_petak_is_rejected(self):
        row = mobile.sync_batch([self._item("uuid-outside-1", lat=-2.5, lon=114.5)])["results"][0]
        self.assertEqual(row["status"], "rejected")
        self.assertIn("outside_petak", row["reasons"])
        self.assertFalse(frappe.db.exists("Tanaman", {"client_uuid": "uuid-outside-1"}))

    def test_blocked_device_rejects_without_raising(self):
        frappe.db.set_value("Device", DEVICE_ID, "status", "blocked")
        row = mobile.sync_batch([self._item("uuid-blocked-1")])["results"][0]
        self.assertEqual(row["status"], "rejected")
        self.assertIn("device_not_approved", row["reasons"])

    def test_mock_location_is_rejected(self):
        row = mobile.sync_batch([self._item("uuid-mock-1", mock_flagged=True)])["results"][0]
        self.assertIn("mock_location_blocked", row["reasons"])

    def test_accuracy_above_threshold_is_rejected(self):
        row = mobile.sync_batch([self._item("uuid-acc-1", accuracy_m=25)])["results"][0]
        self.assertIn("accuracy_exceeded", row["reasons"])

    def test_missing_accuracy_is_rejected(self):
        row = mobile.sync_batch([self._item("uuid-acc-2", accuracy_m=None)])["results"][0]
        self.assertIn("accuracy_missing", row["reasons"])

    def test_claimed_distance_above_threshold_is_rejected(self):
        row = mobile.sync_batch([self._item("uuid-dist-1", distance_confirmed_m=5)])["results"][0]
        self.assertIn("distance_exceeded", row["reasons"])

    def test_too_far_from_existing_plant_is_rejected(self):
        self._existing_plant("TNM-SYNC-NEAR", self.petak.name, lng=114.05, lat=-2.95)
        row = mobile.sync_batch([self._item("uuid-far-1", lon=114.0506, lat=-2.95)])["results"][0]
        self.assertIn("too_far_from_existing_plant", row["reasons"])

    def test_near_existing_plant_is_accepted(self):
        self._existing_plant("TNM-SYNC-NEAR2", self.petak.name, lng=114.05, lat=-2.95)
        row = mobile.sync_batch([self._item("uuid-near-1", lon=114.05002, lat=-2.95)])["results"][0]
        self.assertEqual(row["status"], "accepted")

    def test_empty_petak_skips_distance_rule(self):
        row = mobile.sync_batch(
            [self._item("uuid-empty-1", petak_id=self.petak_kosong.name)]
        )["results"][0]
        self.assertEqual(row["status"], "accepted")

    def test_rejected_plant_does_not_block_new_capture(self):
        self._existing_plant("TNM-SYNC-REJ", self.petak.name, lng=114.05, lat=-2.95, status="Ditolak")
        row = mobile.sync_batch([self._item("uuid-rej-1", lon=114.0506, lat=-2.95)])["results"][0]
        self.assertEqual(row["status"], "accepted")

    def test_unknown_petak_is_rejected(self):
        row = mobile.sync_batch([self._item("uuid-nopetak-1", petak_id="PTK-TIDAK-ADA")])["results"][0]
        self.assertIn("petak_not_found", row["reasons"])

    def test_unknown_plant_type_is_rejected(self):
        row = mobile.sync_batch([self._item("uuid-nojenis-1", plant_type_id="Jenis Tidak Ada")])["results"][0]
        self.assertIn("plant_type_not_in_petak", row["reasons"])

    def test_invalid_coordinates_are_rejected(self):
        row = mobile.sync_batch([self._item("uuid-coord-1", lat=None, lon=None)])["results"][0]
        self.assertIn("invalid_coordinates", row["reasons"])

    def test_missing_photo_hash_is_rejected(self):
        row = mobile.sync_batch([self._item("uuid-nosha-1", photo_sha256="")])["results"][0]
        self.assertIn("photo_sha256_missing", row["reasons"])

    def test_petak_without_boundary_skips_inside_check(self):
        frappe.db.set_value("Petak", self.petak_kosong.name, "boundary", None)
        row = mobile.sync_batch(
            [
                self._item(
                    "uuid-nobound-1",
                    petak_id=self.petak_kosong.name,
                    lon=114.5,
                    lat=-2.5,
                )
            ]
        )["results"][0]
        self.assertEqual(row["status"], "accepted")

    def test_unsupported_doctype_is_rejected_not_raised(self):
        item = {"client_uuid": "uuid-doctype-1", "doctype": "Waypoint", "payload": {}}
        row = mobile.sync_batch([item])["results"][0]
        self.assertEqual(row["status"], "rejected")
        self.assertIn("unsupported_doctype", row["reasons"])

    def test_batch_continues_after_a_rejected_item(self):
        results = mobile.sync_batch(
            [self._item("uuid-batch-bad", lat=-2.5, lon=114.5), self._item("uuid-batch-good")]
        )["results"]
        self.assertEqual(results[0]["status"], "rejected")
        self.assertEqual(results[1]["status"], "accepted")


class TestUploadPhoto(MobileTestBase):
    def _item(self, client_uuid, photo_bytes=b"foto-uji"):
        return {
            "client_uuid": client_uuid,
            "doctype": "Plant Geotag",
            "payload": {
                "petak_id": self.petak.name,
                "plant_type_id": self.jenis.name,
                "captured_wall_time": "2026-11-24T08:15:00Z",
                "lat": -2.95,
                "lon": 114.05,
                "accuracy_m": 4.5,
                "dms": "02°57'00.0\"S 114°03'00.0\"E",
                "distance_confirmed_m": 2,
                "photo_sha256": hashlib.sha256(photo_bytes).hexdigest(),
                "device_id": DEVICE_ID,
                "mock_flagged": False,
            },
        }

    def _accepted_plant(self, client_uuid, photo_bytes=b"foto-uji"):
        row = mobile.sync_batch([self._item(client_uuid, photo_bytes)])["results"][0]
        return row["server_name"]

    def tearDown(self):
        for uuid in ("uuid-photo-1", "uuid-photo-2", "uuid-photo-3"):
            shutil.rmtree(_mobile.chunk_dir(uuid), ignore_errors=True)
        super().tearDown()

    def test_partial_chunks_report_progress(self):
        self._accepted_plant("uuid-photo-1", b"abcdefgh")
        self._fake_request("uuid-photo-1", 0, 2, b"abcd")
        first = mobile.upload_photo()
        self.assertFalse(first["complete"])
        self.assertEqual(first["received_chunks"], 1)
        self.assertEqual(first["total_chunks"], 2)

    def test_complete_upload_attaches_private_file(self):
        plant = self._accepted_plant("uuid-photo-2", b"abcdefgh")
        self._fake_request("uuid-photo-2", 0, 2, b"abcd")
        mobile.upload_photo()
        self._fake_request("uuid-photo-2", 1, 2, b"efgh")
        result = mobile.upload_photo()

        self.assertTrue(result["complete"])
        self.assertTrue(result["sha256_ok"])
        self.assertFalse(os.path.isdir(_mobile.chunk_dir("uuid-photo-2")))

        doc = frappe.get_doc("Tanaman", plant)
        self.assertTrue(doc.foto[0].foto)
        file_doc = frappe.get_doc("File", {"file_url": doc.foto[0].foto})
        self.assertTrue(file_doc.is_private)
        self.assertEqual(file_doc.attached_to_name, plant)

    def test_repeated_chunk_is_idempotent(self):
        self._accepted_plant("uuid-photo-3", b"abcdefgh")
        self._fake_request("uuid-photo-3", 0, 2, b"abcd")
        mobile.upload_photo()
        self._fake_request("uuid-photo-3", 0, 2, b"abcd")
        again = mobile.upload_photo()
        self.assertEqual(again["received_chunks"], 1)

    def test_device_blocked_upload_is_rejected_not_raised(self):
        self._accepted_plant("uuid-photo-1", b"abcdefgh")
        frappe.db.set_value("Device", DEVICE_ID, "status", "blocked")
        self._fake_request("uuid-photo-1", 0, 1, b"abcdefgh")
        result = mobile.upload_photo()
        self.assertEqual(result["reason"], "device_not_approved")
        self.assertFalse(result["complete"])

    def test_metadata_retry_after_upload_keeps_single_photo(self):
        plant = self._accepted_plant("uuid-photo-2", b"abcdefgh")
        self._fake_request("uuid-photo-2", 0, 1, b"abcdefgh")
        self.assertTrue(mobile.upload_photo()["complete"])

        row = mobile.sync_batch([self._item("uuid-photo-2", b"abcdefgh")])["results"][0]
        self.assertEqual(row["status"], "duplicate")
        doc = frappe.get_doc("Tanaman", plant)
        self.assertEqual(len(doc.foto), 1)
        self.assertTrue(doc.foto[0].foto)

    def test_hash_mismatch_fails_and_cleans_chunks(self):
        self._accepted_plant("uuid-photo-1", b"abcdefgh")
        self._fake_request("uuid-photo-1", 0, 1, b"data-salah")
        result = mobile.upload_photo()
        self.assertFalse(result["complete"])
        self.assertFalse(result["sha256_ok"])
        self.assertEqual(result["reason"], "sha256_mismatch")
        self.assertFalse(os.path.isdir(_mobile.chunk_dir("uuid-photo-1")))

    def test_upload_before_metadata_reports_pending(self):
        self._fake_request("uuid-photo-2", 0, 1, b"abcd")
        result = mobile.upload_photo()
        self.assertEqual(result["reason"], "metadata_pending")
        self.assertFalse(result["complete"])

    def test_upload_after_rejected_metadata_reports_rejected_and_cleans(self):
        mobile.sync_batch(
            [
                {
                    "client_uuid": "uuid-photo-3",
                    "doctype": "Plant Geotag",
                    "payload": {},
                }
            ]
        )
        self._fake_request("uuid-photo-3", 0, 1, b"abcd")
        mobile.upload_photo()
        self._fake_request("uuid-photo-3", 0, 1, b"abcd")
        result = mobile.upload_photo()
        self.assertEqual(result["reason"], "metadata_rejected")
        self.assertFalse(os.path.isdir(_mobile.chunk_dir("uuid-photo-3")))

    def test_missing_upload_parameters_are_rejected(self):
        self._fake_request("uuid-photo-1", 0, 1, b"abcd")
        frappe.local.form_dict = frappe._dict({"client_uuid": "uuid-photo-1"})
        with self.assertRaises(frappe.ValidationError):
            mobile.upload_photo()


class TestMobileHooks(FrappeTestCase):
    def test_public_names_are_overridden(self):
        overrides = frappe.get_hooks("override_whitelisted_methods")
        expected = {
            "geotag_das.api.auth.login_device": "hse_qita.geotag_das.api.mobile.login_device",
            "geotag_das.api.mobile.get_bundle": "hse_qita.geotag_das.api.mobile.get_bundle",
            "geotag_das.api.mobile.sync_batch": "hse_qita.geotag_das.api.mobile.sync_batch",
            "geotag_das.api.mobile.upload_photo": "hse_qita.geotag_das.api.mobile.upload_photo",
        }
        for public, target in expected.items():
            # frappe.get_hooks selalu mengembalikan nilai hook sebagai list.
            self.assertIn(target, overrides.get(public) or [])
            self.assertTrue(callable(frappe.get_attr(target)), target)


class TestWebGisLoop(MobileTestBase):
    def test_synced_plant_appears_in_gis_layer(self):
        mobile.sync_batch(
            [
                {
                    "client_uuid": "uuid-loop-1",
                    "doctype": "Plant Geotag",
                    "payload": {
                        "petak_id": self.petak_kosong.name,
                        "plant_type_id": self.jenis.name,
                        "captured_wall_time": "2026-11-24T08:15:00Z",
                        "lat": -2.95,
                        "lon": 114.05,
                        "accuracy_m": 4.5,
                        "dms": "02°57'00.0\"S 114°03'00.0\"E",
                        "distance_confirmed_m": 2,
                        "photo_sha256": hashlib.sha256(b"x").hexdigest(),
                        "device_id": DEVICE_ID,
                        "mock_flagged": False,
                    },
                }
            ]
        )
        # Layer WebGIS dibaca dengan akun berhak baca (bukan akun capture).
        frappe.set_user("Administrator")
        features = gis.get_features("tanaman", json.dumps([113.9, -3.1, 114.2, -2.8]), 12)[
            "features"
        ]
        coords = [tuple(row["geometry"]["coordinates"]) for row in features]
        self.assertIn((114.05, -2.95), coords)


class TestReviewHardening(MobileTestBase):
    def _payload(self, **overrides):
        base = {
            "petak_id": self.petak.name,
            "plant_type_id": self.jenis.name,
            "captured_wall_time": "2026-11-24T08:15:00Z",
            "lat": -2.95,
            "lon": 114.05,
            "accuracy_m": 4.5,
            "distance_confirmed_m": 2,
            "photo_sha256": hashlib.sha256(b"foto-uji").hexdigest(),
            "device_id": DEVICE_ID,
            "mock_flagged": False,
        }
        base.update(overrides)
        return base

    def _item(self, client_uuid, payload=None):
        return {
            "client_uuid": client_uuid,
            "doctype": "Plant Geotag",
            "payload": self._payload() if payload is None else payload,
        }

    def test_client_uuid_traversal_is_rejected_and_keeps_files(self):
        sentinel = frappe.get_site_path("review-sentinel-uuid")
        os.makedirs(sentinel, exist_ok=True)
        marker = os.path.join(sentinel, "keep.txt")
        with open(marker, "w", encoding="utf-8") as handle:
            handle.write("keep")
        try:
            row = mobile.sync_batch(
                [self._item("../../review-sentinel-uuid", payload={})]
            )["results"][0]
            self.assertEqual(row["status"], "rejected")
            self.assertIn("invalid_client_uuid", row["reasons"])

            self._fake_request("../../review-sentinel-uuid", 0, 1, b"abcd")
            result = mobile.upload_photo()
            self.assertFalse(result["complete"])
            self.assertEqual(result["reason"], "invalid_client_uuid")
            self.assertTrue(os.path.exists(marker))
        finally:
            shutil.rmtree(sentinel, ignore_errors=True)

    def test_absolute_client_uuid_is_rejected(self):
        row = mobile.sync_batch(
            [self._item("/tmp/opencode/tidak-boleh", payload={})]
        )["results"][0]
        self.assertEqual(row["status"], "rejected")
        self.assertIn("invalid_client_uuid", row["reasons"])

    def test_login_device_is_post_only(self):
        methods = next(
            value
            for key, value in frappe.allowed_http_methods_for_whitelisted_func.items()
            if getattr(key, "__name__", None) == "login_device"
        )
        self.assertEqual(methods, ["POST"])

    def test_login_device_is_rate_limited(self):
        from frappe.auth import get_login_attempt_tracker

        user = frappe.get_doc(
            {
                "doctype": "User",
                "email": "srv-throttle@example.com",
                "first_name": "Throttle",
                "send_welcome_email": 0,
                "new_password": PASSWORD,
            }
        ).insert(ignore_permissions=True)
        tracker = get_login_attempt_tracker(user.name, raise_locked_exception=False)
        try:
            for _attempt in range(tracker.max_failed_logins + 1):
                with self.assertRaises(frappe.AuthenticationError):
                    mobile.login_device(user.name, "salah-total", DEVICE_ID)
            with self.assertRaises(frappe.AuthenticationError):
                mobile.login_device(user.name, PASSWORD, DEVICE_ID)
        finally:
            tracker.add_success_attempt()

    def test_malformed_item_does_not_stop_batch(self):
        results = mobile.sync_batch(
            [
                "bukan-dict",
                self._item(
                    "uuid-bad-time",
                    payload=self._payload(captured_wall_time="bukan-tanggal"),
                ),
                self._item("uuid-good-1"),
            ]
        )["results"]
        self.assertEqual(results[0]["status"], "rejected")
        self.assertIn("invalid_item", results[0]["reasons"])
        self.assertEqual(results[1]["status"], "rejected")
        self.assertIn("invalid_item", results[1]["reasons"])
        self.assertEqual(results[2]["status"], "accepted")

    def test_invalid_boundary_does_not_stop_batch(self):
        frappe.db.set_value("Petak", self.petak.name, "boundary", "{rusak")
        results = mobile.sync_batch(
            [
                self._item("uuid-bad-boundary"),
                self._item("uuid-good-2", payload=self._payload(petak_id=self.petak_kosong.name)),
            ]
        )["results"]
        self.assertEqual(results[0]["status"], "rejected")
        self.assertIn("invalid_item", results[0]["reasons"])
        self.assertEqual(results[1]["status"], "accepted")

    def test_zero_coordinate_plant_is_ignored(self):
        frappe.get_doc(
            {
                "doctype": "Tanaman",
                "kode": "TNM-ZERO-1",
                "sk_rehab_das": self.sk.name,
                "petak": self.petak.name,
                "blok": self.blok.name,
                "jenis_tanaman": self.jenis.name,
                "kondisi": "Baik",
                "status_validasi": "Disetujui",
                "longitude": 0,
                "latitude": 0,
            }
        ).insert(ignore_permissions=True)

        row = mobile.sync_batch([self._item("uuid-zero-1")])["results"][0]
        self.assertEqual(row["status"], "accepted")
        exported = [
            (item["lon"], item["lat"])
            for item in mobile.get_bundle()["existing_plants"]
        ]
        self.assertNotIn((0.0, 0.0), exported)

    def test_login_device_throttle_applies_to_username_case_variants(self):
        from frappe.auth import get_login_attempt_tracker

        canonical = self.user.name
        tracker = get_login_attempt_tracker(canonical, raise_locked_exception=False)
        try:
            for _attempt in range(tracker.max_failed_logins + 1):
                with self.assertRaises(frappe.AuthenticationError):
                    mobile.login_device(canonical.upper(), "salah-total", DEVICE_ID)
            # Kredensial benar tetap diblokir walaupun percobaan gagal memakai huruf beda.
            with self.assertRaises(frappe.AuthenticationError):
                mobile.login_device(canonical, PASSWORD, DEVICE_ID)
        finally:
            tracker.add_success_attempt()

    def test_failed_item_is_rolled_back_and_marked_rejected(self):
        import unittest.mock as mock

        from frappe.model.document import Document

        with mock.patch.object(Document, "add_comment", side_effect=RuntimeError("boom")):
            row = mobile.sync_batch([self._item("uuid-rollback-1")])["results"][0]
        self.assertEqual(row["status"], "rejected")
        self.assertIn("invalid_item", row["reasons"])
        self.assertFalse(frappe.db.exists("Tanaman", {"client_uuid": "uuid-rollback-1"}))
        self.assertIn("invalid_item", _mobile.rejected_reasons("uuid-rollback-1"))

    def test_zero_coordinate_capture_is_rejected_on_boundaryless_petak(self):
        frappe.db.set_value("Petak", self.petak_kosong.name, "boundary", None)
        row = mobile.sync_batch(
            [
                self._item(
                    "uuid-zero-input-1",
                    payload=self._payload(petak_id=self.petak_kosong.name, lat=0, lon=0),
                )
            ]
        )["results"][0]
        self.assertEqual(row["status"], "rejected")
        self.assertIn("invalid_coordinates", row["reasons"])
        self.assertFalse(frappe.db.exists("Tanaman", {"client_uuid": "uuid-zero-input-1"}))

    def test_malformed_boundary_degrades_bundle_without_raising(self):
        frappe.db.set_value("Blok", self.blok.name, "boundary", "{rusak")
        frappe.db.set_value("Petak", self.petak.name, "boundary", "{rusak")
        bundle = mobile.get_bundle()
        block = next(item for item in bundle["blocks"] if item["id"] == self.blok.name)
        petak = next(item for item in block["petaks"] if item["id"] == self.petak.name)
        self.assertEqual(block["boundary"], "")
        self.assertEqual(petak["boundary"], "")
        self.assertTrue(block.get("boundary_error"))
        self.assertTrue(petak.get("boundary_error"))

    def test_device_status_options_keep_blank_and_rejected(self):
        from hse_qita.patches.v1_0.add_mobile_fields import _device_status_options

        options = _device_status_options()
        self.assertTrue(options.startswith("\n"))
        self.assertIn("\nrejected", options)
