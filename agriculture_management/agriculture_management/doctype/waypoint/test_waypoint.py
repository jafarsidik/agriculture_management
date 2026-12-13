# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

import frappe
from frappe.tests import UnitTestCase

KEPT_DOCTYPES = [
	"Waypoint",
	"Device",
	"Surveyor",
	"Penugasan",
	"Sesi Surveyor",
	"Titik Track",
	"Share WebGIS",
	"Export Job",
	"Foto Tanaman",
]


class TestWaypoint(UnitTestCase):
	def test_kept_doctypes_live_in_agriculture_module(self):
		for dt in KEPT_DOCTYPES:
			assert frappe.db.get_value("DocType", dt, "module") == "Agriculture Management", dt
