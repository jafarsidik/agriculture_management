# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Seed disabled sample rules for sales, finance, inventory and asset integration.

Idempotent. All rules are created disabled; an administrator fills the required
parameters (accounts, asset item/location, warehouse) and enables them.
"""

import frappe

RULES = [
    {
        "integration_name": "Farm Sales Order -> ERPNext Sales Order",
        "integration_provider": "ERPNext",
        "enabled": 0,
        "execution_mode": "Manual",
        "trigger_event": "On Submit",
        "source_doctype": "Farm Sales Order",
        "target_doctype": "Sales Order",
        "direction": "Push",
        "parameters": '{"workflow": "sales_order"}',
        "field_mapping": [
            {"source_field": "customer", "target_field": "customer"},
            {"source_field": "order_date", "target_field": "transaction_date"},
            {"source_field": "delivery_date", "target_field": "delivery_date"},
        ],
    },
    {
        "integration_name": "Farm Sales Order -> ERPNext Sales Invoice",
        "integration_provider": "ERPNext",
        "enabled": 0,
        "execution_mode": "Manual",
        "trigger_event": "Manual",
        "source_doctype": "Farm Sales Order",
        "target_doctype": "Sales Invoice",
        "direction": "Push",
        "parameters": "{}",
        "field_mapping": [
            {"source_field": "customer", "target_field": "customer"},
            {"source_field": "order_date", "target_field": "posting_date"},
        ],
        "notes": "Bila Sales Order sudah dibuat, invoice mengacu ke SO tersebut.",
    },
    {
        "integration_name": "Farm Expense -> ERPNext Journal Entry",
        "integration_provider": "ERPNext",
        "enabled": 0,
        "execution_mode": "Manual",
        "trigger_event": "On Submit",
        "source_doctype": "Farm Expense",
        "target_doctype": "Journal Entry",
        "direction": "Push",
        "parameters": '{"expense_account": "", "credit_account": "", "cost_center": ""}',
        "field_mapping": [
            {"source_field": "expense_date", "target_field": "posting_date"},
        ],
        "notes": "Isi parameters expense_account & credit_account sebelum mengaktifkan.",
    },
    {
        "integration_name": "Input Stock Record -> ERPNext Stock Entry",
        "integration_provider": "ERPNext",
        "enabled": 0,
        "execution_mode": "Manual",
        "trigger_event": "On Submit",
        "source_doctype": "Input Stock Record",
        "target_doctype": "Stock Entry",
        "direction": "Push",
        "parameters": '{"warehouse": ""}',
        "field_mapping": [],
        "notes": "Aktifkan hanya bila stok ERPNext menjadi sumber kebenaran (hindari dobel stok).",
    },
    {
        "integration_name": "Farm Equipment -> ERPNext Asset",
        "integration_provider": "ERPNext",
        "enabled": 0,
        "execution_mode": "Manual",
        "trigger_event": "Manual",
        "source_doctype": "Farm Equipment",
        "target_doctype": "Asset",
        "direction": "Push",
        "parameters": '{"item_code": "", "location": "", "asset_category": ""}',
        "field_mapping": [],
        "notes": "Isi parameters item_code (asset item) & location sebelum mengaktifkan.",
    },
]


def execute():
    if not frappe.db.exists("DocType", "Integration Configuration"):
        return
    for rule in RULES:
        if frappe.db.exists("Integration Configuration", {"integration_name": rule["integration_name"]}):
            continue
        frappe.get_doc({"doctype": "Integration Configuration", **rule}).insert(ignore_permissions=True)