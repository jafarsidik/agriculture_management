# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	return get_columns(), get_data(filters), None, get_chart(filters)


def get_columns():
	return [
		{"label": _("Date"), "fieldname": "expense_date", "fieldtype": "Date", "width": 100},
		{"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 160},
		{"label": _("Season"), "fieldname": "season", "fieldtype": "Link", "options": "Crop Season", "width": 160},
		{"label": _("Category"), "fieldname": "expense_category", "fieldtype": "Data", "width": 130},
		{"label": _("Description"), "fieldname": "description", "fieldtype": "Data", "width": 200},
		{"label": _("Amount"), "fieldname": "amount", "fieldtype": "Currency", "width": 120},
		{"label": _("Tax"), "fieldname": "tax", "fieldtype": "Currency", "width": 100},
		{"label": _("Grand Total"), "fieldname": "grand_total", "fieldtype": "Currency", "width": 130},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
	]


def _conditions(filters):
	cond = []
	params = {}
	for key, col in (("farm", "fe.farm"), ("season", "fe.season"), ("expense_category", "fe.expense_category")):
		if filters.get(key):
			cond.append(f"{col} = %({key})s")
			params[key] = filters[key]
	if filters.get("from_date"):
		cond.append("fe.expense_date >= %(from_date)s")
		params["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		cond.append("fe.expense_date <= %(to_date)s")
		params["to_date"] = filters["to_date"]
	cond.append("fe.docstatus < 2" if filters.get("include_draft", 1) else "fe.docstatus = 1")
	return (" AND ".join(cond)) if cond else "1=1", params


def get_data(filters):
	cond, params = _conditions(filters)
	return frappe.db.sql(
		"""
		SELECT fe.expense_date, fe.farm, fe.season, fe.expense_category,
		       fe.description, fe.amount, fe.tax, fe.grand_total, fe.status
		FROM `tabFarm Expense` fe
		WHERE """ + cond + """
		ORDER BY fe.expense_date DESC, fe.name
		""",
		params,
		as_dict=True,
	)


def get_chart(filters):
	cond, params = _conditions(filters)
	rows = frappe.db.sql(
		"""
		SELECT fe.expense_category, SUM(fe.grand_total) AS total
		FROM `tabFarm Expense` fe
		WHERE """ + cond + """
		GROUP BY fe.expense_category ORDER BY total DESC
		""",
		params,
		as_dict=True,
	)
	if not rows:
		return None
	return {
		"data": {
			"labels": [r.expense_category for r in rows],
			"datasets": [{"name": _("Total"), "values": [round(r.total or 0, 2) for r in rows]}],
		},
		"type": "bar",
		"colors": ["#f59e0b"],
		"height": 300,
	}