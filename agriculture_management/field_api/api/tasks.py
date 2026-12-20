# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

"""API tugas lapangan (Rencana Kegiatan) untuk klien pihak ketiga."""

import frappe
from frappe import _
from frappe.utils import cstr

MANAGER_ROLES = {"System Manager", "AG Manager", "AG Officer"}


@frappe.whitelist()
def list_tasks(user=None, status=None, from_date=None, to_date=None):
    """Daftar tugas milik `user` (default: user login). Manager boleh melihat user lain."""
    target = cstr(user).strip() or frappe.session.user
    if target != frappe.session.user and not set(frappe.get_roles()).intersection(MANAGER_ROLES):
        frappe.throw(_("Tidak punya akses melihat tugas pengguna lain."), frappe.PermissionError)

    filters = [["assigned_to", "=", target]]
    if status:
        filters.append(["status", "=", cstr(status)])
    if from_date:
        filters.append(["planned_date", ">=", cstr(from_date)])
    if to_date:
        filters.append(["planned_date", "<=", cstr(to_date)])

    return frappe.get_all(
        "Rencana Kegiatan",
        filters=filters,
        fields=[
            "name",
            "farm",
            "farm_plot",
            "activity_type",
            "planned_date",
            "status",
            "priority",
            "season",
            "planting_record",
            "estimated_cost",
            "notes",
            "actual_date",
        ],
        order_by="planned_date asc",
        ignore_permissions=True,
    )


@frappe.whitelist()
def complete_task(name, actual_date=None):
    """Tandai tugas selesai (oleh assignee atau manager)."""
    task = frappe.get_doc("Rencana Kegiatan", name)
    if task.assigned_to != frappe.session.user and not set(frappe.get_roles()).intersection(
        MANAGER_ROLES
    ):
        frappe.throw(_("Tidak punya akses menyelesaikan tugas ini."), frappe.PermissionError)
    task.status = "Selesai"
    if actual_date:
        task.actual_date = actual_date
    task.save(ignore_permissions=True)
    return {"name": task.name, "status": task.status}


@frappe.whitelist()
def field_officer_users():
	"""Daftar user dengan Role AG Field Officer (untuk filter report/desk)."""
	return frappe.get_all(
		"Has Role",
		filters={"role": "AG Field Officer", "parenttype": "User"},
		pluck="parent",
	)
