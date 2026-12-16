# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Custom Field AG pada Employee (idempoten)."""

import frappe

FIELDS = [
	{"dt": "Employee", "fieldname": "ag_region", "label": "AG Region",
	 "fieldtype": "Data", "insert_after": "branch", "in_standard_filter": 1},
	{"dt": "Employee", "fieldname": "ag_field_officer", "label": "AG Field Officer",
	 "fieldtype": "Check", "insert_after": "ag_region"},
]


def execute():
	if not frappe.db.exists("DocType", "Employee"):
		return
	for field in FIELDS:
		if frappe.db.exists("Custom Field", {"dt": field["dt"], "fieldname": field["fieldname"]}):
			continue
		frappe.get_doc({"doctype": "Custom Field", **field}).insert(ignore_permissions=True)
	frappe.clear_cache()
