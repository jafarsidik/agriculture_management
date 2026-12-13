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
		{"label": _("Days"), "fieldname": "days", "fieldtype": "Int", "width": 70},
		{"label": _("Hours"), "fieldname": "hours", "fieldtype": "Float", "width": 90},
		{"label": _("Wages"), "fieldname": "wages", "fieldtype": "Currency", "width": 120},
		{"label": _("Overtime Hrs"), "fieldname": "overtime_hours", "fieldtype": "Float", "width": 110},
		{"label": _("Transport"), "fieldname": "transport", "fieldtype": "Currency", "width": 110},
		{"label": _("Meal"), "fieldname": "meal", "fieldtype": "Currency", "width": 100},
		{"label": _("Net Pay"), "fieldname": "net_pay", "fieldtype": "Currency", "width": 130},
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
		       COUNT(DISTINCT la.attendance_date) AS days,
		       SUM(la.hours_worked) AS hours,
		       SUM(la.total_wage) AS wages,
		       SUM(la.overtime_hours) AS overtime_hours,
		       SUM(la.transport_allowance) AS transport,
		       SUM(la.meal_allowance) AS meal,
		       SUM(la.net_pay) AS net_pay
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
		SELECT la.farm, SUM(la.net_pay) AS net_pay
		FROM `tabLabor Attendance` la
		WHERE """ + cond + """
		GROUP BY la.farm ORDER BY net_pay DESC
		""",
		params,
		as_dict=True,
	)
	if not rows:
		return None
	return {
		"data": {
			"labels": [frappe.db.get_value("Farm", r.farm, "farm_name") or r.farm for r in rows],
			"datasets": [{"name": _("Net Pay"), "values": [round(r.net_pay or 0, 2) for r in rows]}],
		},
		"type": "bar",
		"colors": ["#7c3aed"],
		"height": 300,
	}