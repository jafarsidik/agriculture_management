# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Rollup biaya per Aktivitas (Farm Activity Type).

Sumber biaya tetap satu: Activity Worker, Activity Input, Activity Equipment,
Farm Expense, dan Equipment Maintenance. Baris biaya dapat ditautkan ke
Aktivitas lewat field ``activity_type``; biaya yang belum ditautkan masuk
kelompok "Belum dialokasikan".
"""

import frappe
from frappe.utils import flt


def _docstatus_cond(alias, include_draft):
    return f"{alias}.docstatus < 2" if include_draft else f"{alias}.docstatus = 1"


def _activity_map(rows):
    return {row["activity_type"]: flt(row["total"]) for row in rows if row.get("activity_type")}


def _group_by_activity(sql, names):
    return _activity_map(
        frappe.db.sql(sql, {"names": tuple(names)}, as_dict=True)
    )


def _blank_activity_total(sql, names):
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
    labor = _group_by_activity(
        """select activity_type, sum(ifnull(total_wage, 0)) as total
           from `tabActivity Worker`
           where parent in %(names)s and parenttype = 'Planting Record'
             and ifnull(activity_type, '') != ''
           group by activity_type""",
        names,
    )
    inputs = _group_by_activity(
        """select activity_type, sum(ifnull(total_amount, 0)) as total
           from `tabActivity Input`
           where parent in %(names)s and parenttype = 'Planting Record'
             and ifnull(activity_type, '') != ''
           group by activity_type""",
        names,
    )
    equipment = _group_by_activity(
        """select activity_type,
                  sum(ifnull(usage_cost, 0) + ifnull(fuel_cost, 0)) as total
           from `tabActivity Equipment`
           where parent in %(names)s and parenttype = 'Planting Record'
             and ifnull(activity_type, '') != ''
           group by activity_type""",
        names,
    )
    other = _group_by_activity(
        f"""select activity_type, sum(ifnull(grand_total, 0)) as total
            from `tabFarm Expense`
            where planting_record in %(names)s
              and ifnull(activity_type, '') != ''
              and {_docstatus_cond('`tabFarm Expense`', include_draft)}
            group by activity_type""",
        names,
    )

    unallocated = (
        _blank_activity_total(
            """select sum(ifnull(total_wage, 0)) as total
               from `tabActivity Worker`
               where parent in %(names)s and parenttype = 'Planting Record'
                 and ifnull(activity_type, '') = ''""",
            names,
        )
        + _blank_activity_total(
            """select sum(ifnull(total_amount, 0)) as total
               from `tabActivity Input`
               where parent in %(names)s and parenttype = 'Planting Record'
                 and ifnull(activity_type, '') = ''""",
            names,
        )
        + _blank_activity_total(
            """select sum(ifnull(usage_cost, 0) + ifnull(fuel_cost, 0)) as total
               from `tabActivity Equipment`
               where parent in %(names)s and parenttype = 'Planting Record'
                 and ifnull(activity_type, '') = ''""",
            names,
        )
        + _blank_activity_total(
            f"""select sum(ifnull(grand_total, 0)) as total
                from `tabFarm Expense`
                where planting_record in %(names)s
                  and ifnull(activity_type, '') = ''
                  and {_docstatus_cond('`tabFarm Expense`', include_draft)}""",
            names,
        )
        + _blank_activity_total(
            f"""select sum(ifnull(maintenance_cost, 0)) as total
                from `tabEquipment Maintenance`
                where planting_record in %(names)s
                  and {_docstatus_cond('`tabEquipment Maintenance`', include_draft)}""",
            names,
        )
    )

    keys = set(planned) | set(labor) | set(inputs) | set(equipment) | set(other)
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
        actual = (
            flt(labor.get(key))
            + flt(inputs.get(key))
            + flt(equipment.get(key))
            + flt(other.get(key))
        )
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
