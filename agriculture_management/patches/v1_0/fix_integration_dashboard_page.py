# Copyright (c) 2026, Jafar Sidik and Contributors
# For license information, please see license.txt

"""Point the standard Page `integration-dashboard` at its new module.

The Page was moved from `Agriculture Management` to `Agriculture Integration`.
A stale DB row keeps `module = "Agriculture Management"`, so `Page.load_assets()`
looks for the old folder and raises FileNotFoundError. This patch reloads the
standard page (forcing the new module) and fixes the module field directly.
"""

import frappe

PAGE_NAME = "integration-dashboard"
MODULE = "Agriculture Integration"


def execute():
    try:
        frappe.reload_doc(MODULE, "page", "integration_dashboard", force=True)
    except Exception:  # noqa: BLE001
        frappe.log_error(frappe.get_traceback(), "reload integration-dashboard page failed")

    if frappe.db.exists("Page", PAGE_NAME):
        frappe.db.set_value("Page", PAGE_NAME, "module", MODULE)

    frappe.clear_cache(doctype="Page")