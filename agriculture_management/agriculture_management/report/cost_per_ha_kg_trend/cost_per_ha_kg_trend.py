# Cost per Ha / Kg Trend
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    return get_columns(), get_data(filters), None, get_chart(filters)

def get_columns():
    return [
        {"label":_("Season"),"fieldname":"season","fieldtype":"Link","options":"Crop Season","width":160},
        {"label":_("Start"),"fieldname":"start_date","fieldtype":"Date","width":100},
        {"label":_("Farm"),"fieldname":"farm","fieldtype":"Link","options":"Farm","width":150},
        {"label":_("Crop"),"fieldname":"crop","fieldtype":"Link","options":"Crop","width":130},
        {"label":_("Cost / Ha"),"fieldname":"cost_per_ha","fieldtype":"Currency","width":120},
        {"label":_("Cost / Kg"),"fieldname":"cost_per_kg","fieldtype":"Currency","width":120},
        {"label":_("Margin %"),"fieldname":"profit_margin","fieldtype":"Float","width":100},
    ]

def get_data(filters):
    cond=[]; params={}
    if filters.get("farm"): cond.append("fcs.farm = %(farm)s"); params["farm"]=filters["farm"]
    if filters.get("crop"): cond.append("fcs.crop = %(crop)s"); params["crop"]=filters["crop"]
    cond.append("fcs.docstatus < 2" if filters.get("include_draft", 1) else "fcs.docstatus = 1")
    return frappe.db.sql("""
        SELECT fcs.season, cs.start_date, fcs.farm, fcs.crop, fcs.cost_per_ha, fcs.cost_per_kg, fcs.profit_margin
        FROM `tabFarm Cost Sheet` fcs
        LEFT JOIN `tabCrop Season` cs ON cs.name=fcs.season
        WHERE """+" AND ".join(cond)+"""
        ORDER BY cs.start_date, fcs.farm
    """, params, as_dict=True)

def get_chart(filters):
    rows=get_data(filters)
    if not rows: return None
    return {"data":{"labels":[str(r.start_date or r.season) for r in rows],"datasets":[{"name":_("Cost / Ha"),"values":[r.cost_per_ha or 0 for r in rows]},{"name":_("Cost / Kg"),"values":[r.cost_per_kg or 0 for r in rows]}]},"type":"line","height":300}
