# Land Utilization
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    cond={}
    if filters.get("farm"): cond["farm"]=filters["farm"]
    if filters.get("plot_status"): cond["plot_status"]=filters["plot_status"]
    rows=frappe.get_all("Farm Plot", filters=cond, fields=["name","plot_name","farm","area","plot_status","soil_type","irrigation_type","target_plants"], order_by="farm, plot_name")
    return get_columns(), rows, None, get_chart(rows)

def get_columns():
    return [
        {"label":_("Plot"),"fieldname":"plot_name","fieldtype":"Data","width":160},
        {"label":_("Farm"),"fieldname":"farm","fieldtype":"Link","options":"Farm","width":160},
        {"label":_("Area (Ha)"),"fieldname":"area","fieldtype":"Float","width":90},
        {"label":_("Status"),"fieldname":"plot_status","fieldtype":"Data","width":120},
        {"label":_("Soil"),"fieldname":"soil_type","fieldtype":"Link","options":"Soil Type","width":120},
        {"label":_("Irrigation"),"fieldname":"irrigation_type","fieldtype":"Data","width":120},
        {"label":_("Target Plants"),"fieldname":"target_plants","fieldtype":"Int","width":110},
    ]

def get_chart(rows):
    if not rows: return None
    agg={}
    for r in rows: agg[r.plot_status or "?"]=agg.get(r.plot_status or "?",0)+(r.area or 0)
    return {"data":{"labels":list(agg.keys()),"datasets":[{"name":_("Area (Ha)"),"values":list(agg.values())}]},"type":"pie","height":300}
