# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import getdate


def field_officer_users():
	"""User yang punya Role AG Field Officer."""
	return frappe.get_all(
		"Has Role",
		filters={"role": "AG Field Officer", "parenttype": "User"},
		pluck="parent",
	)


def execute(filters=None):
	return get_columns(), get_data(filters or {}), None, None


def get_columns():
	return [
		{"label": _("Task"), "fieldname": "name", "fieldtype": "Link", "options": "Rencana Kegiatan", "width": 140},
		{"label": _("Officer"), "fieldname": "assigned_to", "fieldtype": "Link", "options": "User", "width": 180},
		{"label": _("Activity"), "fieldname": "activity_type", "fieldtype": "Link", "options": "Farm Activity Type", "width": 150},
		{"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 150},
		{"label": _("Plot"), "fieldname": "farm_plot", "fieldtype": "Link", "options": "Farm Plot", "width": 140},
		{"label": _("Planned Date"), "fieldname": "planned_date", "fieldtype": "Date", "width": 120},
		{"label": _("Priority"), "fieldname": "priority", "fieldtype": "Data", "width": 90},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
		{"label": _("Overdue"), "fieldname": "overdue", "fieldtype": "Check", "width": 80},
		{"label": _("Notes"), "fieldname": "notes", "fieldtype": "Data", "width": 220},
	]


def get_data(filters):
	cond = []
	if filters.get("officer"):
		cond.append(["assigned_to", "=", filters["officer"]])
	else:
		officers = field_officer_users()
		if not officers:
			return []
		cond.append(["assigned_to", "in", officers])
	if filters.get("status"):
		cond.append(["status", "=", filters["status"]])
	if filters.get("from_date"):
		cond.append(["planned_date", ">=", filters["from_date"]])
	if filters.get("to_date"):
		cond.append(["planned_date", "<=", filters["to_date"]])

	rows = frappe.get_all(
		"Rencana Kegiatan",
		filters=cond,
		fields=[
			"name", "assigned_to", "activity_type", "farm", "farm_plot",
			"planned_date", "priority", "status", "notes", "actual_date",
		],
		order_by="planned_date asc",
		ignore_permissions=True,
	)
	today = getdate()
	for row in rows:
		row["overdue"] = int(
			row["status"] == "Rencana"
			and row["planned_date"]
			and getdate(row["planned_date"]) < today
		)
	return rows
