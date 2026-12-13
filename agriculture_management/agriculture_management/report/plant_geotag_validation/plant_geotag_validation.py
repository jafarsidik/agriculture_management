# Plant Geotag Validation
import frappe
from frappe import _

def execute(filters=None):
    filters=filters or {}
    return get_columns(), get_data(filters), None, get_chart(filters)

def get_columns():
    return [
        {"label":_("Plot"),"fieldname":"farm_plot","fieldtype":"Link","options":"Farm Plot","width":160},
        {"label":_("Farm"),"fieldname":"farm","fieldtype":"Link","options":"Farm","width":150},
        {"label":_("Crop"),"fieldname":"crop","fieldtype":"Link","options":"Crop","width":130},
        {"label":_("Validation"),"fieldname":"status_validasi","fieldtype":"Data","width":120},
        {"label":_("Count"),"fieldname":"qty","fieldtype":"Int","width":90},
    ]

def _c(filters):
    cond=[]; params={}
    if filters.get("farm"): cond.append("p.farm = %(farm)s"); params["farm"]=filters["farm"]
    if filters.get("crop"): cond.append("pg.crop = %(crop)s"); params["crop"]=filters["crop"]
    if filters.get("status_validasi"): cond.append("pg.status_validasi = %(status_validasi)s"); params["status_validasi"]=filters["status_validasi"]
    cond.append("1=1")
    return " AND ".join(cond), params

def get_data(filters):
    cond, params=_c(filters)
    return frappe.db.sql("""
        SELECT pg.farm_plot, p.farm, pg.crop, IFNULL(pg.status_validasi,'') AS status_validasi, COUNT(*) AS qty
        FROM `tabPlant Geotag` pg JOIN `tabFarm Plot` p ON p.name=pg.farm_plot
        WHERE """+cond+"""
        GROUP BY pg.farm_plot, p.farm, pg.crop, pg.status_validasi ORDER BY qty DESC
    """, params, as_dict=True)

def get_chart(filters):
    rows=get_data(filters)
    if not rows: return None
    agg={}
    for r in rows: agg[r.status_validasi or "?"]=agg.get(r.status_validasi or "?",0)+(r.qty or 0)
    return {"data":{"labels":list(agg.keys()),"datasets":[{"name":_("Count"),"values":list(agg.values())}]},"type":"donut","height":300}
