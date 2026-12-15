# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import cstr, flt


def execute(filters=None):
	filters = filters or {}
	data = get_data(filters)
	return get_columns(), data, None, get_chart(filters)


def get_columns():
	return [
		{"label": _("Trace Code"), "fieldname": "trace_code", "fieldtype": "Data", "width": 180},
		{
			"label": _("Batch"),
			"fieldname": "post_harvest_batch",
			"fieldtype": "Link",
			"options": "Post Harvest Batch",
			"width": 140,
		},
		{
			"label": _("Harvest"),
			"fieldname": "harvest_record",
			"fieldtype": "Link",
			"options": "Harvest Record",
			"width": 130,
		},
		{"label": _("Harvest Date"), "fieldname": "harvest_date", "fieldtype": "Date", "width": 110},
		{"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 130},
		{
			"label": _("Plot"),
			"fieldname": "farm_plot",
			"fieldtype": "Link",
			"options": "Farm Plot",
			"width": 130,
		},
		{"label": _("Crop"), "fieldname": "crop", "fieldtype": "Link", "options": "Crop", "width": 120},
		{"label": _("Qty"), "fieldname": "quantity", "fieldtype": "Float", "width": 90},
		{"label": _("Unit"), "fieldname": "unit", "fieldtype": "Data", "width": 70},
		{
			"label": _("Grade"),
			"fieldname": "grade",
			"fieldtype": "Link",
			"options": "Harvest Grade",
			"width": 110,
		},
		{
			"label": _("Storage"),
			"fieldname": "storage_location",
			"fieldtype": "Link",
			"options": "Storage Location",
			"width": 140,
		},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
		{"label": _("Quality"), "fieldname": "quality_result", "fieldtype": "Data", "width": 90},
		{"label": _("Packages"), "fieldname": "packaging_units", "fieldtype": "Int", "width": 90},
		{"label": _("Packed Qty"), "fieldname": "packaging_qty", "fieldtype": "Float", "width": 100},
	]


def _conditions(filters):
	cond = ["b.docstatus < 2"]
	params = {}
	for key, col in (
		("post_harvest_batch", "b.name"),
		("farm", "b.farm"),
		("crop", "b.crop"),
		("status", "b.status"),
	):
		if filters.get(key):
			cond.append(f"{col} = %({key})s")
			params[key] = filters[key]
	if filters.get("trace_code"):
		cond.append("b.trace_code LIKE %(trace_code)s")
		params["trace_code"] = f"%{cstr(filters['trace_code']).strip()}%"
	if filters.get("from_date"):
		cond.append("b.harvest_date >= %(from_date)s")
		params["from_date"] = filters["from_date"]
	if filters.get("to_date"):
		cond.append("b.harvest_date <= %(to_date)s")
		params["to_date"] = filters["to_date"]
	return " AND ".join(cond), params


def get_data(filters):
	cond, params = _conditions(filters)
	rows = frappe.db.sql(
		"""
		SELECT b.name AS post_harvest_batch, b.trace_code, b.harvest_record,
		       b.harvest_date, b.farm, b.farm_plot, b.crop, b.quantity, b.unit,
		       b.grade, b.storage_location, b.status,
		       (SELECT hqi.result
		          FROM `tabHarvest Quality Inspection` hqi
		         WHERE hqi.post_harvest_batch = b.name
		         ORDER BY hqi.inspection_date DESC, hqi.creation DESC
		         LIMIT 1) AS quality_result,
		       COALESCE(pkg.units, 0) AS packaging_units,
		       COALESCE(pkg.qty, 0) AS packaging_qty
		FROM `tabPost Harvest Batch` b
		LEFT JOIN (
		    SELECT pr.post_harvest_batch,
		           SUM(pi.units) AS units,
		           SUM(pi.total_qty) AS qty
		      FROM `tabPackaging Record` pr
		      INNER JOIN `tabPackaging Item` pi ON pi.parent = pr.name
		     WHERE pr.docstatus < 2 AND pr.status != 'Cancelled'
		     GROUP BY pr.post_harvest_batch
		) pkg ON pkg.post_harvest_batch = b.name
		WHERE """ + cond + """
		ORDER BY b.harvest_date DESC, b.name DESC
		""",
		params,
		as_dict=True,
	)
	for r in rows:
		r.quantity = round(flt(r.quantity), 3)
		r.packaging_units = int(r.packaging_units or 0)
		r.packaging_qty = round(flt(r.packaging_qty), 3)
	return rows


def get_chart(filters):
	cond, params = _conditions(filters)
	rows = frappe.db.sql(
		"""
		SELECT b.crop, SUM(b.quantity) AS qty
		FROM `tabPost Harvest Batch` b
		WHERE """ + cond + """
		GROUP BY b.crop
		ORDER BY b.crop
		""",
		params,
		as_dict=True,
	)
	if not rows:
		return None
	return {
		"data": {
			"labels": [
				frappe.db.get_value("Crop", r.crop, "crop_name") or r.crop or _("Unassigned")
				for r in rows
			],
			"datasets": [
				{
					"name": _("Batch Qty"),
					"values": [round(flt(r.qty), 2) for r in rows],
					"chartType": "bar",
				}
			],
		},
		"type": "bar",
		"colors": ["#16a34a"],
		"height": 300,
	}