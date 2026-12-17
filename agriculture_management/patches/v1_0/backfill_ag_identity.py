# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Backfill Device.user dari AG Field Officer.user dan tandai perangkat utama."""

import frappe


def execute():
    rows = frappe.get_all(
        "Device",
        filters={"user": ["in", ["", None]]},
        fields=["name", "field_officer"],
    )
    for row in rows:
        user = frappe.db.get_value("AG Field Officer", row.field_officer, "user") if row.field_officer else None
        if user:
            frappe.db.set_value("Device", row.name, "user", user)

    # Tandai satu perangkat utama per user bila belum ada.
    users = {r.user for r in frappe.get_all("Device", filters={"user": ["is", "set"]}, fields=["user"])}
    for user in users:
        if not frappe.db.exists("Device", {"user": user, "is_primary": 1}):
            device = frappe.get_all(
                "Device",
                filters={"user": user, "status": "approved"},
                fields=["name"],
                order_by="creation asc",
                limit_page_length=1,
            ) or frappe.get_all(
                "Device", filters={"user": user}, fields=["name"], order_by="creation asc", limit_page_length=1
            )
            if device:
                frappe.db.set_value("Device", device[0].name, "is_primary", 1)
    frappe.clear_cache()
