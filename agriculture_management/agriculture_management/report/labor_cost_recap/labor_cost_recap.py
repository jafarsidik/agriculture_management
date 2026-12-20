# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	return get_columns(), get_data(filters), None, get_chart(filters)


def get_columns():
	return [
		{"label": _("Worker"), "fieldname": "worker", "fieldtype": "Link", "options": "Farm Worker", "width": 160},
		{"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 160},
		{"label": _("Days"), "fieldname": "days", "fieldtype": "Float", "width": 80},
		{"label": _("Wages"), "fieldname": "wages", "fieldtype": "Currency", "width": 130},
	]


def _conditions(filters):
	cond = []
	params = {}
	for key, col in (("farm", "la.farm"), ("worker", "la.worker")):
		if filters.get(key):
			cond.append(f"{col} = %({key})s")
			params[key] = filters[key]
	if filters.get("from_date"):
		cond.append("la.attendance_date >= %(from_date)s")
		params["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		cond.append("la.attendance_date <= %(to_date)s")
		params["to_date"] = filters["to_date"]
	cond.append("la.docstatus < 2" if filters.get("include_draft", 1) else "la.docstatus = 1")
	return (" AND ".join(cond)) if cond else "1=1", params


def get_data(filters):
	cond, params = _conditions(filters)
	return frappe.db.sql(
		"""
		SELECT la.worker, la.farm,
		       SUM(la.days_worked) AS days,
		       SUM(la.total_wage) AS wages
		FROM `tabLabor Attendance` la
		WHERE """ + cond + """
		GROUP BY la.worker, la.farm
		ORDER BY la.farm, la.worker
		""",
		params,
		as_dict=True,
	)


def get_chart(filters):
	cond, params = _conditions(filters)
	rows = frappe.db.sql(
		"""
		SELECT la.farm, SUM(la.total_wage) AS wages
		FROM `tabLabor Attendance` la
		WHERE """ + cond + """
		GROUP BY la.farm ORDER BY wages DESC
		""",
		params,
		as_dict=True,
	)
	if not rows:
		return None
	return {
		"data": {
			"labels": [frappe.db.get_value("Farm", row.farm, "farm_name") or row.farm for row in rows],
			"datasets": [{"name": _("Wages"), "values": [round(row.wages or 0, 2) for row in rows]}],
		},
		"type": "bar",
		"colors": ["#7c3aed"],
		"height": 300,
	}