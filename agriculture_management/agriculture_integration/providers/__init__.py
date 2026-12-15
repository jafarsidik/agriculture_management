"""Provider adapters for the integration engine."""

from importlib import import_module

PROVIDERS = {
    "ERPNext": "agriculture_management.agriculture_integration.providers.erpnext",
    "GreenCore": "agriculture_management.agriculture_integration.providers.greencore",
}


def get(provider):
    """Return the adapter module for a provider name, or raise."""
    path = PROVIDERS.get(provider)
    if not path:
        import frappe

        frappe.throw(f"Provider integrasi tidak dikenal: {provider}")
    return import_module(path)