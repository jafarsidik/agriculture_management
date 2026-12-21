# Cost per Ha / Kg Trend — dihitung langsung dari Planting Record
import frappe
from frappe import _

from agriculture_management.cost_sheet import get_cost_sheet


def execute(filters=None):
    filters = filters or {}
    return get_columns(), get_data(filters), None, get_chart(filters)


def get_columns():
    return [
        {"label": _("Season"), "fieldname": "season", "fieldtype": "Link", "options": "Crop Season", "width": 160},
        {"label": _("Start"), "fieldname": "start_date", "fieldtype": "Date", "width": 100},
        {"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 150},
        {"label": _("Crop"), "fieldname": "crop", "fieldtype": "Link", "options": "Crop", "width": 130},
        {"label": _("Cost / Ha"), "fieldname": "cost_per_ha", "fieldtype": "Currency", "width": 120},
        {"label": _("Cost / Kg"), "fieldname": "cost_per_kg", "fieldtype": "Currency", "width": 120},
        {"label": _("Margin %"), "fieldname": "profit_margin", "fieldtype": "Float", "width": 100},
    ]


def get_data(filters):
    sheet = get_cost_sheet(
        farm=filters.get("farm"),
        include_draft=filters.get("include_draft", 1),
    )
    grouped = {}
    for row in sheet["rows"]:
        if filters.get("crop") and row.get("crop") != filters["crop"]:
            continue
        key = (row.get("season"), row.get("farm"), row.get("crop"))
        item = grouped.setdefault(
            key,
            {
                "season": row.get("season"),
                "farm": row.get("farm"),
                "crop": row.get("crop"),
                "cost": 0,
                "yield": 0,
                "revenue": 0,
                "area": 0,
            },
        )
        item["cost"] += row.get("total_cost") or 0
        item["yield"] += row.get("total_yield") or 0
        item["revenue"] += row.get("total_revenue") or 0
        item["area"] += row.get("total_area") or 0
    season_starts = {
        row.name: row.start_date
        for row in frappe.get_all("Crop Season", fields=["name", "start_date"], ignore_permissions=True)
    }
    rows = []
    for item in grouped.values():
        revenue = item["revenue"]
        profit = revenue - item["cost"]
        rows.append(
            {
                "season": item["season"],
                "start_date": season_starts.get(item["season"]),
                "farm": item["farm"],
                "crop": item["crop"],
                "cost_per_ha": round(item["cost"] / item["area"], 2) if item["area"] else 0,
                "cost_per_kg": round(item["cost"] / item["yield"], 2) if item["yield"] else 0,
                "profit_margin": round((profit / revenue) * 100, 2) if revenue else 0,
            }
        )
    rows.sort(key=lambda r: (str(r.get("start_date") or ""), r.get("farm") or ""))
    return rows


def get_chart(filters):
    rows = get_data(filters)
    if not rows:
        return None
    return {
        "data": {
            "labels": [str(r.get("start_date") or r.get("season")) for r in rows],
            "datasets": [
                {"name": _("Cost / Ha"), "values": [r.get("cost_per_ha") or 0 for r in rows]},
                {"name": _("Cost / Kg"), "values": [r.get("cost_per_kg") or 0 for r in rows]},
            ],
        },
        "type": "line",
        "height": 300,
    }