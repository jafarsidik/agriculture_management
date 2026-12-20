# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

"""Progres musim dihitung dari Plant Geotag — tidak disimpan di Crop Season."""

import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	cond = {}
	if filters.get("farm"):
		cond["farm"] = filters["farm"]
	if filters.get("status"):
		cond["status"] = filters["status"]

	rows = frappe.get_all(
		"Crop Season",
		filters=cond,
		fields=["name", "season_name", "farm", "year", "start_date", "end_date", "status",
		        "target_plants", "budget"],
		order_by="start_date desc",
	)
	for row in rows:
		row["realized_plants"] = _realized_plants(row)
		target = row.get("target_plants") or 0
		row["progress_percent"] = (
			round((row["realized_plants"] / target) * 100, 2) if target else 0
		)
	return get_columns(), rows, None, get_chart(rows)


def _realized_plants(season):
	return frappe.db.sql(
		"""
		SELECT COUNT(*)
		FROM `tabPlant Geotag` pg
		INNER JOIN `tabFarm Plot` fp ON fp.name = pg.farm_plot
		WHERE fp.farm = %(farm)s
		  AND (
			pg.waktu_tanam IS NULL
			OR DATE(pg.waktu_tanam) BETWEEN %(start_date)s AND %(end_date)s
		  )
		  AND IFNULL(pg.status_validasi, '') != 'Ditolak'
		""",
		{
			"farm": season.get("farm"),
			"start_date": season.get("start_date") or "1900-01-01",
			"end_date": season.get("end_date") or "9999-12-31",
		},
	)[0][0] or 0


def get_columns():
	return [
		{"label": _("Season"), "fieldname": "season_name", "fieldtype": "Data", "width": 180},
		{"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 150},
		{"label": _("Year"), "fieldname": "year", "fieldtype": "Int", "width": 70},
		{"label": _("Start"), "fieldname": "start_date", "fieldtype": "Date", "width": 100},
		{"label": _("End"), "fieldname": "end_date", "fieldtype": "Date", "width": 100},
		{"label": _("Target Plants"), "fieldname": "target_plants", "fieldtype": "Int", "width": 110},
		{"label": _("Realized"), "fieldname": "realized_plants", "fieldtype": "Int", "width": 100},
		{"label": _("Progress %"), "fieldname": "progress_percent", "fieldtype": "Percent", "width": 100},
		{"label": _("Budget"), "fieldname": "budget", "fieldtype": "Currency", "width": 130},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
	]


def get_chart(rows):
	if not rows:
		return None
	return {
		"data": {
			"labels": [row.season_name for row in rows],
			"datasets": [
				{
					"name": _("Progress %"),
					"values": [row.progress_percent or 0 for row in rows],
				}
			],
		},
		"type": "bar",
		"colors": ["#16a34a"],
		"height": 300,
	}