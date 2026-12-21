# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Hapus DocType Farm Cost Sheet; perhitungan sekarang live di Page agriculture-cost-sheet."""

import frappe


def execute():
    if frappe.db.exists("DocType", "Farm Cost Sheet"):
        try:
            frappe.delete_doc("DocType", "Farm Cost Sheet", force=True, ignore_permissions=True)
        except Exception:
            frappe.log_error(frappe.get_traceback(), "hapus DocType Farm Cost Sheet gagal")
    frappe.clear_cache()
