# Input Usage & Cost
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    return get_columns(), get_data(filters), None, get_chart(filters)

def get_columns():
    return [
        {"label":_("Input Item"),"fieldname":"input_item","fieldtype":"Link","options":"Farm Input","width":180},
        {"label":_("Quantity"),"fieldname":"quantity","fieldtype":"Float","width":110},
        {"label":_("Avg Rate"),"fieldname":"avg_rate","fieldtype":"Currency","width":110},
        {"label":_("Total Cost"),"fieldname":"total_amount","fieldtype":"Currency","width":130},
        {"label":_("Activities"),"fieldname":"activities","fieldtype":"Int","width":100},
    ]

def _c(filters):
    cond=[]; params={}
    if filters.get("farm"): cond.append("fa.farm = %(farm)s"); params["farm"]=filters["farm"]
    if filters.get("from_date"): cond.append("fa.activity_date >= %(from_date)s"); params["from_date"]=filters["from_date"]
    if filters.get("to_date"): cond.append("fa.activity_date <= %(to_date)s"); params["to_date"]=filters["to_date"]
    cond.append("fa.docstatus < 2" if filters.get("include_draft", 1) else "fa.docstatus = 1")
    return " AND ".join(cond), params

def get_data(filters):
    cond, params=_c(filters)
    return frappe.db.sql("""
        SELECT ai.input_item, SUM(ai.quantity) AS quantity, AVG(ai.rate) AS avg_rate, SUM(ai.total_amount) AS total_amount, COUNT(DISTINCT ai.parent) AS activities
        FROM `tabActivity Input` ai JOIN `tabFarm Activity` fa ON fa.name=ai.parent
        WHERE """+cond+"""
        GROUP BY ai.input_item ORDER BY total_amount DESC
    """, params, as_dict=True)

def get_chart(filters):
    rows=get_data(filters)
    if not rows: return None
    return {"data":{"labels":[frappe.db.get_value("Farm Input", r.input_item, "input_name") or r.input_item for r in rows],"datasets":[{"name":_("Total Cost"),"values":[r.total_amount or 0 for r in rows]}]},"type":"bar","colors":["#0ea5e9"],"height":300}
