# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

import os

import frappe
from frappe.tests import UnitTestCase

REMOVED_DOCTYPES = [
	"SK IPPKH",
	"SK Rehab DAS",
	"Blok",
	"Petak",
	"Jenis Tanaman",
	"Kegiatan",
	"Rencana Progres",
	"Ticketing",
]


class TestConsolidation(UnitTestCase):
	def test_removed_doctypes_gone(self):
		for dt in REMOVED_DOCTYPES:
			assert not frappe.db.exists("DocType", dt), dt

	def test_oauth_client_fixture_exists(self):
		assert frappe.db.exists("OAuth Client", {"app_name": "Geotag DAS Mobile"})

	def test_modules_txt_has_no_rehab_das(self):
		path = os.path.join(
			frappe.get_app_path("agriculture_management"), "modules.txt"
		)
		with open(path, encoding="utf-8") as handle:
			text = handle.read()
		assert "Rehab DAS" not in text