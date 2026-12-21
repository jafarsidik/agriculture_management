# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Helper biaya aktivitas dan rollup per Aktivitas (Farm Activity Type).

Sumber biaya aktivitas ada di baris Planting Activity (kolom cost_type dan
field rinciannya). Farm Expense yang ditautkan ke activity_type serta
Equipment Maintenance tetap dihitung di Cost Sheet.
"""

import frappe
from frappe.utils import flt

COST_TYPES = ("Tenaga Kerja", "Input", "Alat", "Kontraktor & Lainnya")


def compute_activity_costs(row):
    """Hitung total upah/input/alat dan total biaya satu baris aktivitas."""
    cost_type = row.get("cost_type") or ""
    total_wage = 0.0
    total_amount = 0.0
    usage_cost = 0.0
    if cost_type == "Tenaga Kerja":
        wage_rate = flt(row.get("wage_rate"))
        total_wage = flt(row.get("hours_worked")) * wage_rate
        total_wage += flt(row.get("overtime_hours")) * flt(
            row.get("overtime_rate") or wage_rate
        )
        total_cost = total_wage
    elif cost_type == "Input":
        total_amount = flt(row.get("quantity")) * flt(row.get("rate"))
        total_cost = total_amount
    elif cost_type == "Alat":
        usage_cost = flt(row.get("usage_hours")) * flt(row.get("usage_rate"))
        total_cost = usage_cost + flt(row.get("fuel_cost"))
    elif cost_type == "Kontraktor & Lainnya":
        total_cost = flt(row.get("amount"))
    else:
        total_cost = 0.0
    return {
        "total_wage": round(total_wage, 2),
        "total_amount": round(total_amount, 2),
        "usage_cost": round(usage_cost, 2),
        "total_cost": round(total_cost, 2),
    }


def _docstatus_cond(alias, include_draft):
    return f"{alias}.docstatus < 2" if include_draft else f"{alias}.docstatus = 1"


def _activity_map(rows):
    return {row["activity_type"]: flt(row["total"]) for row in rows if row.get("activity_type")}


def _blank_total(sql, names):
    rows = frappe.db.sql(sql, {"names": tuple(names)}, as_dict=True)
    return flt(rows[0]["total"]) if rows else 0


def get_activity_costs(planting_names, include_draft=1):
    """Kembalikan baris biaya per aktivitas untuk planting yang dipilih.

    Kolom: activity_type, activity_name, planned_cost, actual_cost, variance.
    Baris terakhir "Belum dialokasikan" muncul bila ada biaya tanpa aktivitas.
    """
    names = [name for name in (planting_names or []) if name]
    if not names:
        return []
    if isinstance(include_draft, str):
        include_draft = include_draft.strip().lower() not in ("0", "false", "no", "")

    params = {"names": tuple(names)}
    planned = _activity_map(
        frappe.db.sql(
            """select activity_type, sum(ifnull(planned_cost, 0)) as total
               from `tabPlanting Activity`
               where parent in %(names)s and parenttype = 'Planting Record'
                 and ifnull(activity_type, '') != ''
               group by activity_type""",
            params,
            as_dict=True,
        )
    )
    activity_actual = _activity_map(
        frappe.db.sql(
            """select activity_type, sum(ifnull(total_cost, 0)) as total
               from `tabPlanting Activity`
               where parent in %(names)s and parenttype = 'Planting Record'
                 and ifnull(activity_type, '') != ''
               group by activity_type""",
            params,
            as_dict=True,
        )
    )
    expense_actual = _activity_map(
        frappe.db.sql(
            f"""select activity_type, sum(ifnull(grand_total, 0)) as total
                from `tabFarm Expense`
                where planting_record in %(names)s
                  and ifnull(activity_type, '') != ''
                  and {_docstatus_cond('`tabFarm Expense`', include_draft)}
                group by activity_type""",
            params,
            as_dict=True,
        )
    )

    unallocated = (
        _blank_total(
            """select sum(ifnull(total_cost, 0)) as total
               from `tabPlanting Activity`
               where parent in %(names)s and parenttype = 'Planting Record'
                 and ifnull(activity_type, '') = ''""",
            names,
        )
        + _blank_total(
            f"""select sum(ifnull(grand_total, 0)) as total
                from `tabFarm Expense`
                where planting_record in %(names)s
                  and ifnull(activity_type, '') = ''
                  and {_docstatus_cond('`tabFarm Expense`', include_draft)}""",
            names,
        )
        + _blank_total(
            f"""select sum(ifnull(maintenance_cost, 0)) as total
                from `tabEquipment Maintenance`
                where planting_record in %(names)s
                  and {_docstatus_cond('`tabEquipment Maintenance`', include_draft)}""",
            names,
        )
    )

    keys = set(planned) | set(activity_actual) | set(expense_actual)
    names_map = {}
    if keys:
        names_map = {
            row["name"]: row.get("activity_name") or row["name"]
            for row in frappe.get_all(
                "Farm Activity Type",
                filters={"name": ["in", list(keys)]},
                fields=["name", "activity_name"],
                ignore_permissions=True,
            )
        }

    rows = []
    for key in keys:
        plan = flt(planned.get(key))
        actual = flt(activity_actual.get(key)) + flt(expense_actual.get(key))
        rows.append(
            {
                "activity_type": key,
                "activity_name": names_map.get(key) or key,
                "planned_cost": round(plan, 2),
                "actual_cost": round(actual, 2),
                "variance": round(actual - plan, 2),
                "is_unallocated": 0,
            }
        )
    rows.sort(key=lambda row: (row["activity_name"] or "").lower())

    if flt(unallocated):
        rows.append(
            {
                "activity_type": None,
                "activity_name": "Belum dialokasikan",
                "planned_cost": 0.0,
                "actual_cost": round(flt(unallocated), 2),
                "variance": round(flt(unallocated), 2),
                "is_unallocated": 1,
            }
        )
    return rows
