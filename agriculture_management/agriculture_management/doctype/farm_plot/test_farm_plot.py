# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

import frappe
from frappe.tests import UnitTestCase


class TestFarmPlot(UnitTestCase):
	"""Schema tests for Farm Plot geometry fields."""

	def test_farm_plot_has_geometry_fields(self):
		meta = frappe.get_meta("Farm Plot")
		assert meta.has_field("boundary")
		assert meta.has_field("bbox")
