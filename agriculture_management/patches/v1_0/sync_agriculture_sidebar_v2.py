# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Sinkron ulang Sidebar Agriculture Management setelah perubahan menu WebGIS.

Layer `Custom Sidebar` lama dapat menutupi item standar. Patch ini mereset layer
site/user untuk module Agriculture Management lalu memaksa impor file sidebar.
"""

import os

import frappe


def execute():
    try:
        from frappe.desk.doctype.custom_sidebar.custom_sidebar import reset_to_standard

        reset_to_standard(module="Agriculture Management")
    except Exception:
        frappe.log_error(frappe.get_traceback(), "reset Custom Sidebar Agriculture gagal")

    # Bersihkan layer yang masih tersisa (site/user) untuk module ini.
    try:
        if frappe.db.exists("DocType", "Custom Sidebar"):
            frappe.db.delete("Custom Sidebar", {"module": "Agriculture Management"})
    except Exception:
        frappe.log_error(frappe.get_traceback(), "hapus Custom Sidebar Agriculture gagal")

    path = os.path.join(
        frappe.get_app_path("agriculture_management"),
        "agriculture_management",
        "sidebar",
        "agriculture_management",
        "agriculture_management.json",
    )
    if os.path.exists(path):
        try:
            from frappe.modules.import_file import import_file_by_path

            import_file_by_path(path, force=True, ignore_version=True)
        except Exception:
            frappe.log_error(frappe.get_traceback(), "impor Sidebar Agriculture gagal")

    frappe.clear_cache()