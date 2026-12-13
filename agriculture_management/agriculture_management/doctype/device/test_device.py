# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

import frappe
from frappe.tests import UnitTestCase


class TestDevice(UnitTestCase):
	"""Schema tests for Device."""

	def test_device_has_reason(self):
		assert frappe.get_meta("Device").has_field("reason")
