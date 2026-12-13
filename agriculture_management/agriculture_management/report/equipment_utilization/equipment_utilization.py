# Equipment Utilization
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    cond={}
    if filters.get("farm"): cond["assigned_farm"]=filters["farm"]
    if filters.get("category"): cond["category"]=filters["category"]
    if filters.get("status"): cond["status"]=filters["status"]
    rows=frappe.get_all("Farm Equipment", filters=cond, fields=["name","equipment_name","equipment_code","category","status","assigned_farm","total_usage_hours","maintenance_interval"], order_by="total_usage_hours desc")
    return get_columns(), rows, None, get_chart(rows)

def get_columns():
    return [
        {"label":_("Equipment"),"fieldname":"equipment_name","fieldtype":"Data","width":170},
        {"label":_("Code"),"fieldname":"equipment_code","fieldtype":"Data","width":120},
        {"label":_("Category"),"fieldname":"category","fieldtype":"Link","options":"Equipment Category","width":130},
        {"label":_("Farm"),"fieldname":"assigned_farm","fieldtype":"Link","options":"Farm","width":150},
        {"label":_("Usage Hours"),"fieldname":"total_usage_hours","fieldtype":"Float","width":110},
        {"label":_("Maint. Interval"),"fieldname":"maintenance_interval","fieldtype":"Float","width":120},
        {"label":_("Status"),"fieldname":"status","fieldtype":"Data","width":100},
    ]

def get_chart(rows):
    if not rows: return None
    return {"data":{"labels":[r.equipment_name for r in rows],"datasets":[{"name":_("Usage Hours"),"values":[r.total_usage_hours or 0 for r in rows]}]},"type":"bar","colors":["#0284c7"],"height":300}
