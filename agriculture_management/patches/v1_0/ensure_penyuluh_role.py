# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Pastikan Role "Penyuluh" ada (idempoten)."""

import frappe


def execute():
    if frappe.db.exists("Role", "Penyuluh"):
        return
    frappe.get_doc(
        {
            "doctype": "Role",
            "role_name": "Penyuluh",
            "desk_access": 1,
        }
    ).insert(ignore_permissions=True)