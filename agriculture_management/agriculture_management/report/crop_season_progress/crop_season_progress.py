# Crop Season Progress
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    cond={}
    if filters.get("farm"): cond["farm"]=filters["farm"]
    if filters.get("status"): cond["status"]=filters["status"]
    rows=frappe.get_all("Crop Season", filters=cond, fields=["name","season_name","farm","year","start_date","end_date","status","target_plants","realized_plants","progress_percent","budget"], order_by="start_date desc")
    return get_columns(), rows, None, get_chart(rows)

def get_columns():
    return [
        {"label":_("Season"),"fieldname":"season_name","fieldtype":"Data","width":180},
        {"label":_("Farm"),"fieldname":"farm","fieldtype":"Link","options":"Farm","width":150},
        {"label":_("Year"),"fieldname":"year","fieldtype":"Int","width":70},
        {"label":_("Start"),"fieldname":"start_date","fieldtype":"Date","width":100},
        {"label":_("End"),"fieldname":"end_date","fieldtype":"Date","width":100},
        {"label":_("Target Plants"),"fieldname":"target_plants","fieldtype":"Int","width":110},
        {"label":_("Realized"),"fieldname":"realized_plants","fieldtype":"Int","width":100},
        {"label":_("Progress %"),"fieldname":"progress_percent","fieldtype":"Percent","width":100},
        {"label":_("Budget"),"fieldname":"budget","fieldtype":"Currency","width":130},
        {"label":_("Status"),"fieldname":"status","fieldtype":"Data","width":100},
    ]

def get_chart(rows):
    if not rows: return None
    return {"data":{"labels":[r.season_name for r in rows],"datasets":[{"name":_("Progress %"),"values":[r.progress_percent or 0 for r in rows]}]},"type":"bar","colors":["#16a34a"],"height":300}
