# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Lengkapi mapping ERPNext untuk buying, selling, accounting, stock, dan asset.

Semua rule dibuat Nonaktif agar aman sampai parameter (company/warehouse/akun)
diisi. Setelah parameter diisi, aktifkan rule sesuai kebutuhan lalu
`bench --site <site> export-fixtures` untuk menyimpan acuan mapping.
"""

import json

import frappe

RULES = [
    {
        "integration_name": "Farm Purchase Order -> ERPNext Purchase Order",
        "source_doctype": "Farm Purchase Order",
        "target_doctype": "Purchase Order",
        "execution_mode": "Automatic",
        "trigger_event": "On Submit",
        "parameters": {"company": "", "warehouse": "", "workflow": "purchase_order"},
        "field_mapping": [
            {"source_field": "supplier", "target_field": "supplier", "mandatory": 1},
            {"source_field": "order_date", "target_field": "transaction_date"},
            {"source_field": "expected_delivery", "target_field": "schedule_date"},
        ],
        "notes": (
            "Buying. Baris: po_lines.input_item -> items.item_code "
            "(Farm Input.erpnext_item), quantity -> qty, unit -> uom, "
            "unit_price -> rate, warehouse dari parameter."
        ),
    },
    {
        "integration_name": "Farm Sales Order -> ERPNext Sales Order",
        "source_doctype": "Farm Sales Order",
        "target_doctype": "Sales Order",
        "execution_mode": "Automatic",
        "trigger_event": "On Submit",
        "parameters": {"company": "", "warehouse": "", "workflow": "sales_order"},
        "field_mapping": [
            {"source_field": "customer", "target_field": "customer", "mandatory": 1},
            {"source_field": "order_date", "target_field": "transaction_date"},
            {"source_field": "delivery_date", "target_field": "delivery_date"},
        ],
        "notes": (
            "Selling. Baris: sales_lines.crop -> items.item_code "
            "(Crop.erpnext_item), quantity -> qty, unit -> uom, "
            "unit_price -> rate, warehouse dari parameter."
        ),
    },
    {
        "integration_name": "Farm Sales Order -> ERPNext Sales Invoice",
        "source_doctype": "Farm Sales Order",
        "target_doctype": "Sales Invoice",
        "execution_mode": "Manual",
        "trigger_event": "Manual",
        "parameters": {"company": ""},
        "field_mapping": [
            {"source_field": "customer", "target_field": "customer", "mandatory": 1},
            {"source_field": "order_date", "target_field": "posting_date"},
        ],
        "notes": (
            "Accounting/AR. Bila Sales Order sudah dibuat, invoice mengambil item "
            "dari SO terkait (External Reference Mapping) dan menautkan balik ke "
            "Farm Sales Order.sales_invoice."
        ),
    },
    {
        "integration_name": "Farm Expense -> ERPNext Journal Entry",
        "source_doctype": "Farm Expense",
        "target_doctype": "Journal Entry",
        "execution_mode": "Automatic",
        "trigger_event": "On Submit",
        "parameters": {
            "company": "",
            "expense_account": "",
            "credit_account": "",
            "cost_center": "",
            "voucher_type": "Journal Entry",
        },
        "field_mapping": [
            {"source_field": "expense_date", "target_field": "posting_date"},
        ],
        "notes": (
            "Accounting. Debit ke expense_account sebesar grand_total/amount, "
            "credit ke credit_account. Isi parameter akun sebelum mengaktifkan."
        ),
    },
    {
        "integration_name": "Input Stock Record -> ERPNext Stock Entry",
        "source_doctype": "Input Stock Record",
        "target_doctype": "Stock Entry",
        "execution_mode": "Automatic",
        "trigger_event": "On Submit",
        "parameters": {"company": "", "warehouse": "", "stock_entry_type": ""},
        "field_mapping": [
            {"source_field": "transaction_date", "target_field": "posting_date"},
        ],
        "notes": (
            "Stock. In (Purchase/Transfer) -> Material Receipt, Out (Activity/Disposal) "
            "-> Material Issue. Baris: input_item -> item_code "
            "(Farm Input.erpnext_item), quantity -> qty, unit -> uom, warehouse parameter."
        ),
    },
    {
        "integration_name": "Farm Equipment -> ERPNext Asset",
        "source_doctype": "Farm Equipment",
        "target_doctype": "Asset",
        "execution_mode": "Manual",
        "trigger_event": "Manual",
        "parameters": {
            "company": "",
            "item_code": "",
            "location": "",
            "asset_category": "",
            "available_for_use_date": "",
        },
        "field_mapping": [
            {"source_field": "equipment_name", "target_field": "asset_name"},
            {"source_field": "purchase_date", "target_field": "purchase_date"},
            {"source_field": "purchase_value", "target_field": "gross_purchase_amount"},
        ],
        "notes": (
            "Asset. item_code adalah Item bertipe fixed asset, location adalah "
            "Location ERPNext, asset_category opsional. Isi parameter sebelum mengaktifkan."
        ),
    },
]


def execute():
    if not frappe.db.exists("DocType", "Integration Configuration"):
        return

    for rule in RULES:
        name = rule["integration_name"]
        if frappe.db.exists("Integration Configuration", name):
            doc = frappe.get_doc("Integration Configuration", name)
        else:
            doc = frappe.new_doc("Integration Configuration")
            doc.integration_name = name
            doc.integration_provider = "ERPNext"
            doc.direction = "Push"
            doc.enabled = 0

        doc.source_doctype = rule["source_doctype"]
        doc.target_doctype = rule["target_doctype"]
        doc.execution_mode = rule["execution_mode"]
        doc.trigger_event = rule["trigger_event"]
        doc.parameters = json.dumps(rule["parameters"], ensure_ascii=False)
        doc.notes = rule["notes"]
        doc.set("field_mapping", [])
        for row in rule["field_mapping"]:
            doc.append("field_mapping", row)
        doc.save(ignore_permissions=True)

    frappe.clear_cache()