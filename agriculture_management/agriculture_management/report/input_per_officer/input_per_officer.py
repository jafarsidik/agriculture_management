# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _

DOCTYPES = [
	"Plant Geotag",
	"Farm Activity",
	"Harvest Record",
	"Crop Observation",
	"Soil Test",
	"Plant Health Assessment",
	"Irrigation Log",
	"Pest and Disease Log",
	"Farm Expense",
	"Post Harvest Batch",
	"Harvest Quality Inspection",
	"Packaging Record",
	"Storage Movement",
	"Planting Record",
]


def execute(filters=None):
	filters = filters or {}
	return get_columns(), get_data(filters), None, None


def get_columns():
	return [
		{"label": _("Officer"), "fieldname": "officer", "fieldtype": "Link", "options": "User", "width": 220},
		{"label": _("Doctype"), "fieldname": "doctype", "fieldtype": "Data", "width": 210},
		{"label": _("Jumlah"), "fieldname": "total", "fieldtype": "Int", "width": 90},
	]


def get_data(filters):
	params = {}
	cond = ""
	if filters.get("officer"):
		cond += " AND IFNULL(NULLIF(assigned_officer, ''), owner) = %(officer)s"
		params["officer"] = filters["officer"]
	if filters.get("from_date"):
		cond += " AND creation >= %(from_date)s"
		params["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		cond += " AND creation <= %(to_date)s"
		params["to_date"] = filters["to_date"]

	doctypes = [filters["doctype"]] if filters.get("doctype") else DOCTYPES
	parts = []
	for doctype in doctypes:
		parts.append(
			"SELECT IFNULL(NULLIF(assigned_officer, ''), owner) AS officer, "
			f"'{doctype}' AS doctype, COUNT(*) AS total "
			f"FROM `tab{doctype}` WHERE 1=1 {cond} GROUP BY officer"
		)

	return frappe.db.sql(" UNION ALL ".join(parts) + " ORDER BY officer, doctype", params, as_dict=True)
