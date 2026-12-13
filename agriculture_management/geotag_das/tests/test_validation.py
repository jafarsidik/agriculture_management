"""Tes validasi spasial server-side untuk DocType Rehab DAS."""

import json
import unittest

import frappe
from frappe.tests.utils import FrappeTestCase

VALID_RING = [
    [114.0, -3.0],
    [114.1, -3.0],
    [114.1, -2.9],
    [114.0, -2.9],
    [114.0, -3.0],
]


class TestSpatialValidation(FrappeTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        frappe.set_user("Administrator")
        cls.sk = frappe.get_doc(
            {
                "doctype": "SK Rehab DAS",
                "nomor_sk": "SK-TEST-VALIDASI",
                "nama_das": "DAS Validasi",
            }
        ).insert()

    def test_waypoint_rejects_out_of_range_coordinates(self):
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                {
                    "doctype": "Waypoint",
                    "kode": "WP-BAD-LNG",
                    "nama": "Bad",
                    "tipe": "Patok",
                    "longitude": 200,
                    "latitude": -2,
                }
            ).insert()

    def test_waypoint_rejects_half_filled_coordinates(self):
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                {
                    "doctype": "Waypoint",
                    "kode": "WP-HALF",
                    "nama": "Half",
                    "tipe": "Patok",
                    "longitude": 114,
                    "latitude": 0,
                }
            ).insert()

    def test_waypoint_accepts_valid_coordinates(self):
        doc = frappe.get_doc(
            {
                "doctype": "Waypoint",
                "kode": "WP-OK",
                "nama": "OK",
                "tipe": "Patok",
                "longitude": 114.05,
                "latitude": -2.95,
            }
        ).insert()
        self.assertEqual(doc.longitude, 114.05)

    def test_blok_rejects_open_ring(self):
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                {
                    "doctype": "Blok",
                    "kode": "BLK-OPEN",
                    "sk_rehab_das": self.sk.name,
                    "boundary": json.dumps(
                        {
                            "type": "Polygon",
                            "coordinates": [VALID_RING[:-1]],
                        }
                    ),
                }
            ).insert()

    def test_blok_rejects_non_polygon_geometry(self):
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                {
                    "doctype": "Blok",
                    "kode": "BLK-POINT",
                    "sk_rehab_das": self.sk.name,
                    "boundary": json.dumps({"type": "Point", "coordinates": [114, -3]}),
                }
            ).insert()

    def test_blok_computes_bbox_from_geometry(self):
        doc = frappe.get_doc(
            {
                "doctype": "Blok",
                "kode": "BLK-BBOX",
                "sk_rehab_das": self.sk.name,
                "boundary": json.dumps({"type": "Polygon", "coordinates": [VALID_RING]}),
            }
        ).insert()
        self.assertEqual(json.loads(doc.bbox), [114.0, -3.0, 114.1, -2.9])


if __name__ == "__main__":
    unittest.main()