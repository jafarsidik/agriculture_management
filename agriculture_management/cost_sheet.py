# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Perhitungan Cost Sheet langsung dari Planting Record & dokumen sumber.

Hierarki: Farm -> Farm Plot -> Planting Record.
Sumber: Planting Activity (biaya aktivitas), Equipment Maintenance, Farm Expense,
Harvest Record, dan Farm Sales Line (via Harvest Record).
"""

import frappe
from frappe.utils import flt

from agriculture_management.activity_costs import get_activity_costs


def _flag(value, default=1):
    if value in (None, ""):
        return bool(default)
    if isinstance(value, str):
        return value.strip().lower() not in ("0", "false", "no", "")
    return bool(value)


def _docstatus_cond(alias, include_draft):
    return f"{alias}.docstatus < 2" if include_draft else f"{alias}.docstatus = 1"


def _group(sql, names):
    if not names:
        return {}
    rows = frappe.db.sql(sql, {"names": tuple(names)}, as_dict=True)
    return {row["parent"]: flt(row["total"]) for row in rows}


def _activity_cost_map(names):
    if not names:
        return {}
    rows = frappe.db.sql(
        """select pa.parent,
                  sum(case when pa.cost_type = 'Tenaga Kerja' then ifnull(pa.total_cost, 0) else 0 end) as labor_cost,
                  sum(case when pa.cost_type = 'Input' then ifnull(pa.total_cost, 0) else 0 end) as input_cost,
                  sum(case when pa.cost_type = 'Alat' then ifnull(pa.total_cost, 0) else 0 end) as equipment_cost,
                  sum(case when pa.cost_type = 'Kontraktor & Lainnya' then ifnull(pa.total_cost, 0) else 0 end) as other_cost
           from `tabPlanting Activity` pa
           where pa.parent in %(names)s and pa.parenttype = 'Planting Record'
           group by pa.parent""",
        {"names": tuple(names)},
        as_dict=True,
    )
    return {row["parent"]: row for row in rows}


def _label_map(doctype, names, field):
    if not names:
        return {}
    rows = frappe.get_all(
        doctype,
        filters={"name": ["in", list(names)]},
        fields=["name", field],
        ignore_permissions=True,
    )
    return {row["name"]: row.get(field) for row in rows}


def get_cost_sheet(farm=None, farm_plot=None, planting_record=None, season=None, include_draft=1):
    include_draft = _flag(include_draft, 1)
    filters = {}
    if farm:
        filters["farm"] = farm
    if farm_plot:
        filters["farm_plot"] = farm_plot
    if planting_record:
        filters["name"] = planting_record
    if season:
        filters["season"] = season
    filters["docstatus"] = ["!=", 2] if include_draft else 1

    plantings = frappe.get_all(
        "Planting Record",
        filters=filters,
        fields=[
            "name", "farm", "farm_plot", "crop", "season", "planting_date",
            "area_planted", "estimated_yield", "budget", "status", "docstatus",
        ],
        order_by="planting_date desc, name desc",
        ignore_permissions=True,
    )
    names = [row["name"] for row in plantings]
    if not names:
        return {"rows": [], "totals": _totals([]), "activity_costs": []}

    activity_costs = _activity_cost_map(names)
    maintenance = _group(
        f"""select em.planting_record as parent, sum(ifnull(em.maintenance_cost, 0)) as total
            from `tabEquipment Maintenance` em
            where em.planting_record in %(names)s and {_docstatus_cond('em', include_draft)}
            group by em.planting_record""",
        names,
    )
    overhead = _group(
        f"""select fe.planting_record as parent, sum(ifnull(fe.grand_total, 0)) as total
            from `tabFarm Expense` fe
            where fe.planting_record in %(names)s and {_docstatus_cond('fe', include_draft)}
            group by fe.planting_record""",
        names,
    )
    yields = _group(
        f"""select hr.planting_record as parent, sum(ifnull(hr.total_net_weight, 0)) as total
            from `tabHarvest Record` hr
            where hr.planting_record in %(names)s and {_docstatus_cond('hr', include_draft)}
            group by hr.planting_record""",
        names,
    )
    revenue = _group(
        f"""select hr.planting_record as parent, sum(ifnull(sl.total, 0)) as total
            from `tabFarm Sales Line` sl
            inner join `tabFarm Sales Order` so on so.name = sl.parent
            inner join `tabHarvest Record` hr on hr.name = sl.harvest_record
            where hr.planting_record in %(names)s
              and {_docstatus_cond('so', include_draft)}
              and {_docstatus_cond('hr', include_draft)}
            group by hr.planting_record""",
        names,
    )

    farm_names = _label_map("Farm", {p["farm"] for p in plantings if p["farm"]}, "farm_name")
    plot_names = _label_map("Farm Plot", {p["farm_plot"] for p in plantings if p["farm_plot"]}, "plot_name")
    crop_names = _label_map("Crop", {p["crop"] for p in plantings if p["crop"]}, "crop_name")
    season_names = _label_map("Crop Season", {p["season"] for p in plantings if p["season"]}, "season_name")

    rows = []
    for p in plantings:
        name = p["name"]
        area = flt(p.get("area_planted"))
        activity_row = activity_costs.get(name) or {}
        labor_cost = flt(activity_row.get("labor_cost"))
        input_cost = flt(activity_row.get("input_cost"))
        equipment_cost = flt(activity_row.get("equipment_cost"))
        maintenance_cost = flt(maintenance.get(name))
        overhead_cost = flt(overhead.get(name)) + flt(activity_row.get("other_cost"))
        total_cost = labor_cost + input_cost + equipment_cost + maintenance_cost + overhead_cost
        total_yield = flt(yields.get(name))
        total_revenue = flt(revenue.get(name))
        gross_profit = total_revenue - total_cost
        budget = flt(p.get("budget"))
        row = {
            "name": name,
            "planting_record": name,
            "season": p.get("season"),
            "season_name": season_names.get(p.get("season")) or p.get("season"),
            "farm": p.get("farm"),
            "farm_name": farm_names.get(p.get("farm")) or p.get("farm"),
            "farm_plot": p.get("farm_plot"),
            "plot_name": plot_names.get(p.get("farm_plot")) or p.get("farm_plot"),
            "crop": p.get("crop"),
            "crop_name": crop_names.get(p.get("crop")) or p.get("crop"),
            "planting_date": p.get("planting_date"),
            "status": p.get("status"),
            "docstatus": p.get("docstatus"),
            "total_area": area,
            "area_planted": area,
            "labor_cost": labor_cost,
            "input_cost": input_cost,
            "equipment_cost": equipment_cost,
            "maintenance_cost": maintenance_cost,
            "overhead_cost": overhead_cost,
            "total_cost": total_cost,
            "total_yield": total_yield,
            "total_revenue": total_revenue,
            "budget": budget,
            "gross_profit": gross_profit,
            "cost_per_ha": round(total_cost / area, 2) if area else 0,
            "cost_per_kg": round(total_cost / total_yield, 2) if total_yield else 0,
            "revenue_per_ha": round(total_revenue / area, 2) if area else 0,
            "profit_per_ha": round(gross_profit / area, 2) if area else 0,
            "yield_per_ha": round(total_yield / area, 2) if area else 0,
            "profit_margin": round((gross_profit / total_revenue) * 100, 2) if total_revenue else 0,
            "roi": round((gross_profit / total_cost) * 100, 2) if total_cost else 0,
            "budget_variance": round(budget - total_cost, 2),
            "budget_used_pct": round((total_cost / budget) * 100, 2) if budget else 0,
        }
        rows.append(row)

    return {
        "rows": rows,
        "totals": _totals(rows),
        "activity_costs": get_activity_costs(names, include_draft=include_draft),
    }


def _totals(rows):
    def total(key):
        return sum(flt(row.get(key)) for row in rows)

    area = total("total_area")
    total_cost = total("total_cost")
    total_yield = total("total_yield")
    total_revenue = total("total_revenue")
    gross_profit = total_revenue - total_cost
    budget = total("budget")
    return {
        "count": len(rows),
        "total_area": area,
        "labor_cost": total("labor_cost"),
        "input_cost": total("input_cost"),
        "equipment_cost": total("equipment_cost"),
        "maintenance_cost": total("maintenance_cost"),
        "overhead_cost": total("overhead_cost"),
        "total_cost": total_cost,
        "total_yield": total_yield,
        "total_revenue": total_revenue,
        "budget": budget,
        "gross_profit": gross_profit,
        "cost_per_ha": round(total_cost / area, 2) if area else 0,
        "cost_per_kg": round(total_cost / total_yield, 2) if total_yield else 0,
        "revenue_per_ha": round(total_revenue / area, 2) if area else 0,
        "profit_per_ha": round(gross_profit / area, 2) if area else 0,
        "yield_per_ha": round(total_yield / area, 2) if area else 0,
        "profit_margin": round((gross_profit / total_revenue) * 100, 2) if total_revenue else 0,
        "roi": round((gross_profit / total_cost) * 100, 2) if total_cost else 0,
        "budget_variance": round(budget - total_cost, 2),
        "budget_used_pct": round((total_cost / budget) * 100, 2) if budget else 0,
    }


@frappe.whitelist()
def get_cost_sheet_data(farm=None, farm_plot=None, planting_record=None, season=None, include_draft=1):
    return get_cost_sheet(
        farm=farm or None,
        farm_plot=farm_plot or None,
        planting_record=planting_record or None,
        season=season or None,
        include_draft=include_draft,
    )