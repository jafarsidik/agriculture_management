# Budget vs Actual — dihitung langsung dari Planting Record
import frappe
from frappe import _

from agriculture_management.cost_sheet import get_cost_sheet


def execute(filters=None):
    filters = filters or {}
    return get_columns(), get_data(filters), None, None


def get_columns():
    return [
        {"label": _("Season"), "fieldname": "season_name", "fieldtype": "Data", "width": 180},
        {"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 150},
        {"label": _("Budget"), "fieldname": "budget", "fieldtype": "Currency", "width": 130},
        {"label": _("Actual Cost"), "fieldname": "actual_cost", "fieldtype": "Currency", "width": 130},
        {"label": _("Revenue"), "fieldname": "revenue", "fieldtype": "Currency", "width": 130},
        {"label": _("Variance"), "fieldname": "variance", "fieldtype": "Currency", "width": 130},
        {"label": _("Variance %"), "fieldname": "variance_pct", "fieldtype": "Float", "width": 100},
    ]


def get_data(filters):
    cond = []
    params = {}
    if filters.get("farm"):
        cond.append("cs.farm = %(farm)s")
        params["farm"] = filters["farm"]
    rows = frappe.db.sql(
        """
        SELECT cs.name, cs.season_name, cs.farm, cs.budget
        FROM `tabCrop Season` cs
        WHERE """ + (" AND ".join(cond) or "1=1") + """
        ORDER BY cs.start_date DESC
        """,
        params,
        as_dict=True,
    )
    sheet = get_cost_sheet(farm=filters.get("farm"), include_draft=filters.get("include_draft", 1))
    by_season = {}
    for row in sheet["rows"]:
        item = by_season.setdefault(row.get("season"), {"cost": 0, "revenue": 0})
        item["cost"] += row.get("total_cost") or 0
        item["revenue"] += row.get("total_revenue") or 0
    for row in rows:
        actual = by_season.get(row.name, {"cost": 0, "revenue": 0})
        row["actual_cost"] = actual["cost"]
        row["revenue"] = actual["revenue"]
        row["variance"] = (row.actual_cost or 0) - (row.budget or 0)
        row["variance_pct"] = round(((row.variance or 0) / (row.budget or 1)) * 100, 2)
    return rows