# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"label": _("Harvest ID"), "fieldname": "name", "fieldtype": "Link", "options": "Harvest Record", "width": 140},
		{"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 150},
		{"label": _("Plot"), "fieldname": "farm_plot", "fieldtype": "Link", "options": "Farm Plot", "width": 150},
		{"label": _("Crop"), "fieldname": "crop", "fieldtype": "Link", "options": "Crop", "width": 130},
		{"label": _("Season"), "fieldname": "season", "fieldtype": "Link", "options": "Crop Season", "width": 150},
		{"label": _("Planting Date"), "fieldname": "planting_date", "fieldtype": "Date", "width": 110},
		{"label": _("Harvest Date"), "fieldname": "harvest_date", "fieldtype": "Date", "width": 110},
		{"label": _("Est. Yield"), "fieldname": "estimated_yield", "fieldtype": "Float", "width": 100},
		{"label": _("Actual Yield"), "fieldname": "total_net_weight", "fieldtype": "Float", "width": 110},
		{"label": _("Variance (%)"), "fieldname": "yield_variance", "fieldtype": "Float", "width": 100},
		{"label": _("Unit"), "fieldname": "yield_unit", "fieldtype": "Data", "width": 70},
		{"label": _("Grade"), "fieldname": "grade", "fieldtype": "Link", "options": "Harvest Grade", "width": 100},
		{"label": _("Grade Net Wt"), "fieldname": "grade_net_weight", "fieldtype": "Float", "width": 110},
		{"label": _("Market Price"), "fieldname": "market_price", "fieldtype": "Currency", "width": 110},
		{"label": _("Line Value"), "fieldname": "line_total_value", "fieldtype": "Currency", "width": 120},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 90},
	]


def _conditions(filters):
	cond = []
	params = {}
	for key, col in (
		("farm", "hr.farm"),
		("season", "hr.season"),
		("crop", "hr.crop"),
		("farm_plot", "hr.farm_plot"),
		("status", "hr.status"),
	):
		if filters.get(key):
			cond.append(f"{col} = %({key})s")
			params[key] = filters[key]
	if filters.get("from_date"):
		cond.append("hr.harvest_date >= %(from_date)s")
		params["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		cond.append("hr.harvest_date <= %(to_date)s")
		params["to_date"] = filters["to_date"]
	cond.append("hr.docstatus < 2" if filters.get("include_draft", 1) else "hr.docstatus = 1")
	return (" AND ".join(cond)) if cond else "1=1", params


def get_data(filters):
	cond, params = _conditions(filters)
	return frappe.db.sql(
		"""
		SELECT hr.name, hr.farm, hr.farm_plot, hr.crop, hr.season,
		       pr.planting_date, hr.harvest_date, hr.estimated_yield,
		       hr.total_net_weight, hr.yield_variance, hr.yield_unit, hr.status,
		       hl.grade, hl.net_weight AS grade_net_weight,
		       hl.market_price, hl.total_value AS line_total_value
		FROM `tabHarvest Record` hr
		LEFT JOIN `tabPlanting Record` pr ON hr.planting_record = pr.name
		LEFT JOIN `tabHarvest Line` hl
		       ON hl.parent = hr.name AND hl.parenttype = 'Harvest Record'
		WHERE """ + cond + """
		ORDER BY hr.harvest_date DESC, hr.name, hl.grade
		""",
		params,
		as_dict=True,
	)