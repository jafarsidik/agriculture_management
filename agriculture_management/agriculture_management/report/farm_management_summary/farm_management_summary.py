# Farm Management Summary — biaya/pendapatan dihitung langsung dari Planting Record
import frappe
from frappe import _

from agriculture_management.cost_sheet import get_cost_sheet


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
        {"label": _("ROI (%)"), "fieldname": "roi", "fieldtype": "Float", "width": 90},
    ]


def get_data(filters):
    cond, params = [], {}
    if filters.get("farm"):
        cond.append("f.name = %(farm)s")
        params["farm"] = filters["farm"]
    farms = frappe.db.sql(
        """
        SELECT f.name AS farm, f.farm_name, f.total_area,
          (SELECT COUNT(*) FROM `tabFarm Plot` p WHERE p.farm=f.name) AS plots,
          (SELECT COUNT(*) FROM `tabPlant Geotag` pg
           JOIN `tabFarm Plot` p2 ON pg.farm_plot=p2.name WHERE p2.farm=f.name) AS plants
        FROM `tabFarm` f
        WHERE """ + (" AND ".join(cond) or "1=1") + """
        ORDER BY f.farm_name
        """,
        params,
        as_dict=True,
    )
    sheet = get_cost_sheet(farm=filters.get("farm"), include_draft=filters.get("include_draft", 1))
    by_farm = {}
    for row in sheet["rows"]:
        item = by_farm.setdefault(row.get("farm"), {"cost": 0, "revenue": 0, "yield": 0})
        item["cost"] += row.get("total_cost") or 0
        item["revenue"] += row.get("total_revenue") or 0
        item["yield"] += row.get("total_yield") or 0
    for farm in farms:
        item = by_farm.get(farm["farm"], {"cost": 0, "revenue": 0, "yield": 0})
        farm["cost"] = item["cost"]
        farm["revenue"] = item["revenue"]
        farm["harvest"] = item["yield"]
        farm["profit"] = (farm["revenue"] or 0) - (farm["cost"] or 0)
        farm["roi"] = round((farm["profit"] / farm["cost"]) * 100, 2) if farm["cost"] else 0
    return farms


def get_chart(rows):
    if not rows:
        return None
    return {
        "data": {
            "labels": [r["farm_name"] for r in rows],
            "datasets": [
                {"name": _("Revenue"), "values": [r["revenue"] or 0 for r in rows]},
                {"name": _("Cost"), "values": [r["cost"] or 0 for r in rows]},
            ],
        },
        "type": "bar",
        "colors": ["#2E7D32", "#E65100"],
        "height": 300,
    }