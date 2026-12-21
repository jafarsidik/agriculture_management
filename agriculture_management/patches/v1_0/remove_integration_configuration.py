# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Hapus DocType Integration Configuration & Integration Field Mapping.

Rule integrasi sekarang ada di kode (`agriculture_integration/rules.py`).
"""

import frappe


def execute():
    for doctype in ("Integration Field Mapping", "Integration Configuration"):
        if frappe.db.exists("DocType", doctype):
            try:
                frappe.delete_doc("DocType", doctype, force=True, ignore_permissions=True)
            except Exception:
                frappe.log_error(frappe.get_traceback(), f"hapus DocType {doctype} gagal")
    frappe.clear_cache()