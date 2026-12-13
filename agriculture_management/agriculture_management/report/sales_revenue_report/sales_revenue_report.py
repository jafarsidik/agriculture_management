# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	return get_columns(), get_data(filters), None, get_chart(filters)


def get_columns():
	return [
		{"label": _("Sales Order"), "fieldname": "sales_order", "fieldtype": "Link", "options": "Farm Sales Order", "width": 140},
		{"label": _("Customer"), "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 150},
		{"label": _("Order Date"), "fieldname": "order_date", "fieldtype": "Date", "width": 100},
		{"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 140},
		{"label": _("Season"), "fieldname": "season", "fieldtype": "Link", "options": "Crop Season", "width": 140},
		{"label": _("Crop"), "fieldname": "crop", "fieldtype": "Link", "options": "Crop", "width": 120},
		{"label": _("Grade"), "fieldname": "grade", "fieldtype": "Link", "options": "Harvest Grade", "width": 100},
		{"label": _("Qty"), "fieldname": "quantity", "fieldtype": "Float", "width": 90},
		{"label": _("Unit"), "fieldname": "unit", "fieldtype": "Data", "width": 70},
		{"label": _("Unit Price"), "fieldname": "unit_price", "fieldtype": "Currency", "width": 110},
		{"label": _("Total"), "fieldname": "total", "fieldtype": "Currency", "width": 130},
		{"label": _("Payment"), "fieldname": "payment_status", "fieldtype": "Data", "width": 100},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
	]


def _conditions(filters):
	cond = []
	params = {}
	if filters.get("farm"):
		cond.append("so.farm = %(farm)s")
		params["farm"] = filters["farm"]
	if filters.get("season"):
		cond.append("so.season = %(season)s")
		params["season"] = filters["season"]
	if filters.get("crop"):
		cond.append("sl.crop = %(crop)s")
		params["crop"] = filters["crop"]
	if filters.get("customer"):
		cond.append("so.customer = %(customer)s")
		params["customer"] = filters["customer"]
	if filters.get("from_date"):
		cond.append("so.order_date >= %(from_date)s")
		params["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		cond.append("so.order_date <= %(to_date)s")
		params["to_date"] = filters["to_date"]
	if filters.get("payment_status"):
		cond.append("so.payment_status = %(payment_status)s")
		params["payment_status"] = filters["payment_status"]
	cond.append("so.docstatus < 2" if filters.get("include_draft", 1) else "so.docstatus = 1")
	return (" AND ".join(cond)) if cond else "1=1", params


def get_data(filters):
	cond, params = _conditions(filters)
	return frappe.db.sql(
		"""
		SELECT so.name AS sales_order, so.customer, so.order_date, so.farm, so.season,
		       so.payment_status, so.status,
		       sl.crop, sl.grade, sl.quantity, sl.unit, sl.unit_price, sl.total
		FROM `tabFarm Sales Order` so
		JOIN `tabFarm Sales Line` sl ON sl.parent = so.name
		WHERE """ + cond + """
		ORDER BY so.order_date DESC, so.name
		""",
		params,
		as_dict=True,
	)


def get_chart(filters):
	cond, params = _conditions(filters)
	rows = frappe.db.sql(
		"""
		SELECT sl.crop AS crop, SUM(sl.total) AS revenue
		FROM `tabFarm Sales Order` so
		JOIN `tabFarm Sales Line` sl ON sl.parent = so.name
		WHERE """ + cond + """
		GROUP BY sl.crop
		ORDER BY revenue DESC
		""",
		params,
		as_dict=True,
	)
	if not rows:
		return None
	return {
		"data": {
			"labels": [frappe.db.get_value("Crop", r.crop, "crop_name") or r.crop for r in rows],
			"datasets": [{"name": _("Revenue"), "values": [round((r.revenue or 0) / 1_000_000, 2) for r in rows]}],
		},
		"type": "bar",
		"colors": ["#2E7D32"],
		"height": 300,
	}