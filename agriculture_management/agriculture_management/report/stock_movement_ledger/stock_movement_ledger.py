# Stock Movement Ledger
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    cond={}
    for k in ("farm","input_item","transaction_type"):
        if filters.get(k): cond[k]=filters[k]
    rows=frappe.get_all("Input Stock Record", filters=cond, fields=["name","transaction_date","transaction_type","farm","input_item","quantity","unit","unit_price","total_value","balance_after","ref_doctype","ref_name"], order_by="transaction_date desc, name desc")
    return get_columns(), rows

def get_columns():
    return [
        {"label":_("Date"),"fieldname":"transaction_date","fieldtype":"Date","width":100},
        {"label":_("Type"),"fieldname":"transaction_type","fieldtype":"Data","width":140},
        {"label":_("Farm"),"fieldname":"farm","fieldtype":"Link","options":"Farm","width":150},
        {"label":_("Item"),"fieldname":"input_item","fieldtype":"Link","options":"Farm Input","width":150},
        {"label":_("Quantity"),"fieldname":"quantity","fieldtype":"Float","width":100},
        {"label":_("Unit"),"fieldname":"unit","fieldtype":"Data","width":70},
        {"label":_("Unit Price"),"fieldname":"unit_price","fieldtype":"Currency","width":110},
        {"label":_("Total"),"fieldname":"total_value","fieldtype":"Currency","width":120},
        {"label":_("Balance"),"fieldname":"balance_after","fieldtype":"Float","width":100},
    ]
