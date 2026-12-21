# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Registry rule integrasi bawaan (pengganti DocType Integration Configuration)."""

RULES = [
    {
        "integration_name": "Farm Purchase Order -> ERPNext Purchase Order",
        "integration_provider": "ERPNext",
        "direction": "Push",
        "execution_mode": "Automatic",
        "trigger_event": "On Submit",
        "approval_required": 0,
        "auto_submit": 0,
        "source_doctype": "Farm Purchase Order",
        "target_doctype": "Purchase Order",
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
        "integration_provider": "ERPNext",
        "direction": "Push",
        "execution_mode": "Automatic",
        "trigger_event": "On Submit",
        "approval_required": 0,
        "auto_submit": 0,
        "source_doctype": "Farm Sales Order",
        "target_doctype": "Sales Order",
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
        "integration_provider": "ERPNext",
        "direction": "Push",
        "execution_mode": "Manual",
        "trigger_event": "Manual",
        "approval_required": 0,
        "auto_submit": 0,
        "source_doctype": "Farm Sales Order",
        "target_doctype": "Sales Invoice",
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
        "integration_provider": "ERPNext",
        "direction": "Push",
        "execution_mode": "Automatic",
        "trigger_event": "On Submit",
        "approval_required": 0,
        "auto_submit": 0,
        "source_doctype": "Farm Expense",
        "target_doctype": "Journal Entry",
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
            "credit ke credit_account. Default memakai akun Company."
        ),
    },
    {
        "integration_name": "Input Stock Record -> ERPNext Stock Entry",
        "integration_provider": "ERPNext",
        "direction": "Push",
        "execution_mode": "Automatic",
        "trigger_event": "On Submit",
        "approval_required": 0,
        "auto_submit": 0,
        "source_doctype": "Input Stock Record",
        "target_doctype": "Stock Entry",
        "parameters": {"company": "", "warehouse": "", "stock_entry_type": ""},
        "field_mapping": [
            {"source_field": "transaction_date", "target_field": "posting_date"},
        ],
        "notes": (
            "Stock. In (Purchase/Transfer) -> Material Receipt, Out (Activity/Disposal) "
            "-> Material Issue. Baris: input_item -> item_code "
            "(Farm Input.erpnext_item), quantity -> qty, unit -> uom."
        ),
    },
    {
        "integration_name": "Farm Equipment -> ERPNext Asset",
        "integration_provider": "ERPNext",
        "direction": "Push",
        "execution_mode": "Manual",
        "trigger_event": "Manual",
        "approval_required": 0,
        "auto_submit": 0,
        "source_doctype": "Farm Equipment",
        "target_doctype": "Asset",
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
            "Asset. Fallback item/location/asset_category dari field "
            "Farm Equipment (erpnext_asset_item, erpnext_location, erpnext_asset_category)."
        ),
    },
]

_BY_NAME = {rule["integration_name"]: rule for rule in RULES}


def get_rule(name):
    return _BY_NAME.get(name)


def get_rules():
    return list(RULES)


def automatic_rules(doctype=None, trigger=None):
    result = []
    for rule in RULES:
        if rule.get("execution_mode") != "Automatic":
            continue
        if doctype and rule.get("source_doctype") != doctype:
            continue
        if trigger and rule.get("trigger_event") != trigger:
            continue
        result.append(rule)
    return result