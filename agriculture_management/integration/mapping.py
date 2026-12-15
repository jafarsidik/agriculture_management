"""Pure field-mapping helpers (no Frappe side effects, unit-testable)."""

import json

TRANSFORMS = ("None", "Uppercase", "Lowercase", "Int", "Float", "String", "Today", "Now")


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


def apply_field_mapping(config, source_doc):
    """Return {target_field: value} from the configuration's field mappings."""
    mapped = {}
    for row in config.get("field_mapping") or []:
        value = resolve_field(source_doc, row.source_field)
        if value in (None, "") and row.default_value:
            value = row.default_value
        if row.mandatory and value in (None, ""):
            import frappe

            frappe.throw(f"Field wajib '{row.source_field}' kosong untuk mapping ke '{row.target_field}'.")
        mapped[row.target_field] = transform(value, row.transformation_rule)
    return mapped