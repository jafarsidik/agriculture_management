# Cost Breakdown Analysis — dihitung langsung dari Planting Record
import frappe
from frappe import _

from agriculture_management.cost_sheet import get_cost_sheet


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


def get_data(filters):
    sheet = get_cost_sheet(
        farm=filters.get("farm"),
        season=filters.get("season"),
        include_draft=filters.get("include_draft", 1),
    )
    grouped = {}
    for row in sheet["rows"]:
        key = (row.get("season"), row.get("farm"))
        item = grouped.setdefault(
            key,
            {
                "season": row.get("season"),
                "farm": row.get("farm"),
                "labor_cost": 0,
                "input_cost": 0,
                "equipment_cost": 0,
                "maintenance_cost": 0,
                "overhead_cost": 0,
                "total_cost": 0,
            },
        )
        for field in ("labor_cost", "input_cost", "equipment_cost", "maintenance_cost", "overhead_cost", "total_cost"):
            item[field] += row.get(field) or 0
    return sorted(grouped.values(), key=lambda r: (r.get("season") or "", r.get("farm") or ""))


def get_chart(filters):
    rows = get_data(filters)
    if not rows:
        return None
    return {
        "data": {
            "labels": [f"{r['farm']}" for r in rows],
            "datasets": [
                {"name": _("Labor"), "values": [r["labor_cost"] or 0 for r in rows]},
                {"name": _("Input"), "values": [r["input_cost"] or 0 for r in rows]},
                {"name": _("Equipment"), "values": [r["equipment_cost"] or 0 for r in rows]},
                {"name": _("Maintenance"), "values": [r["maintenance_cost"] or 0 for r in rows]},
                {"name": _("Overhead"), "values": [r["overhead_cost"] or 0 for r in rows]},
            ],
        },
        "type": "bar",
        "barOptions": {"stacked": True},
        "height": 300,
    }