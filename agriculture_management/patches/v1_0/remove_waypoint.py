# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Hapus DocType Waypoint (sudah tidak dipakai; Farm/Farm Plot punya boundary sendiri)."""

import frappe


def execute():
    if frappe.db.exists("DocType", "Waypoint"):
        try:
            frappe.delete_doc("DocType", "Waypoint", force=True, ignore_permissions=True)
        except Exception:
            frappe.log_error(frappe.get_traceback(), "hapus DocType Waypoint gagal")
    frappe.clear_cache()