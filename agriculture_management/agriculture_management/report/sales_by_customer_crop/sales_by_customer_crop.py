# Sales by Customer / Crop
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    return get_columns(), get_data(filters), None, get_chart(filters)

def get_columns():
    return [
        {"label":_("Customer"),"fieldname":"customer","fieldtype":"Link","options":"Customer","width":170},
        {"label":_("Crop"),"fieldname":"crop","fieldtype":"Link","options":"Crop","width":130},
        {"label":_("Quantity"),"fieldname":"quantity","fieldtype":"Float","width":110},
        {"label":_("Total"),"fieldname":"total","fieldtype":"Currency","width":140},
        {"label":_("Orders"),"fieldname":"orders","fieldtype":"Int","width":90},
    ]

def _c(filters):
    cond=[]; params={}
    if filters.get("farm"): cond.append("so.farm = %(farm)s"); params["farm"]=filters["farm"]
    if filters.get("from_date"): cond.append("so.order_date >= %(from_date)s"); params["from_date"]=filters["from_date"]
    if filters.get("to_date"): cond.append("so.order_date <= %(to_date)s"); params["to_date"]=filters["to_date"]
    cond.append("so.docstatus < 2" if filters.get("include_draft", 1) else "so.docstatus = 1")
    return " AND ".join(cond), params

def get_data(filters):
    cond, params=_c(filters)
    return frappe.db.sql("""
        SELECT so.customer, sl.crop, SUM(sl.quantity) AS quantity, SUM(sl.total) AS total, COUNT(DISTINCT so.name) AS orders
        FROM `tabFarm Sales Order` so JOIN `tabFarm Sales Line` sl ON sl.parent=so.name
        WHERE """+cond+"""
        GROUP BY so.customer, sl.crop ORDER BY total DESC
    """, params, as_dict=True)

def get_chart(filters):
    rows=get_data(filters)
    if not rows: return None
    return {"data":{"labels":[r.customer for r in rows],"datasets":[{"name":_("Revenue"),"values":[r.total or 0 for r in rows]}]},"type":"bar","colors":["#2E7D32"],"height":300}
