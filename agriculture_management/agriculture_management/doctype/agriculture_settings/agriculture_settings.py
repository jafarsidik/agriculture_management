# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class AgricultureSettings(Document):
    def on_update(self):
        try:
            from agriculture_management.agriculture_integration.engine import (
                invalidate_sources_cache,
            )

            invalidate_sources_cache()
        except Exception:
            pass
