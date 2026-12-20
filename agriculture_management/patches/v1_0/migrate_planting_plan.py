# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Pindahkan seluruh rencana & aktivitas lama ke Planting Record.

- Rencana Kegiatan -> child Planting Activity (di Planting Record)
- Farm Activity -> child Planting Activity + child Worker/Input/Equipment
- Child lama Planting Worker / Planting Input -> Activity Worker / Activity Input
- Field lama seed_source/seed_qty/seed_cost -> Activity Input

Setelah migrasi, DocType lama dihapus agar tidak ada duplikasi.
"""

import frappe
from frappe.utils import cstr, flt


def _table_exists(doctype):
    try:
        return frappe.db.table_exists(doctype)
    except Exception:
        return False


def _notes(marker, text):
    text = cstr(text).strip()
    return f"{marker} {text}".strip()


def _find_planting(farm_plot=None, season=None, planting_record=None):
    if planting_record and frappe.db.exists("Planting Record", planting_record):
        return planting_record
    filters = {}
    if farm_plot:
        filters["farm_plot"] = farm_plot
    if season:
        filters["season"] = season
    if not filters:
        return None
    rows = frappe.get_all(
        "Planting Record",
        filters=filters,
        pluck="name",
        order_by="planting_date desc",
        limit_page_length=1,
        ignore_permissions=True,
    )
    return rows[0] if rows else None


def _add_activity(planting, activity_type, planned_date, status, actual_date=None,
                  worker=None, notes=None, attachment=None):
    marker = notes or ""
    if marker and frappe.db.exists(
        "Planting Activity", {"parent": planting, "notes": ["like", f"%{marker}%"]}
    ):
        return
    frappe.get_doc(
        {
            "doctype": "Planting Activity",
            "parent": planting,
            "parenttype": "Planting Record",
            "parentfield": "activity_plan",
            "activity_type": activity_type,
            "planned_date": planned_date,
            "status": status,
            "actual_date": actual_date,
            "worker": worker,
            "attachment": attachment,
            "notes": notes,
        }
    ).insert(ignore_permissions=True, ignore_mandatory=True)


def _add_input(planting, input_item, quantity, unit, rate, total_amount, input_type=None,
               aggregate=False):
    if not input_item:
        return
    existing = frappe.db.sql(
        """select name, quantity, total_amount from `tabActivity Input`
           where parent=%s and parentfield='inputs' and input_item=%s limit 1""",
        (planting, input_item),
        as_dict=True,
    )
    if existing:
        if not aggregate:
            return
        current = existing[0]
        new_quantity = flt(current.quantity) + flt(quantity)
        new_total = flt(current.total_amount) + flt(total_amount)
        frappe.db.set_value(
            "Activity Input",
            current.name,
            {
                "quantity": new_quantity,
                "total_amount": new_total,
                "rate": (new_total / new_quantity) if new_quantity else flt(rate),
            },
            update_modified=False,
        )
        return
    frappe.get_doc(
        {
            "doctype": "Activity Input",
            "parent": planting,
            "parenttype": "Planting Record",
            "parentfield": "inputs",
            "input_item": input_item,
            "input_type": input_type,
            "quantity": quantity,
            "unit": unit,
            "rate": rate,
            "total_amount": total_amount,
        }
    ).insert(ignore_permissions=True, ignore_mandatory=True)


def _migrate_legacy_seed_fields():
    if not frappe.db.has_column("Planting Record", "seed_source"):
        return
    rows = frappe.db.sql(
        """select name, seed_source, seed_qty, seed_cost
           from `tabPlanting Record`
           where ifnull(seed_source, '') != ''""",
        as_dict=True,
    )
    for row in rows:
        defaults = (
            frappe.db.get_value(
                "Farm Input",
                row.seed_source,
                ["default_uom", "unit_price", "input_type"],
                as_dict=True,
            )
            or frappe._dict()
        )
        quantity = flt(row.seed_qty)
        cost = flt(row.seed_cost)
        rate = (cost / quantity) if quantity else flt(defaults.unit_price)
        _add_input(
            row.name,
            row.seed_source,
            quantity,
            defaults.default_uom,
            rate,
            cost or (quantity * rate),
            defaults.input_type,
        )


def _migrate_old_planting_children():
    if _table_exists("Planting Worker"):
        for row in frappe.db.sql(
            """select parent, worker, role, planned_hours, wage_rate, estimated_wage
               from `tabPlanting Worker` where parenttype='Planting Record'""",
            as_dict=True,
        ):
            frappe.get_doc(
                {
                    "doctype": "Activity Worker",
                    "parent": row.parent,
                    "parenttype": "Planting Record",
                    "parentfield": "workers",
                    "worker": row.worker,
                    "role": row.role or "General",
                    "hours_worked": flt(row.planned_hours),
                    "wage_rate": flt(row.wage_rate),
                    "total_wage": flt(row.estimated_wage),
                }
            ).insert(ignore_permissions=True, ignore_mandatory=True)

    if _table_exists("Planting Input"):
        for row in frappe.db.sql(
            """select parent, input_item, quantity, unit, unit_price, estimated_cost
               from `tabPlanting Input` where parenttype='Planting Record'""",
            as_dict=True,
        ):
            defaults = (
                frappe.db.get_value(
                    "Farm Input", row.input_item, ["input_type"], as_dict=True
                )
                or frappe._dict()
            )
            _add_input(
                row.parent,
                row.input_item,
                flt(row.quantity),
                row.unit,
                flt(row.unit_price),
                flt(row.estimated_cost),
                defaults.input_type,
            )


def _migrate_rencana_kegiatan():
    if not _table_exists("Rencana Kegiatan"):
        return 0
    skipped = 0
    for row in frappe.db.sql(
        """select name, farm_plot, season, planting_record, activity_type,
                  planned_date, status, actual_date, notes
           from `tabRencana Kegiatan`""",
        as_dict=True,
    ):
        planting = _find_planting(row.farm_plot, row.season, row.planting_record)
        if not planting or not row.activity_type:
            skipped += 1
            continue
        status = {"Selesai": "Selesai", "Dibatalkan": "Dibatalkan"}.get(
            cstr(row.status), "Rencana"
        )
        _add_activity(
            planting,
            row.activity_type,
            row.planned_date,
            status,
            row.actual_date,
            notes=_notes(f"[RKN:{row.name}]", row.notes),
        )
    return skipped


def _migrate_farm_activity():
    if not _table_exists("Farm Activity"):
        return 0
    skipped = 0
    for row in frappe.db.sql(
        """select name, farm_plot, season, planting_record, activity_type,
                  activity_date, status, notes, attachment
           from `tabFarm Activity`""",
        as_dict=True,
    ):
        planting = _find_planting(row.farm_plot, row.season, row.planting_record)
        if not planting or not row.activity_type:
            skipped += 1
            continue
        status = {
            "Completed": "Selesai",
            "Cancelled": "Dibatalkan",
        }.get(cstr(row.status), "Rencana")
        worker = None
        workers = frappe.db.sql(
            """select worker from `tabActivity Worker`
               where parent=%s and parenttype='Farm Activity' limit 1""",
            row.name,
            as_dict=True,
        )
        if workers:
            worker = workers[0].worker
        _add_activity(
            planting,
            row.activity_type,
            row.activity_date,
            status,
            row.activity_date if status == "Selesai" else None,
            worker=worker,
            notes=_notes(f"[FA:{row.name}]", row.notes),
            attachment=row.attachment,
        )

        for child in frappe.db.sql(
            """select worker, role, hours_worked, wage_rate, overtime_hours,
                      overtime_rate, total_wage
               from `tabActivity Worker`
               where parent=%s and parenttype='Farm Activity'""",
            row.name,
            as_dict=True,
        ):
            frappe.get_doc(
                {
                    "doctype": "Activity Worker",
                    "parent": planting,
                    "parenttype": "Planting Record",
                    "parentfield": "workers",
                    "worker": child.worker,
                    "role": child.role or "General",
                    "hours_worked": flt(child.hours_worked),
                    "wage_rate": flt(child.wage_rate),
                    "overtime_hours": flt(child.overtime_hours),
                    "overtime_rate": flt(child.overtime_rate),
                    "total_wage": flt(child.total_wage),
                }
            ).insert(ignore_permissions=True, ignore_mandatory=True)

        for child in frappe.db.sql(
            """select input_item, quantity, unit, rate, total_amount
               from `tabActivity Input`
               where parent=%s and parenttype='Farm Activity'""",
            row.name,
            as_dict=True,
        ):
            defaults = (
                frappe.db.get_value(
                    "Farm Input", child.input_item, ["input_type"], as_dict=True
                )
                or frappe._dict()
            )
            _add_input(
                planting,
                child.input_item,
                flt(child.quantity),
                child.unit,
                flt(child.rate),
                flt(child.total_amount),
                defaults.input_type,
                aggregate=True,
            )

        for child in frappe.db.sql(
            """select equipment, usage_hours, fuel_used, fuel_cost, usage_cost, notes
               from `tabActivity Equipment`
               where parent=%s and parenttype='Farm Activity'""",
            row.name,
            as_dict=True,
        ):
            frappe.get_doc(
                {
                    "doctype": "Activity Equipment",
                    "parent": planting,
                    "parenttype": "Planting Record",
                    "parentfield": "equipment",
                    "equipment": child.equipment,
                    "usage_hours": flt(child.usage_hours),
                    "fuel_used": flt(child.fuel_used),
                    "fuel_cost": flt(child.fuel_cost),
                    "usage_cost": flt(child.usage_cost),
                    "notes": child.notes,
                }
            ).insert(ignore_permissions=True, ignore_mandatory=True)
    return skipped


def _rename_equipment_maintenance_column():
    if frappe.db.has_column("Equipment Maintenance", "farm_activity"):
        if frappe.db.has_column("Equipment Maintenance", "planting_record"):
            frappe.db.sql(
                """update `tabEquipment Maintenance`
                   set planting_record = farm_activity
                   where ifnull(planting_record, '') = ''
                     and ifnull(farm_activity, '') != ''"""
            )
        else:
            frappe.db.rename_column("Equipment Maintenance", "farm_activity", "planting_record")


def _delete_legacy(skip=()):
    skip = set(skip)
    if "Rencana Kegiatan" not in skip and _table_exists("ToDo"):
        frappe.db.delete("ToDo", {"reference_type": "Rencana Kegiatan"})

    # Bersihkan sisa child rows yang masih menunjuk Farm Activity (hanya bila aman).
    if "Farm Activity" not in skip:
        for doctype in ("Activity Worker", "Activity Input", "Activity Equipment"):
            if _table_exists(doctype):
                frappe.db.delete(doctype, {"parenttype": "Farm Activity"})

    for doctype in ("Rencana Kegiatan", "Farm Activity", "Planting Worker", "Planting Input"):
        if doctype in skip:
            continue
        if frappe.db.exists("DocType", doctype):
            try:
                frappe.delete_doc("DocType", doctype, force=True, ignore_permissions=True)
            except Exception:
                frappe.log_error(frappe.get_traceback(), f"hapus DocType {doctype} gagal")

    for report in (
        "AG Field Officer Tasks",
        "Tasks by Officer",
        "Farm Activity Cost",
        "Input Usage and Cost",
        "Worker Productivity",
    ):
        if frappe.db.exists("Report", report):
            try:
                frappe.delete_doc("Report", report, force=True, ignore_permissions=True)
            except Exception:
                frappe.log_error(frappe.get_traceback(), f"hapus Report {report} gagal")


def execute():
    _migrate_legacy_seed_fields()
    _migrate_old_planting_children()
    skipped_rkn = _migrate_rencana_kegiatan()
    skipped_fa = _migrate_farm_activity()
    _rename_equipment_maintenance_column()

    skip = set()
    if skipped_rkn:
        skip.add("Rencana Kegiatan")
        frappe.log_error(
            f"{skipped_rkn} Rencana Kegiatan tidak punya Planting Record; "
            "DocType tidak dihapus agar data tidak hilang.",
            "migrate_planting_plan",
        )
    if skipped_fa:
        skip.add("Farm Activity")
        frappe.log_error(
            f"{skipped_fa} Farm Activity tidak punya Planting Record; "
            "DocType tidak dihapus agar data tidak hilang.",
            "migrate_planting_plan",
        )

    _delete_legacy(skip)
    frappe.clear_cache()