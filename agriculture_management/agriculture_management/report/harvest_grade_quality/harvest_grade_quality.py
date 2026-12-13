# Harvest Grade & Quality
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    return get_columns(), get_data(filters), None, get_chart(filters)

def get_columns():
    return [
        {"label":_("Grade"),"fieldname":"grade","fieldtype":"Link","options":"Harvest Grade","width":120},
        {"label":_("Crop"),"fieldname":"crop","fieldtype":"Link","options":"Crop","width":130},
        {"label":_("Net Weight"),"fieldname":"net_weight","fieldtype":"Float","width":120},
        {"label":_("Avg Price"),"fieldname":"avg_price","fieldtype":"Currency","width":120},
        {"label":_("Value"),"fieldname":"total_value","fieldtype":"Currency","width":130},
        {"label":_("Lines"),"fieldname":"line_count","fieldtype":"Int","width":80},
    ]

def _c(filters):
    cond=[]; params={}
    for k,c in (("farm","hr.farm"),("crop","hr.crop"),("season","hr.season")):
        if filters.get(k): cond.append(c+" = %("+k+")s"); params[k]=filters[k]
    if filters.get("from_date"): cond.append("hr.harvest_date >= %(from_date)s"); params["from_date"]=filters["from_date"]
    if filters.get("to_date"): cond.append("hr.harvest_date <= %(to_date)s"); params["to_date"]=filters["to_date"]
    cond.append("hr.docstatus < 2" if filters.get("include_draft", 1) else "hr.docstatus = 1")
    return " AND ".join(cond), params

def get_data(filters):
    cond, params=_c(filters)
    return frappe.db.sql("""
        SELECT hl.grade, hr.crop, SUM(hl.net_weight) AS net_weight, AVG(hl.market_price) AS avg_price, SUM(hl.total_value) AS total_value, COUNT(*) AS line_count
        FROM `tabHarvest Line` hl
        JOIN `tabHarvest Record` hr ON hr.name=hl.parent AND hl.parenttype='Harvest Record'
        WHERE """+cond+"""
        GROUP BY hl.grade, hr.crop ORDER BY total_value DESC
    """, params, as_dict=True)

def get_chart(filters):
    rows=get_data(filters)
    if not rows: return None
    return {"data":{"labels":[r.grade for r in rows],"datasets":[{"name":_("Net Weight"),"values":[r.net_weight or 0 for r in rows]}]},"type":"bar","colors":["#f59e0b"],"height":300}
