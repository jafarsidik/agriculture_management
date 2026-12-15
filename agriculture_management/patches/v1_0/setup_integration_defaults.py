# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Seed a sample (disabled) ERPNext procurement integration rule.

Idempotent. Creates one Integration Configuration mapping
Farm Purchase Order -> ERPNext Purchase Order, disabled by default so nothing
runs until an administrator enables it in Agriculture Settings / the rule.
"""

import frappe

NAME = "Farm Purchase Order -> ERPNext Purchase Order"


def execute():
    if not frappe.db.exists("DocType", "Integration Configuration"):
        return
    if frappe.db.exists("Integration Configuration", {"integration_name": NAME}):
        return
    frappe.get_doc(
        {
            "doctype": "Integration Configuration",
            "integration_name": NAME,
            "integration_provider": "ERPNext",
            "enabled": 0,
            "execution_mode": "Manual",
            "trigger_event": "On Submit",
            "source_doctype": "Farm Purchase Order",
            "target_doctype": "Purchase Order",
            "direction": "Push",
            "parameters": '{"workflow": "purchase_order"}',
            "field_mapping": [
                {"source_field": "supplier", "target_field": "supplier"},
                {"source_field": "order_date", "target_field": "transaction_date"},
                {"source_field": "expected_delivery", "target_field": "schedule_date"},
            ],
            "notes": "Contoh: buat Purchase Order ERPNext (Draft) dari Farm Purchase Order.",
        }
    ).insert(ignore_permissions=True)