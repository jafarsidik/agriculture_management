# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

import frappe
from frappe.tests import UnitTestCase


class TestCrop(UnitTestCase):
	"""Schema tests for Crop."""

	def test_crop_has_kategori_field(self):
		meta = frappe.get_meta("Crop")
		assert meta.has_field("kategori")
		assert "Kayu Keras" in (meta.get_field("kategori").options or "")
