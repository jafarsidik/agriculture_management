# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class AgricultureSettings(Document):
    def on_update(self):
        self._sync_erpnext_rules()

    def _sync_erpnext_rules(self):
        """Satu checkbox ERPNext mengaktifkan/menonaktifkan semua rule ERPNext."""
        if not frappe.db.exists("DocType", "Integration Configuration"):
            return
        enabled = 1 if self.get("enable_erpnext_integration") else 0
        frappe.db.set_value(
            "Integration Configuration",
            {"integration_provider": "ERPNext"},
            "enabled",
            enabled,
        )
        try:
            from agriculture_management.agriculture_integration.engine import (
                invalidate_sources_cache,
            )

            invalidate_sources_cache()
        except Exception:
            pass