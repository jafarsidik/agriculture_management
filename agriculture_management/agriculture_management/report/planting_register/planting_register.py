# Planting Register
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    cond={}
    for k in ("farm","farm_plot","crop","season","status"):
        if filters.get(k): cond[k]=filters[k]
    rows=frappe.get_all("Planting Record", filters=cond, fields=["name","farm","farm_plot","crop","season","planting_date","area_planted","planting_method","status","estimated_yield","expected_harvest","budget","estimated_total_cost","seed_qty","actual_harvest"], order_by="planting_date desc")
    return get_columns(), rows

def get_columns():
    return [
        {"label":_("Planting"),"fieldname":"name","fieldtype":"Link","options":"Planting Record","width":140},
        {"label":_("Farm"),"fieldname":"farm","fieldtype":"Link","options":"Farm","width":150},
        {"label":_("Plot"),"fieldname":"farm_plot","fieldtype":"Link","options":"Farm Plot","width":140},
        {"label":_("Crop"),"fieldname":"crop","fieldtype":"Link","options":"Crop","width":120},
        {"label":_("Season"),"fieldname":"season","fieldtype":"Link","options":"Crop Season","width":140},
        {"label":_("Planting Date"),"fieldname":"planting_date","fieldtype":"Date","width":110},
        {"label":_("Area (Ha)"),"fieldname":"area_planted","fieldtype":"Float","width":90},
        {"label":_("Method"),"fieldname":"planting_method","fieldtype":"Data","width":120},
        {"label":_("Status"),"fieldname":"status","fieldtype":"Data","width":100},
        {"label":_("Est. Yield"),"fieldname":"estimated_yield","fieldtype":"Float","width":100},
        {"label":_("Budget"),"fieldname":"budget","fieldtype":"Currency","width":120},
        {"label":_("Est. Cost"),"fieldname":"estimated_total_cost","fieldtype":"Currency","width":120},
        {"label":_("Expected Harvest"),"fieldname":"expected_harvest","fieldtype":"Date","width":120},
    ]
