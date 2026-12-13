# Farm & Plot Master (Land Bank)
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    cond=[]; params={}
    if filters.get("farm"): cond.append("p.farm = %(farm)s"); params["farm"]=filters["farm"]
    if filters.get("plot_status"): cond.append("p.plot_status = %(plot_status)s"); params["plot_status"]=filters["plot_status"]
    rows=frappe.db.sql("""
        SELECT p.name, p.plot_name, p.farm, f.farm_name, p.area, p.plot_status, p.soil_type, p.irrigation_type, p.target_plants
        FROM `tabFarm Plot` p LEFT JOIN `tabFarm` f ON f.name=p.farm
        WHERE """+(" AND ".join(cond) or "1=1")+"""
        ORDER BY f.farm_name, p.plot_name
    """, params, as_dict=True)
    return get_columns(), rows

def get_columns():
    return [
        {"label":_("Farm"),"fieldname":"farm","fieldtype":"Link","options":"Farm","width":150},
        {"label":_("Farm Name"),"fieldname":"farm_name","fieldtype":"Data","width":170},
        {"label":_("Plot"),"fieldname":"plot_name","fieldtype":"Data","width":160},
        {"label":_("Area (Ha)"),"fieldname":"area","fieldtype":"Float","width":90},
        {"label":_("Status"),"fieldname":"plot_status","fieldtype":"Data","width":120},
        {"label":_("Soil"),"fieldname":"soil_type","fieldtype":"Link","options":"Soil Type","width":120},
        {"label":_("Irrigation"),"fieldname":"irrigation_type","fieldtype":"Data","width":120},
        {"label":_("Target Plants"),"fieldname":"target_plants","fieldtype":"Int","width":110},
    ]
