# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

import frappe
from frappe.tests import UnitTestCase


class TestExportJob(UnitTestCase):
	"""Schema tests for Export Job."""

	def test_export_job_points_to_farm(self):
		meta = frappe.get_meta("Export Job")
		assert "sk_rehab_das" not in [f.fieldname for f in meta.fields]
		assert meta.has_field("farm")
		assert meta.get_field("farm").options == "Farm"
