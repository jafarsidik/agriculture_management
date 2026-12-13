# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

import frappe
from frappe.tests import UnitTestCase


class TestCropSeason(UnitTestCase):
	"""Schema tests for Crop Season progress fields."""

	def test_crop_season_has_progress_fields(self):
		meta = frappe.get_meta("Crop Season")
		assert meta.has_field("target_plants")
		assert meta.has_field("realized_plants")
		assert meta.has_field("progress_percent")
