# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	return get_columns(), get_data(filters), None, get_chart(filters)


def get_columns():
	return [
		{"label": _("Crop"), "fieldname": "crop", "fieldtype": "Link", "options": "Crop", "width": 150},
		{"label": _("Season"), "fieldname": "season", "fieldtype": "Link", "options": "Crop Season", "width": 150},
		{"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 150},
		{"label": _("Plot"), "fieldname": "farm_plot", "fieldtype": "Link", "options": "Farm Plot", "width": 150},
		{"label": _("Area (Ha)"), "fieldname": "area_planted", "fieldtype": "Float", "width": 90},
		{"label": _("Est. Yield"), "fieldname": "total_est_yield", "fieldtype": "Float", "width": 110},
		{"label": _("Actual Yield"), "fieldname": "total_net_weight", "fieldtype": "Float", "width": 110},
		{"label": _("Yield / Ha"), "fieldname": "yield_per_ha", "fieldtype": "Float", "width": 100},
		{"label": _("Unit"), "fieldname": "yield_unit", "fieldtype": "Data", "width": 70},
		{"label": _("Variance (%)"), "fieldname": "avg_variance", "fieldtype": "Float", "width": 100},
		{"label": _("Total Revenue"), "fieldname": "total_revenue", "fieldtype": "Currency", "width": 130},
		{"label": _("Revenue / Ha"), "fieldname": "revenue_per_ha", "fieldtype": "Currency", "width": 120},
		{"label": _("Harvest Count"), "fieldname": "harvest_count", "fieldtype": "Int", "width": 90},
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
	rows = frappe.db.sql(
		"""
		SELECT hr.crop, hr.season, hr.farm, hr.farm_plot,
		       MAX(hr.yield_unit) AS yield_unit,
		       MAX(pr.area_planted) AS area_planted,
		       SUM(hr.estimated_yield) AS total_est_yield,
		       SUM(hr.total_net_weight) AS total_net_weight,
		       AVG(hr.yield_variance) AS avg_variance,
		       SUM(hr.total_value) AS total_revenue,
		       COUNT(hr.name) AS harvest_count
		FROM `tabHarvest Record` hr
		LEFT JOIN `tabPlanting Record` pr ON hr.planting_record = pr.name
		WHERE """ + cond + """
		GROUP BY hr.crop, hr.season, hr.farm, hr.farm_plot
		ORDER BY hr.crop, hr.season
		""",
		params,
		as_dict=True,
	)
	for r in rows:
		area = r.area_planted or 1
		r.yield_per_ha = round((r.total_net_weight or 0) / area, 2)
		r.revenue_per_ha = round((r.total_revenue or 0) / area, 2)
		r.avg_variance = round(r.avg_variance or 0, 2)
	return rows


def get_chart(filters):
	cond, params = _conditions(filters)
	rows = frappe.db.sql(
		"""
		SELECT hr.crop,
		       SUM(hr.estimated_yield) AS est,
		       SUM(hr.total_net_weight) AS actual,
		       SUM(hr.total_value) AS revenue
		FROM `tabHarvest Record` hr
		WHERE """ + cond + """
		GROUP BY hr.crop ORDER BY hr.crop
		""",
		params,
		as_dict=True,
	)
	if not rows:
		return None
	return {
		"data": {
			"labels": [frappe.db.get_value("Crop", r.crop, "crop_name") or r.crop for r in rows],
			"datasets": [
				{"name": _("Est. Yield"), "values": [round(r.est or 0, 2) for r in rows], "chartType": "bar"},
				{"name": _("Actual Yield"), "values": [round(r.actual or 0, 2) for r in rows], "chartType": "bar"},
				{"name": _("Revenue (Juta)"), "values": [round((r.revenue or 0) / 1_000_000, 2) for r in rows], "chartType": "line"},
			],
		},
		"type": "axis-mixed",
		"colors": ["#5e64ff", "#28a745", "#ff6b35"],
		"height": 300,
	}