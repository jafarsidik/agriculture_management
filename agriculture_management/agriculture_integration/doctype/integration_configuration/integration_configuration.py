# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class IntegrationConfiguration(Document):
    def _invalidate(self):
        # Import inside the method to avoid an import cycle at module load.
        from agriculture_management.agriculture_integration.engine import invalidate_sources_cache

        invalidate_sources_cache()

    def after_insert(self):
        self._invalidate()

    def on_update(self):
        self._invalidate()

    def on_trash(self):
        self._invalidate()