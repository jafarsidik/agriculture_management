# Equipment Maintenance History
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    cond={}
    for k in ("farm","equipment","status"):
        if filters.get(k): cond[k]=filters[k]
    rows=frappe.get_all("Equipment Maintenance", filters=cond, fields=["name","equipment","maintenance_type","scheduled_date","completion_date","technician","maintenance_cost","parts_cost","status"], order_by="scheduled_date desc")
    return get_columns(), rows

def get_columns():
    return [
        {"label":_("Maintenance"),"fieldname":"name","fieldtype":"Link","options":"Equipment Maintenance","width":140},
        {"label":_("Equipment"),"fieldname":"equipment","fieldtype":"Link","options":"Farm Equipment","width":160},
        {"label":_("Type"),"fieldname":"maintenance_type","fieldtype":"Data","width":110},
        {"label":_("Scheduled"),"fieldname":"scheduled_date","fieldtype":"Date","width":100},
        {"label":_("Completed"),"fieldname":"completion_date","fieldtype":"Date","width":100},
        {"label":_("Technician"),"fieldname":"technician","fieldtype":"Link","options":"Farm Worker","width":140},
        {"label":_("Service Cost"),"fieldname":"maintenance_cost","fieldtype":"Currency","width":120},
        {"label":_("Parts Cost"),"fieldname":"parts_cost","fieldtype":"Currency","width":110},
        {"label":_("Status"),"fieldname":"status","fieldtype":"Data","width":100},
    ]
