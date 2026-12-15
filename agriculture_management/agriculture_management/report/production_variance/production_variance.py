# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = filters or {}
	data = get_data(filters)
	return get_columns(), data, None, get_chart(data)


def get_columns():
	return [
		{
			"label": _("Production Plan"),
			"fieldname": "production_plan",
			"fieldtype": "Link",
			"options": "Production Plan",
			"width": 150,
		},
		{"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 140},
		{
			"label": _("Plot"),
			"fieldname": "farm_plot",
			"fieldtype": "Link",
			"options": "Farm Plot",
			"width": 140,
		},
		{"label": _("Crop"), "fieldname": "crop", "fieldtype": "Link", "options": "Crop", "width": 130},
		{"label": _("Target Qty"), "fieldname": "target_qty", "fieldtype": "Float", "width": 110},
		{"label": _("Unit"), "fieldname": "unit", "fieldtype": "Data", "width": 70},
		{"label": _("Actual Qty"), "fieldname": "actual_qty", "fieldtype": "Float", "width": 110},
		{"label": _("Variance"), "fieldname": "variance_qty", "fieldtype": "Float", "width": 110},
		{"label": _("Achievement %"), "fieldname": "achievement", "fieldtype": "Float", "width": 110},
		{
			"label": _("Target Harvest"),
			"fieldname": "target_harvest_date",
			"fieldtype": "Date",
			"width": 120,
		},
	]


def _plan_conditions(filters):
	cond = ["pp.docstatus < 2"]
	params = {}
	for key, col in (
		("production_plan", "pp.name"),
		("farm", "pp.farm"),
		("season", "pp.season"),
		("status", "pp.status"),
		("crop", "ppi.crop"),
		("farm_plot", "ppi.farm_plot"),
	):
		if filters.get(key):
			cond.append(f"{col} = %({key})s")
			params[key] = filters[key]
	return " AND ".join(cond), params


def _harvest_join(filters):
	"""Conditions that tie each plan item to its harvest rows.

	Kept in the LEFT JOIN so a plot with no harvest still appears with an
	actual of zero, and so the date window never hides the plan row.
	"""
	cond = [
		"hr.farm_plot = ppi.farm_plot",
		"(IFNULL(ppi.crop, '') = '' OR hr.crop = ppi.crop)",
		"(IFNULL(ppi.planting_record, '') = '' OR hr.planting_record = ppi.planting_record)",
		"hr.docstatus < 2",
	]
	params = {}
	if filters.get("from_date"):
		cond.append("hr.harvest_date >= %(from_date)s")
		params["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		cond.append("hr.harvest_date <= %(to_date)s")
		params["to_date"] = filters["to_date"]
	return " AND ".join(cond), params


def get_data(filters):
	where, where_params = _plan_conditions(filters)
	join, join_params = _harvest_join(filters)
	params = {**where_params, **join_params}

	rows = frappe.db.sql(
		"""
		SELECT pp.name AS production_plan, pp.farm AS farm,
		       ppi.farm_plot AS farm_plot, ppi.crop AS crop,
		       ppi.target_qty AS target_qty, ppi.unit AS unit,
		       ppi.target_harvest_date AS target_harvest_date,
		       COALESCE(SUM(hr.total_net_weight), 0) AS actual_qty
		FROM `tabProduction Plan Item` ppi
		INNER JOIN `tabProduction Plan` pp ON ppi.parent = pp.name
		LEFT JOIN `tabHarvest Record` hr ON """ + join + """
		WHERE """ + where + """
		GROUP BY ppi.name
		ORDER BY pp.name, ppi.idx
		""",
		params,
		as_dict=True,
	)

	for r in rows:
		target = flt(r.target_qty)
		actual = flt(r.actual_qty)
		r.target_qty = round(target, 3)
		r.actual_qty = round(actual, 3)
		r.variance_qty = round(actual - target, 3)
		r.achievement = round(actual / target * 100, 2) if target else None
	return rows


def get_chart(data):
	if not data:
		return None

	by_plan = {}
	for r in data:
		bucket = by_plan.setdefault(r.production_plan, {"target": 0.0, "actual": 0.0})
		bucket["target"] += flt(r.target_qty)
		bucket["actual"] += flt(r.actual_qty)

	labels = list(by_plan)
	return {
		"data": {
			"labels": labels,
			"datasets": [
				{"name": _("Target"), "values": [round(by_plan[k]["target"], 2) for k in labels], "chartType": "bar"},
				{"name": _("Actual"), "values": [round(by_plan[k]["actual"], 2) for k in labels], "chartType": "bar"},
			],
		},
		"type": "bar",
		"colors": ["#5e64ff", "#28a745"],
		"height": 300,
	}