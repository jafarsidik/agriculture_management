# Budget vs Actual
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    return get_columns(), get_data(filters), None, None

def get_columns():
    return [
        {"label":_("Season"),"fieldname":"season_name","fieldtype":"Data","width":180},
        {"label":_("Farm"),"fieldname":"farm","fieldtype":"Link","options":"Farm","width":150},
        {"label":_("Budget"),"fieldname":"budget","fieldtype":"Currency","width":130},
        {"label":_("Actual Cost"),"fieldname":"actual_cost","fieldtype":"Currency","width":130},
        {"label":_("Revenue"),"fieldname":"revenue","fieldtype":"Currency","width":130},
        {"label":_("Variance"),"fieldname":"variance","fieldtype":"Currency","width":130},
        {"label":_("Variance %"),"fieldname":"variance_pct","fieldtype":"Float","width":100},
    ]

def get_data(filters):
    cond=[]; params={}
    if filters.get("farm"): cond.append("cs.farm = %(farm)s"); params["farm"]=filters["farm"]
    ds = "< 2" if filters.get("include_draft", 1) else "= 1"
    rows=frappe.db.sql("""
        SELECT cs.name, cs.season_name, cs.farm, cs.budget,
          (SELECT IFNULL(SUM(fcs.total_cost),0) FROM `tabFarm Cost Sheet` fcs WHERE fcs.season=cs.name AND fcs.docstatus """+ds+""") AS actual_cost,
          (SELECT IFNULL(SUM(fcs.total_revenue),0) FROM `tabFarm Cost Sheet` fcs WHERE fcs.season=cs.name AND fcs.docstatus """+ds+""") AS revenue
        FROM `tabCrop Season` cs
        WHERE """+(" AND ".join(cond) or "1=1")+"""
        ORDER BY cs.start_date DESC
    """, params, as_dict=True)
    for r in rows:
        r.variance=(r.actual_cost or 0)-(r.budget or 0)
        r.variance_pct=round(((r.variance or 0)/(r.budget or 1))*100,2)
    return rows
