# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Pastikan Role AG Manager & AG Field Officer ada (idempoten)."""

import frappe

ROLES = ["AG Manager", "AG Officer", "AG Field Officer"]


def execute():
    for role in ROLES:
        if frappe.db.exists("Role", role):
            continue
        frappe.get_doc(
            {"doctype": "Role", "role_name": role, "desk_access": 1}
        ).insert(ignore_permissions=True)
    frappe.clear_cache()
