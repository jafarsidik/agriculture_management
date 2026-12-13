# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

import frappe
from frappe.tests import UnitTestCase


def _cleanup(client_uuid):
	for name in frappe.get_all(
		"Plant Geotag", filters={"client_uuid": client_uuid}, pluck="name"
	):
		frappe.delete_doc("Plant Geotag", name, force=True)


class TestPlantGeotag(UnitTestCase):
	"""Tests for the Plant Geotag doctype."""

	def test_unique_client_uuid(self):
		_cleanup("dup-uuid-1")
		frappe.get_doc(
			{"doctype": "Plant Geotag", "kode": "PG-TEST-1", "client_uuid": "dup-uuid-1"}
		).insert(ignore_mandatory=True, ignore_links=True)
		try:
			with self.assertRaises(frappe.UniqueValidationError):
				frappe.get_doc(
					{
						"doctype": "Plant Geotag",
						"kode": "PG-TEST-2",
						"client_uuid": "dup-uuid-1",
					}
				).insert(ignore_mandatory=True, ignore_links=True)
		finally:
			_cleanup("dup-uuid-1")

	def test_foto_tanaman_has_sha256(self):
		assert frappe.get_meta("Foto Tanaman").has_field("sha256")
