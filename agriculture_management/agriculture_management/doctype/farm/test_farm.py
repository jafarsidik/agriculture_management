# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

import frappe
from frappe.tests import UnitTestCase


class TestFarm(UnitTestCase):
	"""Schema/behavior tests for Farm.

	Uses UnitTestCase so we do not trigger the integration test-record dependency
	graph (which currently dead-ends on a missing 'Payment Gateway' doctype on
	this site). Ruling recorded in the SDD ledger.
	"""

	def test_farm_has_geometry_and_permit_fields(self):
		meta = frappe.get_meta("Farm")
		assert meta.has_field("boundary")
		assert meta.has_field("bbox")
		assert meta.get_field("perizinan").options == "Perizinan"
