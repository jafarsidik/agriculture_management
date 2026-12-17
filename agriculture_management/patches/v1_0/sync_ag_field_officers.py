# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Backfill: buat profil AG Field Officer untuk Employee yang sudah ditandai AG Field Officer."""

import frappe

from agriculture_management.employee_hooks import resync_field_officers


def execute():
    try:
        resync_field_officers()
    except Exception:
        # Biarkan migrate lanjut; kesalahan spesifik tercatat untuk diperiksa.
        frappe.log_error(frappe.get_traceback(), "sync_ag_field_officers failed")
