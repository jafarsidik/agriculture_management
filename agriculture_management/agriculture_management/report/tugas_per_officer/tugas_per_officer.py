# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	return get_columns(), get_data(filters), None, None


def get_columns():
	return [
		{"label": _("Officer"), "fieldname": "officer", "fieldtype": "Link", "options": "User", "width": 220},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 120},
		{"label": _("Jumlah"), "fieldname": "total", "fieldtype": "Int", "width": 90},
		{"label": _("Rencana Terawal"), "fieldname": "first_date", "fieldtype": "Date", "width": 130},
		{"label": _("Rencana Terakhir"), "fieldname": "last_date", "fieldtype": "Date", "width": 130},
		{"label": _("Terlambat"), "fieldname": "overdue", "fieldtype": "Int", "width": 90},
	]


def get_data(filters):
	cond = ["1=1"]
	params = {}
	if filters.get("officer"):
		cond.append("assigned_to = %(officer)s")
		params["officer"] = filters["officer"]
	if filters.get("status"):
		cond.append("status = %(status)s")
		params["status"] = filters["status"]
	if filters.get("from_date"):
		cond.append("planned_date >= %(from_date)s")
		params["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		cond.append("planned_date <= %(to_date)s")
		params["to_date"] = filters["to_date"]

	return frappe.db.sql(
		"""
		SELECT IFNULL(assigned_to, '(Belum ditugaskan)') AS officer, status,
		       COUNT(*) AS total,
		       MIN(planned_date) AS first_date, MAX(planned_date) AS last_date,
		       SUM(CASE WHEN status = 'Rencana' AND planned_date < CURDATE() THEN 1 ELSE 0 END) AS overdue
		FROM `tabRencana Kegiatan`
		WHERE """ + " AND ".join(cond) + """
		GROUP BY officer, status
		ORDER BY officer, status
		""",
		params,
		as_dict=True,
	)
