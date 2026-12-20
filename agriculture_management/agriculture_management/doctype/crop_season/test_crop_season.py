# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

import frappe
from frappe.tests import UnitTestCase


class TestCropSeason(UnitTestCase):
	"""Crop Season form harus ringkas; progres dihitung di laporan."""

	def test_crop_season_has_essential_fields(self):
		meta = frappe.get_meta("Crop Season")
		for fieldname in ("season_name", "season_code", "farm", "season_type",
		                  "start_date", "end_date", "year", "status",
		                  "budget", "target_plants"):
			assert meta.has_field(fieldname), fieldname

	def test_crop_season_derived_fields_are_not_stored(self):
		meta = frappe.get_meta("Crop Season")
		for fieldname in ("total_revenue", "total_cost", "gross_profit",
		                  "realized_plants", "progress_percent"):
			assert not meta.has_field(fieldname), fieldname