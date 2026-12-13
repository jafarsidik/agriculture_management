# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

import frappe
from frappe.tests import UnitTestCase


class TestPerizinan(UnitTestCase):
	"""Tests for the Perizinan (legal permit) doctype."""

	def test_create_perizinan_ipkkh(self):
		if frappe.db.exists("Perizinan", "IPPKH-001"):
			frappe.delete_doc("Perizinan", "IPPKH-001", force=True)
		doc = frappe.get_doc(
			{
				"doctype": "Perizinan",
				"nomor_sk": "IPPKH-001",
				"jenis": "IPPKH",
				"entitas": "PT Contoh",
			}
		).insert()
		try:
			assert doc.name == "IPPKH-001"
			assert frappe.get_meta("Perizinan").get_field("jenis").options
		finally:
			doc.delete()
