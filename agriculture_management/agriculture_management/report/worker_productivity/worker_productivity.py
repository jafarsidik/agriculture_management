# Worker Productivity
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    return get_columns(), get_data(filters), None, get_chart(filters)

def get_columns():
    return [
        {"label":_("Worker"),"fieldname":"worker","fieldtype":"Link","options":"Farm Worker","width":160},
        {"label":_("Farm"),"fieldname":"farm","fieldtype":"Link","options":"Farm","width":150},
        {"label":_("Activities"),"fieldname":"activities","fieldtype":"Int","width":100},
        {"label":_("Hours"),"fieldname":"hours","fieldtype":"Float","width":90},
        {"label":_("Wage"),"fieldname":"wage","fieldtype":"Currency","width":120},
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
        SELECT aw.worker, fa.farm, COUNT(DISTINCT fa.name) AS activities, SUM(aw.hours_worked) AS hours, SUM(aw.total_wage) AS wage
        FROM `tabActivity Worker` aw JOIN `tabFarm Activity` fa ON fa.name=aw.parent
        WHERE """+cond+"""
        GROUP BY aw.worker, fa.farm ORDER BY hours DESC
    """, params, as_dict=True)

def get_chart(filters):
    rows=get_data(filters)
    if not rows: return None
    return {"data":{"labels":[frappe.db.get_value("Farm Worker", r.worker, "worker_name") or r.worker for r in rows],"datasets":[{"name":_("Hours"),"values":[r.hours or 0 for r in rows]}]},"type":"bar","colors":["#7c3aed"],"height":300}
