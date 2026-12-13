# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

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
