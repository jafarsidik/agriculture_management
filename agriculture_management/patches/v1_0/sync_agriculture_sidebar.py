# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Pastikan Sidebar standar Agriculture Management tersinkron dengan file JSON.

`bench migrate` biasanya mengimpor Sidebar standar. Bila site punya layer
`Custom Sidebar` lama, layer itu bisa menutupi perubahan. Patch ini mereset layer
tersebut lalu memaksa impor file sidebar terbaru.
"""

import os

import frappe


def execute():
    try:
        from frappe.desk.doctype.custom_sidebar.custom_sidebar import reset_to_standard

        reset_to_standard(module="Agriculture Management")
    except Exception:
        frappe.log_error(frappe.get_traceback(), "reset Custom Sidebar Agriculture gagal")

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