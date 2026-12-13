# Cost Breakdown Analysis
import frappe
from frappe import _

def execute(filters=None):
    filters = filters or {}
    return get_columns(), get_data(filters), None, get_chart(filters)

def get_columns():
    return [
        {"label": _("Season"), "fieldname": "season", "fieldtype": "Link", "options": "Crop Season", "width": 160},
        {"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 150},
        {"label": _("Labor"), "fieldname": "labor_cost", "fieldtype": "Currency", "width": 120},
        {"label": _("Input"), "fieldname": "input_cost", "fieldtype": "Currency", "width": 120},
        {"label": _("Equipment"), "fieldname": "equipment_cost", "fieldtype": "Currency", "width": 120},
        {"label": _("Maintenance"), "fieldname": "maintenance_cost", "fieldtype": "Currency", "width": 120},
        {"label": _("Overhead"), "fieldname": "overhead_cost", "fieldtype": "Currency", "width": 120},
        {"label": _("Total Cost"), "fieldname": "total_cost", "fieldtype": "Currency", "width": 130},
    ]

def _c(filters):
    cond=[]; params={}
    for k,c in (("farm","fcs.farm"),("season","fcs.season")):
        if filters.get(k): cond.append(c+" = %("+k+")s"); params[k]=filters[k]
    cond.append("fcs.docstatus < 2" if filters.get("include_draft", 1) else "fcs.docstatus = 1")
    return " AND ".join(cond), params

def get_data(filters):
    cond, params = _c(filters)
    return frappe.db.sql("""SELECT fcs.season, fcs.farm, fcs.labor_cost, fcs.input_cost, fcs.equipment_cost, fcs.maintenance_cost, fcs.overhead_cost, fcs.total_cost FROM `tabFarm Cost Sheet` fcs WHERE """+cond+""" ORDER BY fcs.season, fcs.farm""", params, as_dict=True)

def get_chart(filters):
    rows = get_data(filters)
    if not rows: return None
    return {"data":{"labels":[f"{r.farm}" for r in rows],"datasets":[{"name":_("Labor"),"values":[r.labor_cost or 0 for r in rows]},{"name":_("Input"),"values":[r.input_cost or 0 for r in rows]},{"name":_("Equipment"),"values":[r.equipment_cost or 0 for r in rows]},{"name":_("Maintenance"),"values":[r.maintenance_cost or 0 for r in rows]},{"name":_("Overhead"),"values":[r.overhead_cost or 0 for r in rows]}]},"type":"bar","barOptions":{"stacked":True},"height":300}
