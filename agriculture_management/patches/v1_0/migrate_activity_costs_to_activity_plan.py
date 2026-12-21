# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Pindahkan biaya dari tabel Worker/Input/Equipment ke baris Planting Activity."""

import frappe
from frappe.utils import flt, today

from agriculture_management.activity_costs import compute_activity_costs


def _fallback_activity_type():
    name = frappe.db.get_value("Farm Activity Type", {"activity_category": "Other"}, "name")
    if name:
        return name
    first = frappe.get_all(
        "Farm Activity Type", fields=["name"], limit=1, ignore_permissions=True
    )
    if first:
        return first[0].name
    doc = frappe.get_doc(
        {
            "doctype": "Farm Activity Type",
            "activity_name": "Other",
            "activity_category": "Other",
        }
    )
    doc.insert(ignore_permissions=True)
    return doc.name


def _old_rows(doctype, fields):
    if not frappe.db.table_exists(doctype):
        return []
    columns = []
    for field in fields:
        if field == "activity_type" and not frappe.db.has_column(doctype, field):
            columns.append("'' as activity_type")
        else:
            columns.append(field)
    return frappe.db.sql(
        f"""select parent, {', '.join(columns)}
            from `tab{doctype}`
            where parenttype = 'Planting Record'
            order by parent, idx""",
        as_dict=True,
    )


def _refresh_budget(planting_name):
    rows = frappe.get_all(
        "Planting Activity",
        filters={"parent": planting_name, "parenttype": "Planting Record"},
        fields=[
            "cost_type", "hours_worked", "wage_rate", "overtime_hours",
            "overtime_rate", "quantity", "rate", "usage_hours", "usage_rate",
            "fuel_cost", "amount",
        ],
        ignore_permissions=True,
    )
    labor = input_cost = equipment_cost = total = 0
    for row in rows:
        costs = compute_activity_costs(row)
        total += costs["total_cost"]
        if row.get("cost_type") == "Tenaga Kerja":
            labor += costs["total_cost"]
        elif row.get("cost_type") == "Input":
            input_cost += costs["total_cost"]
        elif row.get("cost_type") == "Alat":
            equipment_cost += costs["total_cost"]
    budget = flt(frappe.db.get_value("Planting Record", planting_name, "budget"))
    frappe.db.set_value(
        "Planting Record",
        planting_name,
        {
            "estimated_labor_cost": labor,
            "estimated_input_cost": input_cost,
            "estimated_equipment_cost": equipment_cost,
            "estimated_total_cost": total,
            "budget_remaining": budget - total,
        },
        update_modified=False,
    )


def execute():
    plantings = {
        row.name: row
        for row in frappe.get_all(
            "Planting Record",
            fields=["name", "planting_date"],
            ignore_permissions=True,
        )
    }
    if not plantings:
        return

    fallback_type = _fallback_activity_type()
    next_idx = {}
    first_by_type = {}
    for name in plantings:
        existing = frappe.get_all(
            "Planting Activity",
            filters={"parent": name, "parenttype": "Planting Record"},
            fields=["activity_type", "planned_date", "actual_date", "status", "idx"],
            ignore_permissions=True,
        )
        next_idx[name] = max([int(row.idx or 0) for row in existing] or [0]) + 1
        for row in existing:
            if row.activity_type and row.activity_type not in first_by_type.setdefault(name, {}):
                first_by_type[name][row.activity_type] = row

    affected = set()

    def add_row(planting_name, activity_type, cost_type, values):
        planting = plantings.get(planting_name)
        if not planting:
            return
        activity_type = activity_type or fallback_type
        match = first_by_type.get(planting_name, {}).get(activity_type)
        data = {
            "doctype": "Planting Activity",
            "parent": planting_name,
            "parenttype": "Planting Record",
            "parentfield": "activity_plan",
            "idx": next_idx[planting_name],
            "activity_type": activity_type,
            "planned_date": (match.planned_date if match else None)
            or planting.planting_date
            or today(),
            "status": (match.status if match else None) or "Selesai",
            "actual_date": match.actual_date if match else None,
            "cost_type": cost_type,
        }
        data.update(values)
        fallback_total = flt(data.get("total_cost"))
        costs = compute_activity_costs(data)
        if costs["total_cost"] or not fallback_total:
            data.update(costs)
        frappe.get_doc(data).db_insert()
        next_idx[planting_name] += 1
        affected.add(planting_name)

    for row in _old_rows(
        "Activity Worker",
        [
            "activity_type", "worker", "role", "hours_worked", "wage_rate",
            "overtime_hours", "overtime_rate", "total_wage",
        ],
    ):
        old_total = flt(row.get("total_wage"))
        values = {
            "worker": row.get("worker"),
            "role": row.get("role") or "General",
            "hours_worked": flt(row.get("hours_worked")),
            "wage_rate": flt(row.get("wage_rate")),
            "overtime_hours": flt(row.get("overtime_hours")),
            "overtime_rate": flt(row.get("overtime_rate")),
        }
        costs = compute_activity_costs({**values, "cost_type": "Tenaga Kerja"})
        if costs["total_cost"] == 0 and old_total:
            values["total_wage"] = old_total
            values["total_cost"] = old_total
        add_row(row.parent, row.get("activity_type"), "Tenaga Kerja", values)

    for row in _old_rows(
        "Activity Input",
        [
            "activity_type", "input_item", "input_type", "quantity", "unit",
            "total_amount", "batch_no", "expiry_date", "rate",
        ],
    ):
        old_total = flt(row.get("total_amount"))
        values = {
            "input_item": row.get("input_item"),
            "input_type": row.get("input_type"),
            "quantity": flt(row.get("quantity")),
            "unit": row.get("unit"),
            "rate": flt(row.get("rate")),
            "batch_no": row.get("batch_no"),
            "expiry_date": row.get("expiry_date"),
        }
        costs = compute_activity_costs({**values, "cost_type": "Input"})
        if costs["total_cost"] == 0 and old_total:
            values["total_amount"] = old_total
            values["total_cost"] = old_total
        add_row(row.parent, row.get("activity_type"), "Input", values)

    for row in _old_rows(
        "Activity Equipment",
        [
            "activity_type", "equipment", "usage_hours", "usage_rate",
            "fuel_used", "fuel_cost", "usage_cost", "notes",
        ],
    ):
        old_total = flt(row.get("usage_cost")) + flt(row.get("fuel_cost"))
        values = {
            "equipment": row.get("equipment"),
            "usage_hours": flt(row.get("usage_hours")),
            "usage_rate": flt(row.get("usage_rate")),
            "fuel_used": flt(row.get("fuel_used")),
            "fuel_cost": flt(row.get("fuel_cost")),
            "notes": row.get("notes"),
        }
        costs = compute_activity_costs({**values, "cost_type": "Alat"})
        if costs["total_cost"] == 0 and old_total:
            values["usage_cost"] = old_total
            values["total_cost"] = old_total
        add_row(row.parent, row.get("activity_type"), "Alat", values)

    for planting_name in affected:
        _refresh_budget(planting_name)

    frappe.clear_cache()
