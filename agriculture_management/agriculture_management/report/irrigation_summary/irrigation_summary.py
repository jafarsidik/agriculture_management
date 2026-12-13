# Irrigation Summary
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    cond=[]; params={}
    if filters.get("farm_plot"): cond.append("il.farm_plot = %(farm_plot)s"); params["farm_plot"]=filters["farm_plot"]
    if filters.get("method"): cond.append("il.method = %(method)s"); params["method"]=filters["method"]
    if filters.get("from_date"): cond.append("il.irrigation_date >= %(from_date)s"); params["from_date"]=filters["from_date"]
    if filters.get("to_date"): cond.append("il.irrigation_date <= %(to_date)s"); params["to_date"]=filters["to_date"]
    rows=frappe.db.sql("""
        SELECT il.farm_plot, il.method, COUNT(*) AS sessions, SUM(il.water_volume) AS water_volume, SUM(il.duration_minutes) AS duration_minutes
        FROM `tabIrrigation Log` il WHERE """+(" AND ".join(cond) or "1=1")+"""
        GROUP BY il.farm_plot, il.method ORDER BY water_volume DESC
    """, params, as_dict=True)
    return get_columns(), rows, None, get_chart(rows)

def get_columns():
    return [
        {"label":_("Plot"),"fieldname":"farm_plot","fieldtype":"Link","options":"Farm Plot","width":170},
        {"label":_("Method"),"fieldname":"method","fieldtype":"Data","width":120},
        {"label":_("Sessions"),"fieldname":"sessions","fieldtype":"Int","width":90},
        {"label":_("Water Volume"),"fieldname":"water_volume","fieldtype":"Float","width":120},
        {"label":_("Duration (min)"),"fieldname":"duration_minutes","fieldtype":"Int","width":120},
    ]

def get_chart(rows):
    if not rows: return None
    return {"data":{"labels":[r.farm_plot for r in rows],"datasets":[{"name":_("Water Volume"),"values":[r.water_volume or 0 for r in rows]}]},"type":"bar","colors":["#0ea5e9"],"height":300}
