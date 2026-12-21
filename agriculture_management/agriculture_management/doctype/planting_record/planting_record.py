# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, flt, getdate, today

from agriculture_management.activity_costs import get_activity_costs

# Kata kunci -> kategori Farm Activity Type. Dipakai saat mengisi Activity Plan
# otomatis dari Crop Growth Stage yang tidak punya `activity_type` eksplisit.
ACTIVITY_KEYWORDS = (
    (("olah", "lahan", "bajak", "cangkul", "land"), "Land Preparation"),
    (("tanam", "semai", "bibit", "transplant", "planting"), "Planting"),
    (("pupuk", "fertil", "nutrisi"), "Fertilizing"),
    (
        (
            "semprot",
            "hama",
            "penyakit",
            "pestisida",
            "fungisida",
            "herbisida",
            "pesticide",
        ),
        "Pesticide Application",
    ),
    (("siram", "irigasi", "pengairan", "irrigation"), "Irrigation"),
    (("siang", "gulma", "rumput", "weeding"), "Weeding"),
    (("panen", "harvest"), "Harvesting"),
    (("pasca", "sortir", "kemas", "post"), "Post-Harvest"),
)


def _planned_date(planting_date, days):
    if not planting_date:
        return None
    try:
        return str(add_days(getdate(planting_date), int(days or 0)))
    except Exception:
        return None


def _activity_type_lookup():
    types = frappe.get_all(
        "Farm Activity Type",
        fields=["name", "activity_name", "activity_category"],
        order_by="name asc",
        ignore_permissions=True,
    )
    by_category = {}
    for row in types:
        category = row.get("activity_category")
        if category and category not in by_category:
            by_category[category] = row.get("name")
    return types, by_category


def _match_activity_type(text, types, by_category):
    """Cocokkan teks bebas (nama fase / key activities) ke Farm Activity Type."""
    low = (text or "").lower()
    if not low:
        return None
    for keywords, category in ACTIVITY_KEYWORDS:
        if any(keyword in low for keyword in keywords):
            if by_category.get(category):
                return by_category[category]
            for row in types:
                name = (row.get("activity_name") or "").lower()
                if name and name in low:
                    return row.get("name")
    for row in types:
        name = (row.get("activity_name") or "").lower()
        if name and name in low:
            return row.get("name")
    return None


def _stage_activity_types(stage, types, by_category):
    explicit = stage.get("activity_type")
    if explicit:
        return [explicit]

    raw = (stage.get("key_activities") or "").replace("\n", ",").replace(";", ",")
    texts = [stage.get("stage_name") or ""]
    texts += [part.strip() for part in raw.split(",") if part.strip()]

    found = []
    for text in texts:
        activity_type = _match_activity_type(text, types, by_category)
        if activity_type and activity_type not in found:
            found.append(activity_type)

    if not found and by_category.get("Other"):
        found.append(by_category["Other"])
    return found


UNIT_TO_KG = {"Kg": 1, "Ton": 1000, "Quintal": 100, "Bag": 50}


def compute_estimated_yield(crop=None, area_planted=None, planting_record=None):
    """Estimasi hasil (Kg): Yield Forecast terbaru bila ada, else Crop x luas."""
    if planting_record:
        forecast = frappe.get_all(
            "Yield Forecast",
            filters={"planting_record": planting_record},
            fields=["forecast_qty", "unit"],
            order_by="forecast_date desc, creation desc",
            limit_page_length=1,
            ignore_permissions=True,
        )
        if forecast and flt(forecast[0].get("forecast_qty")):
            factor = UNIT_TO_KG.get(forecast[0].get("unit") or "Kg")
            if factor:
                return flt(forecast[0].get("forecast_qty")) * factor
    if crop and area_planted:
        expected = frappe.db.get_value("Crop", crop, "expected_yield")
        if expected:
            return flt(expected) * flt(area_planted)
    return None


