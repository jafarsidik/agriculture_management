# Farm Management Summary
import frappe
from frappe import _

def execute(filters=None):
    filters = filters or {}
    data = get_data(filters)
    return get_columns(), data, None, get_chart(data)

def get_columns():
    return [
        {"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 150},
        {"label": _("Name"), "fieldname": "farm_name", "fieldtype": "Data", "width": 170},
        {"label": _("Area (Ha)"), "fieldname": "total_area", "fieldtype": "Float", "width": 90},
        {"label": _("Plots"), "fieldname": "plots", "fieldtype": "Int", "width": 70},
        {"label": _("Plants"), "fieldname": "plants", "fieldtype": "Int", "width": 80},
        {"label": _("Harvest"), "fieldname": "harvest", "fieldtype": "Float", "width": 110},
        {"label": _("Revenue"), "fieldname": "revenue", "fieldtype": "Currency", "width": 130},
        {"label": _("Cost"), "fieldname": "cost", "fieldtype": "Currency", "width": 130},
        {"label": _("Profit"), "fieldname": "profit", "fieldtype": "Currency", "width": 130},
    ]

def get_data(filters):
    cond, params = [], {}
    if filters.get("farm"):
        cond.append("f.name = %(farm)s"); params["farm"] = filters["farm"]
    ds = "< 2" if filters.get("include_draft", 1) else "= 1"
    rows = frappe.db.sql("""
        SELECT f.name AS farm, f.farm_name, f.total_area,
          (SELECT COUNT(*) FROM `tabFarm Plot` p WHERE p.farm=f.name) AS plots,
          (SELECT COUNT(*) FROM `tabPlant Geotag` pg JOIN `tabFarm Plot` p2 ON pg.farm_plot=p2.name WHERE p2.farm=f.name) AS plants,
          (SELECT IFNULL(SUM(hr.total_net_weight),0) FROM `tabHarvest Record` hr WHERE hr.farm=f.name AND hr.docstatus """ + ds + """) AS harvest,
          (SELECT IFNULL(SUM(so.grand_total),0) FROM `tabFarm Sales Order` so WHERE so.farm=f.name AND so.docstatus """ + ds + """) AS revenue,
          (SELECT IFNULL(SUM(fcs.total_cost),0) FROM `tabFarm Cost Sheet` fcs WHERE fcs.farm=f.name AND fcs.docstatus """ + ds + """) AS cost
        FROM `tabFarm` f
        WHERE """ + (" AND ".join(cond) or "1=1") + """
        ORDER BY f.farm_name
    """, params, as_dict=True)
    for r in rows:
        r.profit = (r.revenue or 0) - (r.cost or 0)
    return rows

def get_chart(rows):
    if not rows:
        return None
    return {"data":{"labels":[r.farm_name for r in rows],"datasets":[{"name":_("Revenue"),"values":[r.revenue or 0 for r in rows]},{"name":_("Cost"),"values":[r.cost or 0 for r in rows]}]},"type":"bar","colors":["#2E7D32","#E65100"],"height":300}
