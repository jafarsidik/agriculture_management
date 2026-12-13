# Procurement / Purchase Register
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    return get_columns(), get_data(filters), None, None

def get_columns():
    return [
        {"label":_("Order"),"fieldname":"po","fieldtype":"Link","options":"Farm Purchase Order","width":140},
        {"label":_("Date"),"fieldname":"order_date","fieldtype":"Date","width":100},
        {"label":_("Supplier"),"fieldname":"supplier","fieldtype":"Link","options":"Supplier","width":150},
        {"label":_("Farm"),"fieldname":"farm","fieldtype":"Link","options":"Farm","width":150},
        {"label":_("Item"),"fieldname":"input_item","fieldtype":"Link","options":"Farm Input","width":150},
        {"label":_("Qty"),"fieldname":"quantity","fieldtype":"Float","width":90},
        {"label":_("Unit Price"),"fieldname":"unit_price","fieldtype":"Currency","width":110},
        {"label":_("Amount"),"fieldname":"amount","fieldtype":"Currency","width":130},
        {"label":_("Status"),"fieldname":"status","fieldtype":"Data","width":100},
    ]

def get_data(filters):
    cond=[]; params={}
    for k,c in (("farm","po.farm"),("status","po.status")):
        if filters.get(k): cond.append(c+" = %("+k+")s"); params[k]=filters[k]
    if filters.get("from_date"): cond.append("po.order_date >= %(from_date)s"); params["from_date"]=filters["from_date"]
    if filters.get("to_date"): cond.append("po.order_date <= %(to_date)s"); params["to_date"]=filters["to_date"]
    cond.append("po.docstatus < 2" if filters.get("include_draft", 1) else "po.docstatus = 1")
    return frappe.db.sql("""
        SELECT po.name AS po, po.order_date, po.supplier, po.farm, pol.input_item, pol.quantity, pol.unit_price, pol.amount, po.status
        FROM `tabFarm Purchase Order` po
        JOIN `tabPO Lines` pol ON pol.parent=po.name
        WHERE """+" AND ".join(cond)+"""
        ORDER BY po.order_date DESC
    """, params, as_dict=True)