class PlantingRecord(Document):
    # ── Validate ─────────────────────────────────────────────
    def validate(self):
        self._set_judul()
        self._set_expected_harvest()
        self._set_estimated_yield()
        self._validate_plot_availability()
        self._validate_area()
        self._calc_budget()

    def _set_expected_harvest(self):
        """Auto-fill expected_harvest = planting_date + crop.growth_duration"""
        if self.planting_date and self.crop:
            growth_days = frappe.db.get_value("Crop", self.crop, "growth_duration")
            if growth_days:
                self.expected_harvest = add_days(self.planting_date, int(growth_days))

    def _set_estimated_yield(self):
        value = compute_estimated_yield(
            crop=self.crop,
            area_planted=self.area_planted,
            planting_record=self.name if self.name and not self.is_new() else None,
        )
        self.estimated_yield = flt(value)

    def _validate_plot_availability(self):
        """Block submit if plot is already Planted by another active record"""
        if self.farm_plot:
            plot_status = frappe.db.get_value(
                "Farm Plot", self.farm_plot, "plot_status"
            )
            if plot_status == "Planted" and self.is_new():
                frappe.throw(
                    _(
                        "Farm Plot {0} is already <b>Planted</b>. "
                        "Please choose an available plot."
                    ).format(self.farm_plot)
                )

    def _validate_area(self):
        """Warn if area_planted exceeds plot area"""
        if self.farm_plot and self.area_planted:
            plot_area = frappe.db.get_value("Farm Plot", self.farm_plot, "area")
            if plot_area and self.area_planted > plot_area:
                frappe.msgprint(
                    _("Area planted ({0} Ha) exceeds plot area ({1} Ha).").format(
                        self.area_planted, plot_area
                    ),
                    alert=True,
                    indicator="orange",
                )

    def _calc_budget(self):
        """Hitung estimasi tenaga kerja, input, alat, dan sisa budget."""
        labor = 0
        for row in self.get("workers") or []:
            overtime = flt(row.overtime_hours) * flt(row.overtime_rate or row.wage_rate)
            row.total_wage = flt(row.hours_worked) * flt(row.wage_rate) + overtime
            labor += flt(row.total_wage)

        input_cost = 0
        for row in self.get("inputs") or []:
            row.total_amount = flt(row.quantity) * flt(row.rate)
            input_cost += flt(row.total_amount)

        equipment_cost = 0
        for row in self.get("equipment") or []:
            if flt(row.usage_rate):
                row.usage_cost = flt(row.usage_hours) * flt(row.usage_rate)
            equipment_cost += flt(row.usage_cost) + flt(row.fuel_cost)

        self.estimated_labor_cost = labor
        self.estimated_input_cost = input_cost
        self.estimated_equipment_cost = equipment_cost
        self.estimated_total_cost = labor + input_cost + equipment_cost
        self.budget_remaining = flt(self.budget) - flt(self.estimated_total_cost)

    # ── Submit / Cancel ─────────────────────────────────────
    def on_submit(self):
        self._update_farm_plot("Planted")
        self.db_set("status", "Active")

    def on_cancel(self):
        self._update_farm_plot("Available")
        self.db_set("status", "Cancelled")

    def _update_farm_plot(self, status):
        """Update Farm Plot status, current_crop, and current_planting"""
        if not self.farm_plot:
            return
        plot = frappe.get_doc("Farm Plot", self.farm_plot)
        plot.plot_status = status
        if status == "Planted":
            plot.current_crop = self.crop
            plot.current_planting = self.name
        else:
            plot.current_crop = None
            plot.current_planting = None
        plot.save(ignore_permissions=True)
        frappe.msgprint(
            _("Farm Plot <b>{0}</b> updated to <b>{1}</b>.").format(
                self.farm_plot, status
            ),
            alert=True,
            indicator="green",
        )

    # ── Prefill dari Crop ───────────────────────────────────
    @frappe.whitelist()
    def get_crop_prefill(self):
        """Kembalikan baris activity plan & input dari master Crop."""
        activity_rows = []
        input_rows = []
        if not self.crop:
            return {"activities": activity_rows, "inputs": input_rows}

        types, by_category = _activity_type_lookup()
        stages = frappe.get_all(
            "Crop Growth Stage",
            filters={"parent": self.crop, "parenttype": "Crop"},
            fields=[
                "name",
                "stage_name",
                "stage_order",
                "days_from",
                "days_to",
                "key_activities",
                "description",
                "activity_type",
            ],
            order_by="stage_order asc, idx asc",
            ignore_permissions=True,
        )

        seen = set()
        for stage in stages:
            for activity_type in _stage_activity_types(stage, types, by_category):
                planned_date = _planned_date(self.planting_date, stage.get("days_from"))
                key = (activity_type, planned_date)
                if key in seen:
                    continue
                seen.add(key)
                note_parts = [stage.get("stage_name") or ""]
                if stage.get("days_from") is not None or stage.get("days_to") is not None:
                    note_parts.append(
                        "Hari {0}-{1}".format(
                            stage.get("days_from") or 0,
                            stage.get("days_to") or stage.get("days_from") or 0,
                        )
                    )
                if stage.get("key_activities"):
                    note_parts.append(stage.get("key_activities"))
                activity_rows.append(
                    {
                        "activity_type": activity_type,
                        "planned_date": planned_date,
                        "status": "Rencana",
                        "notes": " · ".join(part for part in note_parts if part),
                    }
                )

        # Pupuk dari Crop Fertilizer Rec, digabung per item.
        area = flt(self.area_planted) or 1
        aggregated = {}
        records = frappe.get_all(
            "Crop Fertilizer Rec",
            filters={"parent": self.crop, "parenttype": "Crop"},
            fields=[
                "fertilizer",
                "dose_per_ha",
                "unit",
                "application_method",
                "notes",
            ],
            ignore_permissions=True,
        )
        for rec in records:
            if not rec.fertilizer:
                continue
            quantity = flt(rec.dose_per_ha) * area
            if quantity <= 0:
                continue
            defaults = (
                frappe.db.get_value(
                    "Farm Input",
                    rec.fertilizer,
                    ["default_uom", "unit_price", "input_type"],
                    as_dict=True,
                )
                or frappe._dict()
            )
            row = aggregated.setdefault(
                rec.fertilizer,
                {
                    "input_item": rec.fertilizer,
                    "input_type": defaults.input_type,
                    "quantity": 0.0,
                    "unit": rec.unit or defaults.default_uom,
                    "rate": flt(defaults.unit_price),
                },
            )
            row["quantity"] = flt(row["quantity"]) + quantity
        for row in aggregated.values():
            row["total_amount"] = flt(row["quantity"]) * flt(row["rate"])
            input_rows.append(row)

        return {"activities": activity_rows, "inputs": input_rows}

    # ── Purchase Order ──────────────────────────────────────
    @frappe.whitelist()
    def create_purchase_orders(self):
        """Buat draft Farm Purchase Order dari tabel Input, per supplier."""
        if self.is_new():
            frappe.throw(_("Simpan Planting Record dulu sebelum membuat Purchase Order."))
        if not frappe.has_permission("Farm Purchase Order", "create"):
            frappe.throw(
                _("Tidak punya akses membuat Farm Purchase Order."),
                frappe.PermissionError,
            )

        doc = frappe.get_doc("Planting Record", self.name)
        existing = frappe.get_all(
            "Farm Purchase Order",
            filters={"planting_record": doc.name, "docstatus": 0},
            pluck="name",
        )
        if existing:
            frappe.throw(
                _(
                    "Draft Purchase Order untuk planting ini sudah ada: {0}. "
                    "Selesaikan atau hapus draft tersebut dulu."
                ).format(", ".join(existing))
            )

        lines = []
        for row in doc.get("inputs") or []:
            if not row.input_item or flt(row.quantity) <= 0:
                continue
            defaults = (
                frappe.db.get_value(
                    "Farm Input",
                    row.input_item,
                    ["supplier", "default_uom", "unit_price"],
                    as_dict=True,
                )
                or frappe._dict()
            )
            rate = flt(row.rate or defaults.unit_price)
            lines.append(
                {
                    "input_item": row.input_item,
                    "quantity": flt(row.quantity),
                    "unit": row.unit or defaults.default_uom,
                    "unit_price": rate,
                    "amount": flt(row.quantity) * rate,
                    "supplier": defaults.supplier,
                }
            )

        if not lines:
            frappe.throw(
                _("Belum ada Input dengan jumlah > 0 untuk dibuatkan Purchase Order.")
            )

        grouped = {}
        skipped = []
        for line in lines:
            if not line["supplier"]:
                skipped.append(line["input_item"])
                continue
            grouped.setdefault(line["supplier"], []).append(line)

        created = []
        for supplier, items in grouped.items():
            order = frappe.get_doc(
                {
                    "doctype": "Farm Purchase Order",
                    "supplier": supplier,
                    "order_date": today(),
                    "expected_delivery": add_days(today(), 7),
                    "farm": doc.farm,
                    "season": doc.season,
                    "planting_record": doc.name,
                    "status": "Draft",
                    "po_lines": [
                        {key: value for key, value in item.items() if key != "supplier"}
                        for item in items
                    ],
                }
            )
            order.insert()
            created.append(order.name)

        return {"created": created, "skipped": sorted(set(skipped))}

    # ── Ringkasan Aktivitas, Panen & Realisasi ──────────────
    @frappe.whitelist()
    def get_summary(self):
        if self.is_new():
            return {}

        po_total = frappe.db.sql(
            """select coalesce(sum(grand_total), 0)
               from `tabFarm Purchase Order`
               where planting_record=%s and docstatus != 2""",
            self.name,
        )[0][0]
        expense_total = frappe.db.sql(
            """select coalesce(sum(grand_total), 0)
               from `tabFarm Expense`
               where planting_record=%s and docstatus != 2""",
            self.name,
        )[0][0]
        harvest = frappe.db.sql(
            """select count(*) as harvest_count,
                      coalesce(sum(total_net_weight), 0) as total_weight,
                      coalesce(sum(total_value), 0) as total_value
               from `tabHarvest Record`
               where planting_record=%s and docstatus != 2""",
            self.name,
            as_dict=True,
        )[0]

        plans = [
            {
                "activity_type": row.activity_type,
                "worker": row.worker,
                "planned_date": row.planned_date,
                "status": row.status,
                "actual_date": row.actual_date,
                "notes": row.notes,
            }
            for row in self.get("activity_plan") or []
        ]
        done = sum(1 for row in plans if row["status"] == "Selesai")
        actual_total = flt(po_total) + flt(expense_total)
        return {
            "budget": flt(self.budget),
            "estimated_total": flt(self.estimated_total_cost),
            "po_total": flt(po_total),
            "expense_total": flt(expense_total),
            "actual_total": actual_total,
            "remaining": flt(self.budget) - actual_total,
            "plans": plans,
            "done": done,
            "pending": len(plans) - done,
            "activity_costs": get_activity_costs([self.name], include_draft=True),
            "harvest": {
                "count": harvest.get("harvest_count") or 0,
                "weight": flt(harvest.get("total_weight")),
                "value": flt(harvest.get("total_value")),
            },
        }

    # ── Label ───────────────────────────────────────────────
    def _set_judul(self):
        """Label manusiawi untuk Link: <plot> · <crop> · <tanggal>."""
        plot = (
            frappe.db.get_value(
                "Farm Plot", self.farm_plot, ["plot_name", "plot_code"], as_dict=True
            )
            if self.farm_plot
            else None
        )
        crop = frappe.db.get_value("Crop", self.crop, "crop_name") if self.crop else ""
        plot_label = (plot.plot_name or plot.plot_code) if plot else ""
        parts = [plot_label, crop, str(self.planting_date or "")]
        self.judul = " · ".join(p for p in parts if p)


