# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

"""Traceability lookup for a single post-harvest batch.

Used by the Desk (QR/label lookup) and the mobile app to follow a trace code
back through harvest, quality inspections, packaging, and storage movements.
"""

import frappe
from frappe import _
from frappe.utils import cstr, flt


@frappe.whitelist()
def get_traceability(trace_code=None, batch=None):
	"""Return the full lineage for a batch, by name or trace code."""
	batch = cstr(batch).strip() or _batch_for_trace(trace_code)
	if not batch:
		frappe.throw(
			_("Batch tidak ditemukan untuk kode traceability tersebut."),
			frappe.DoesNotExistError,
		)
	if not frappe.db.exists("Post Harvest Batch", batch):
		frappe.throw(
			_("Post Harvest Batch {0} tidak ditemukan.").format(batch),
			frappe.DoesNotExistError,
		)
	if not frappe.has_permission("Post Harvest Batch", "read", doc=batch):
		frappe.throw(_("Tidak punya akses membaca batch ini."), frappe.PermissionError)

	doc = frappe.get_doc("Post Harvest Batch", batch)
	return {
		"batch": _batch(doc),
		"harvest": _harvest(doc.harvest_record),
		"quality_inspections": _inspections(doc.name),
		"packaging": _packaging(doc.name),
		"storage_movements": _movements(doc.name),
	}


def _batch_for_trace(trace_code):
	trace_code = cstr(trace_code).strip()
	if not trace_code:
		return None
	return frappe.db.get_value("Post Harvest Batch", {"trace_code": trace_code}, "name")


def _date(value):
	return cstr(value) if value else ""


def _batch(doc):
	return {
		"name": doc.name,
		"trace_code": cstr(doc.trace_code),
		"harvest_record": cstr(doc.harvest_record),
		"harvest_date": _date(doc.harvest_date),
		"batch_date": _date(doc.batch_date),
		"farm": cstr(doc.farm),
		"farm_plot": cstr(doc.farm_plot),
		"crop": cstr(doc.crop),
		"crop_name": cstr(frappe.db.get_value("Crop", doc.crop, "crop_name")) if doc.crop else "",
		"season": cstr(doc.season),
		"quantity": flt(doc.quantity),
		"unit": cstr(doc.unit),
		"grade": cstr(doc.grade),
		"storage_location": cstr(doc.storage_location),
		"status": cstr(doc.status),
		"notes": cstr(doc.notes),
	}


def _harvest(name):
	if not name or not frappe.db.exists("Harvest Record", name):
		return None
	if not frappe.has_permission("Harvest Record", "read"):
		return None

	harvest = frappe.get_doc("Harvest Record", name)
	lines = []
	for row in harvest.harvest_lines or []:
		lines.append(
			{
				"grade": cstr(row.grade),
				"gross_weight": flt(row.gross_weight),
				"tare_weight": flt(row.tare_weight),
				"net_weight": flt(row.net_weight),
				"unit": cstr(row.unit),
			}
		)
	return {
		"name": harvest.name,
		"harvest_date": _date(harvest.harvest_date),
		"farm": cstr(harvest.farm),
		"farm_plot": cstr(harvest.farm_plot),
		"crop": cstr(harvest.crop),
		"season": cstr(harvest.season),
		"planting_record": cstr(harvest.planting_record),
		"total_gross_weight": flt(harvest.total_gross_weight),
		"total_net_weight": flt(harvest.total_net_weight),
		"yield_unit": cstr(harvest.yield_unit),
		"status": cstr(harvest.status),
		"lines": lines,
	}


def _inspections(batch):
	if not frappe.has_permission("Harvest Quality Inspection", "read"):
		return []
	rows = frappe.get_all(
		"Harvest Quality Inspection",
		filters={"post_harvest_batch": batch},
		fields=[
			"name",
			"inspection_date",
			"grade",
			"result",
			"moisture",
			"defects",
			"foreign_matter",
			"quality_score",
			"appearance",
			"notes",
		],
		order_by="inspection_date desc, creation desc",
	)
	for row in rows:
		row["inspection_date"] = _date(row.get("inspection_date"))
	return rows


def _packaging(batch):
	if not frappe.has_permission("Packaging Record", "read"):
		return []
	records = frappe.get_all(
		"Packaging Record",
		filters={"post_harvest_batch": batch, "docstatus": ["<", 2]},
		fields=["name", "packaging_date", "status", "total_units", "total_qty", "unit"],
		order_by="packaging_date desc, creation desc",
	)
	for record in records:
		record["packaging_date"] = _date(record.get("packaging_date"))
		record["items"] = frappe.get_all(
			"Packaging Item",
			filters={"parent": record["name"], "parenttype": "Packaging Record"},
			fields=[
				"package_type",
				"grade",
				"units",
				"qty_per_unit",
				"total_qty",
				"unit",
				"label_code",
			],
		)
	return records


def _movements(batch):
	if not frappe.has_permission("Storage Movement", "read"):
		return []
	rows = frappe.get_all(
		"Storage Movement",
		filters={"post_harvest_batch": batch},
		fields=[
			"name",
			"movement_date",
			"direction",
			"from_location",
			"to_location",
			"quantity",
			"unit",
			"reference",
		],
		order_by="movement_date desc, creation desc",
	)
	for row in rows:
		row["movement_date"] = _date(row.get("movement_date"))
	return rows

@frappe.whitelist()
def get_label(batch=None, trace_code=None):
    """Data label + QR (SVG data URI) untuk satu batch, siap dicetak."""
    from frappe.utils.print_format_generator import get_qr_code

    batch = cstr(batch).strip() or _batch_for_trace(trace_code)
    if not batch or not frappe.db.exists("Post Harvest Batch", batch):
        frappe.throw(_("Post Harvest Batch tidak ditemukan."), frappe.DoesNotExistError)
    if not frappe.has_permission("Post Harvest Batch", "read", doc=batch):
        frappe.throw(_("Tidak punya akses membaca batch ini."), frappe.PermissionError)

    doc = frappe.get_doc("Post Harvest Batch", batch)
    qr_value = cstr(doc.trace_code) or doc.name
    try:
        qr = get_qr_code(qr_value)
    except Exception:  # pyqrcode tidak tersedia
        qr = None
    return {
        "batch": doc.name,
        "trace_code": cstr(doc.trace_code),
        "crop": (
            cstr(frappe.db.get_value("Crop", doc.crop, "crop_name")) if doc.crop else ""
        ),
        "farm": cstr(doc.farm),
        "farm_plot": cstr(doc.farm_plot),
        "harvest_date": cstr(doc.harvest_date),
        "quantity": flt(doc.quantity),
        "unit": cstr(doc.unit),
        "grade": cstr(doc.grade),
        "status": cstr(doc.status),
        "qr": qr,
    }
