# AR / Payment Status
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    cond=[]; params={}
    for k,c in (("farm","so.farm"),("payment_status","so.payment_status")):
        if filters.get(k): cond.append(c+" = %("+k+")s"); params[k]=filters[k]
    if filters.get("from_date"): cond.append("so.order_date >= %(from_date)s"); params["from_date"]=filters["from_date"]
    if filters.get("to_date"): cond.append("so.order_date <= %(to_date)s"); params["to_date"]=filters["to_date"]
    cond.append("so.docstatus < 2" if filters.get("include_draft", 1) else "so.docstatus = 1")
    rows=frappe.db.sql("""
        SELECT so.name, so.customer, so.order_date, so.delivery_date, so.grand_total, so.payment_status, so.status
        FROM `tabFarm Sales Order` so WHERE """+" AND ".join(cond)+""" ORDER BY so.order_date DESC
    """, params, as_dict=True)
    return get_columns(), rows

def get_columns():
    return [
        {"label":_("Order"),"fieldname":"name","fieldtype":"Link","options":"Farm Sales Order","width":140},
        {"label":_("Customer"),"fieldname":"customer","fieldtype":"Link","options":"Customer","width":170},
        {"label":_("Order Date"),"fieldname":"order_date","fieldtype":"Date","width":100},
        {"label":_("Delivery Date"),"fieldname":"delivery_date","fieldtype":"Date","width":110},
        {"label":_("Grand Total"),"fieldname":"grand_total","fieldtype":"Currency","width":130},
        {"label":_("Payment"),"fieldname":"payment_status","fieldtype":"Data","width":100},
        {"label":_("Status"),"fieldname":"status","fieldtype":"Data","width":100},
    ]