# ── Fungsi modul (dipanggil dari form JS) ───────────────────


@frappe.whitelist()
def prefill_from_crop(crop=None, planting_date=None, area_planted=None, assigned_officer=None):
    """Prefill Activity Plan & Input dari master Crop (bisa dipanggil untuk doc baru)."""
    doc = frappe.get_doc(
        {
            "doctype": "Planting Record",
            "crop": crop,
            "planting_date": planting_date,
            "area_planted": area_planted,
            "assigned_officer": assigned_officer,
        }
    )
    return doc.get_crop_prefill()


@frappe.whitelist()
def get_planting_summary(planting_record):
    doc = frappe.get_doc("Planting Record", planting_record)
    doc.check_permission("read")
    return doc.get_summary()


@frappe.whitelist()
def create_activity_expense(
    planting_record,
    activity_type,
    amount,
    expense_category="Miscellaneous",
    expense_date=None,
    description=None,
):
    """Buat draft Farm Expense dari dialog Catat Biaya aktivitas."""
    if not planting_record:
        frappe.throw(_("Planting Record wajib diisi."))
    doc = frappe.get_doc("Planting Record", planting_record)
    doc.check_permission("read")
    if doc.docstatus == 2:
        frappe.throw(_("Planting Record sudah dibatalkan."))
    if not frappe.has_permission("Farm Expense", "create"):
        frappe.throw(
            _("Tidak punya akses membuat Farm Expense."),
            frappe.PermissionError,
        )
    if not activity_type or not frappe.db.exists("Farm Activity Type", activity_type):
        frappe.throw(_("Aktivitas tidak valid."))
    amount = flt(amount)
    if amount <= 0:
        frappe.throw(_("Jumlah biaya harus lebih dari 0."))

    expense_meta = frappe.get_meta("Farm Expense")
    categories = [
        option
        for option in (expense_meta.get_field("expense_category").options or "").splitlines()
        if option
    ]
    if expense_category not in categories:
        expense_category = "Miscellaneous" if "Miscellaneous" in categories else categories[0]

    activity_name = (
        frappe.db.get_value("Farm Activity Type", activity_type, "activity_name")
        or activity_type
    )
    expense = frappe.get_doc(
        {
            "doctype": "Farm Expense",
            "farm": doc.farm,
            "season": doc.season,
            "planting_record": doc.name,
            "activity_type": activity_type,
            "assigned_officer": doc.assigned_officer or frappe.session.user,
            "expense_date": expense_date or today(),
            "expense_category": expense_category,
            "description": description or activity_name,
            "amount": amount,
            "tax": 0,
        }
    )
    expense.insert()
    return {"name": expense.name, "grand_total": flt(expense.grand_total)}


@frappe.whitelist()
def make_purchase_orders(planting_record):
    doc = frappe.get_doc("Planting Record", planting_record)
    doc.check_permission("read")
    return doc.create_purchase_orders()