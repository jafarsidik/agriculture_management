# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	rows = get_data(filters)
	return get_columns(), rows, None, get_chart(rows)


def get_columns():
	return [
		{"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 170},
		{"label": _("Input Item"), "fieldname": "input_item", "fieldtype": "Link", "options": "Farm Input", "width": 180},
		{"label": _("Current Stock"), "fieldname": "current_stock", "fieldtype": "Float", "width": 120},
		{"label": _("Unit"), "fieldname": "unit", "fieldtype": "Data", "width": 80},
		{"label": _("Min Stock"), "fieldname": "min_stock", "fieldtype": "Float", "width": 100},
		{"label": _("Status"), "fieldname": "stock_status", "fieldtype": "Data", "width": 110},
	]


def get_data(filters):
	cond = {}
	if filters.get("farm"):
		cond["farm"] = filters["farm"]
	if filters.get("stock_status"):
		cond["stock_status"] = filters["stock_status"]
	return frappe.get_all(
		"Input Stock Balance",
		filters=cond,
		fields=["farm", "input_item", "current_stock", "unit", "min_stock", "stock_status"],
		order_by="farm asc, input_item asc",
	)


def get_chart(rows):
	if not rows:
		return None
	labels = [frappe.db.get_value("Farm Input", r.input_item, "input_name") or r.input_item for r in rows]
	return {
		"data": {"labels": labels, "datasets": [{"name": _("Stock"), "values": [r.current_stock or 0 for r in rows]}]},
		"type": "bar",
		"colors": ["#0284c7"],
		"height": 300,
	}