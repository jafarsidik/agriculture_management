# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	return get_columns(), get_data(filters), None, get_chart(filters)


def get_columns():
	return [
		{"label": _("Activity"), "fieldname": "name", "fieldtype": "Link", "options": "Farm Activity", "width": 130},
		{"label": _("Date"), "fieldname": "activity_date", "fieldtype": "Date", "width": 100},
		{"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 150},
		{"label": _("Plot"), "fieldname": "farm_plot", "fieldtype": "Link", "options": "Farm Plot", "width": 140},
		{"label": _("Type"), "fieldname": "activity_type", "fieldtype": "Link", "options": "Farm Activity Type", "width": 150},
		{"label": _("Duration (h)"), "fieldname": "duration_hours", "fieldtype": "Float", "width": 100},
		{"label": _("Labor Cost"), "fieldname": "total_labor_cost", "fieldtype": "Currency", "width": 120},
		{"label": _("Input Cost"), "fieldname": "total_input_cost", "fieldtype": "Currency", "width": 120},
		{"label": _("Equip Cost"), "fieldname": "total_equip_cost", "fieldtype": "Currency", "width": 110},
		{"label": _("Total Cost"), "fieldname": "total_cost", "fieldtype": "Currency", "width": 130},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
	]


def _conditions(filters):
	cond = []
	params = {}
	for key, col in (("farm", "fa.farm"), ("farm_plot", "fa.farm_plot"), ("activity_type", "fa.activity_type")):
		if filters.get(key):
			cond.append(f"{col} = %({key})s")
			params[key] = filters[key]
	if filters.get("from_date"):
		cond.append("fa.activity_date >= %(from_date)s")
		params["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		cond.append("fa.activity_date <= %(to_date)s")
		params["to_date"] = filters["to_date"]
	cond.append("fa.docstatus < 2" if filters.get("include_draft", 1) else "fa.docstatus = 1")
	return (" AND ".join(cond)) if cond else "1=1", params


def get_data(filters):
	cond, params = _conditions(filters)
	return frappe.db.sql(
		"""
		SELECT fa.name, fa.activity_date, fa.farm, fa.farm_plot, fa.activity_type,
		       fa.duration_hours, fa.total_labor_cost, fa.total_input_cost,
		       fa.total_equip_cost, fa.total_cost, fa.status
		FROM `tabFarm Activity` fa
		WHERE """ + cond + """
		ORDER BY fa.activity_date DESC, fa.name
		""",
		params,
		as_dict=True,
	)


def get_chart(filters):
	cond, params = _conditions(filters)
	rows = frappe.db.sql(
		"""
		SELECT fa.activity_type, SUM(fa.total_cost) AS total_cost
		FROM `tabFarm Activity` fa
		WHERE """ + cond + """
		GROUP BY fa.activity_type ORDER BY total_cost DESC
		""",
		params,
		as_dict=True,
	)
	if not rows:
		return None
	return {
		"data": {
			"labels": [frappe.db.get_value("Farm Activity Type", r.activity_type, "activity_name") or r.activity_type for r in rows],
			"datasets": [{"name": _("Total Cost"), "values": [round(r.total_cost or 0, 2) for r in rows]}],
		},
		"type": "bar",
		"colors": ["#0ea5e9"],
		"height": 300,
	}