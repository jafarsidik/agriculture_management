"""Pure field-mapping helpers (no Frappe side effects, unit-testable)."""

import json

TRANSFORMS = ("None", "Uppercase", "Lowercase", "Int", "Float", "String", "Today", "Now")


def safe_get(obj, key, default=None):
    """Read a field from a Frappe doc without raising when the field is missing.

    Critical during `bench migrate`: `doc_events` can fire before the new Settings
    fields are in the DocType meta, so attribute access would raise AttributeError.
    """
    if obj is None:
        return default
    try:
        return obj.get(key, default)
    except Exception:  # noqa: BLE001
        return getattr(obj, key, default)


def safe_password(doc, field, default=None):
    """`doc.get_password(field)` but returns default if the field is absent."""
    try:
        meta = getattr(doc, "meta", None)
        if meta is not None and hasattr(meta, "has_field") and not meta.has_field(field):
            return default
        return doc.get_password(field)
    except Exception:  # noqa: BLE001
        return default


def transform(value, rule):
    """Apply a named transformation to a mapped value."""
    if rule in (None, "", "None"):
        return value
    try:
        if rule == "Uppercase":
            return str(value).upper() if value is not None else value
        if rule == "Lowercase":
            return str(value).lower() if value is not None else value
        if rule == "Int":
            return int(float(value))
        if rule == "Float":
            return float(value)
        if rule == "String":
            return "" if value is None else str(value)
        if rule == "Today":
            import frappe

            return frappe.utils.today()
        if rule == "Now":
            import frappe

            return frappe.utils.now()
    except (TypeError, ValueError):
        return value
    return value


def parse_json(value):
    """Parse a JSON string into a dict; never raises (returns {} on bad input)."""
    if not value:
        return {}
    if isinstance(value, dict):
        return value
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, dict) else {}
    except (TypeError, ValueError):
        return {}


def resolve_field(source_doc, fieldname):
    """Read a top-level field or `table.field` (first child row) from a document."""
    if "." in fieldname:
        table, child_field = fieldname.split(".", 1)
        rows = source_doc.get(table) or []
        if not rows:
            return None
        return rows[0].get(child_field)
    return source_doc.get(fieldname)


def find_item_code(code, name, items):
    """Match an agriculture record to an existing ERPNext Item (by code, then name).

    `items` is a list of dicts with `name` (item_code), `item_code`, `item_name`.
    Returns the Item `name` or None. Pure and unit-tested.
    """
    code = (code or "").strip().lower()
    name = (name or "").strip().lower()
    if code:
        for item in items:
            if code in {
                (item.get("item_code") or "").strip().lower(),
                (item.get("name") or "").strip().lower(),
            }:
                return item.get("name")
    if name:
        for item in items:
            if name in {
                (item.get("item_name") or "").strip().lower(),
                (item.get("name") or "").strip().lower(),
            }:
                return item.get("name")
    return None


def _row_get(row, key, default=None):
    if isinstance(row, dict):
        return row.get(key, default)
    return getattr(row, key, default)


def apply_field_mapping(config, source_doc):
    """Return {target_field: value} from the configuration's field mappings."""
    mapped = {}
    for row in config.get("field_mapping") or []:
        source_field = _row_get(row, "source_field")
        target_field = _row_get(row, "target_field")
        value = resolve_field(source_doc, source_field)
        default_value = _row_get(row, "default_value")
        if value in (None, "") and default_value:
            value = default_value
        if _row_get(row, "mandatory") and value in (None, ""):
            import frappe

            frappe.throw(f"Field wajib '{source_field}' kosong untuk mapping ke '{target_field}'.")
        mapped[target_field] = transform(value, _row_get(row, "transformation_rule"))
    return mapped