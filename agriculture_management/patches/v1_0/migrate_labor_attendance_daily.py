# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Backfill absensi harian dari data lama (per jam) bila kolom lama masih ada."""

import frappe


def execute():
    if not frappe.db.has_column("Labor Attendance", "hours_worked"):
        return

    frappe.db.sql(
        """
        UPDATE `tabLabor Attendance`
        SET days_worked = CASE
                WHEN status = 'Absent' THEN 0
                WHEN IFNULL(hours_worked, 0) > 0 THEN ROUND(hours_worked / 8, 2)
                ELSE 1
            END
        WHERE IFNULL(days_worked, 0) = 0
        """
    )

    if frappe.db.has_column("Labor Attendance", "wage_rate"):
        frappe.db.sql(
            """
            UPDATE `tabLabor Attendance`
            SET daily_wage_rate = COALESCE(NULLIF(daily_wage_rate, 0), wage_rate * 8)
            WHERE IFNULL(daily_wage_rate, 0) = 0
            """
        )

    if frappe.db.has_column("Labor Attendance", "planting_record") is False and frappe.db.has_column(
        "Labor Attendance", "activity"
    ):
        frappe.db.sql(
            """update `tabLabor Attendance`
               set planting_record = activity
               where ifnull(planting_record, '') = '' and ifnull(activity, '') != ''"""
        )

    frappe.clear_cache()