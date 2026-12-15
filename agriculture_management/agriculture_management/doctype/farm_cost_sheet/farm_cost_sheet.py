# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class FarmCostSheet(Document):
    def validate(self):
        self._calc_all()

    # ── Public helper: call from "Refresh Data" button ───────
    @frappe.whitelist()
    def refresh_data(self):
        if self.is_new():
            frappe.throw(_("Simpan dokumen ini dulu sebelum me-refresh data."))
        self._fetch_labor_cost()
        self._fetch_input_cost()
        self._fetch_equipment_cost()
        self._fetch_overhead_cost()
        self._fetch_revenue()
        self._fetch_yield()
        self._calc_all()
        self.save()
        return _("Cost sheet data refreshed successfully.")

    # ── Helpers ──────────────────────────────────────────────
    def _activity_filter(self):
        """Farm Activity filter: exclude Cancelled, optionally by plot and season.

        Draft activities are included (docstatus != 2): costs are often recorded
        before submission, and the cost sheet must reflect them.
        """
        filters = {"farm": self.farm, "docstatus": ["!=", 2]}
        if self.farm_plot:
            filters["farm_plot"] = self.farm_plot
        if self.season:
            filters["season"] = self.season
        return filters

    def _season_dates(self):
        if not self.season:
            return "1900-01-01", "9999-12-31"
        season = frappe.db.get_value("Crop Season", self.season, ["start_date", "end_date"], as_dict=True)
        if not season:
            return "1900-01-01", "9999-12-31"
        return season.start_date or "1900-01-01", season.end_date or "9999-12-31"

    # ── Fetch from source documents ──────────────────────────
    def _fetch_labor_cost(self):
        """SUM Labor Attendance total_wage (exclude Cancelled)."""
        if self.farm_plot:
            result = frappe.db.sql(
                """
                SELECT IFNULL(SUM(la.total_wage), 0)
                FROM `tabLabor Attendance` la
                JOIN `tabFarm Activity` fa ON la.activity = fa.name
                WHERE fa.farm_plot = %(plot)s
                  AND la.farm = %(farm)s
                  AND la.docstatus != 2
                """,
                {"plot": self.farm_plot, "farm": self.farm},
            )
        else:
            start_date, end_date = self._season_dates()
            result = frappe.db.sql(
                """
                SELECT IFNULL(SUM(total_wage), 0)
                FROM `tabLabor Attendance`
                WHERE farm = %(farm)s
                  AND docstatus != 2
                  AND attendance_date BETWEEN %(start_date)s AND %(end_date)s
                """,
                {"farm": self.farm, "start_date": start_date, "end_date": end_date},
            )
        self.labor_cost = result[0][0] if result else 0

    def _fetch_input_cost(self):
        """SUM Activity Input total_amount via Farm Activity (exclude Cancelled)."""
        activities = frappe.get_all("Farm Activity", filters=self._activity_filter(), pluck="name")
        if not activities:
            self.input_cost = 0
            return

        result = frappe.db.sql(
            """
            SELECT IFNULL(SUM(ai.total_amount), 0)
            FROM `tabActivity Input` ai
            WHERE ai.parent IN %(activities)s
            """,
            {"activities": activities},
        )
        self.input_cost = result[0][0] if result else 0

    def _fetch_equipment_cost(self):
        """SUM Activity Equipment usage/fuel + Equipment Maintenance (exclude Cancelled)."""
        activities = frappe.get_all("Farm Activity", filters=self._activity_filter(), pluck="name")

        usage_cost = 0
        maint_cost = 0
        if activities:
            result = frappe.db.sql(
                """
                SELECT IFNULL(SUM(ae.usage_cost), 0) + IFNULL(SUM(ae.fuel_cost), 0)
                FROM `tabActivity Equipment` ae
                WHERE ae.parent IN %(activities)s
                """,
                {"activities": activities},
            )
            usage_cost = result[0][0] if result else 0

            result = frappe.db.sql(
                """
                SELECT IFNULL(SUM(em.maintenance_cost), 0)
                FROM `tabEquipment Maintenance` em
                WHERE em.farm_activity IN %(activities)s
                  AND em.docstatus != 2
                """,
                {"activities": activities},
            )
            maint_cost = result[0][0] if result else 0

        self.equipment_cost = usage_cost
        self.maintenance_cost = maint_cost

    def _fetch_overhead_cost(self):
        """SUM Farm Expense grand_total for this farm (+ season), exclude Cancelled."""
        if self.season:
            result = frappe.db.sql(
                """
                SELECT IFNULL(SUM(grand_total), 0)
                FROM `tabFarm Expense`
                WHERE farm = %(farm)s
                  AND docstatus != 2
                  AND season = %(season)s
                """,
                {"farm": self.farm, "season": self.season},
            )
        else:
            result = frappe.db.sql(
                """
                SELECT IFNULL(SUM(grand_total), 0)
                FROM `tabFarm Expense`
                WHERE farm = %(farm)s
                  AND docstatus != 2
                """,
                {"farm": self.farm},
            )
        self.overhead_cost = result[0][0] if result else 0

    def _fetch_revenue(self):
        """SUM Farm Sales Order grand_total for this farm (+ season), exclude Cancelled."""
        if self.season:
            result = frappe.db.sql(
                """
                SELECT IFNULL(SUM(grand_total), 0)
                FROM `tabFarm Sales Order`
                WHERE farm = %(farm)s
                  AND docstatus != 2
                  AND status != 'Cancelled'
                  AND season = %(season)s
                """,
                {"farm": self.farm, "season": self.season},
            )
        else:
            result = frappe.db.sql(
                """
                SELECT IFNULL(SUM(grand_total), 0)
                FROM `tabFarm Sales Order`
                WHERE farm = %(farm)s
                  AND docstatus != 2
                  AND status != 'Cancelled'
                """,
                {"farm": self.farm},
            )
        self.total_revenue = result[0][0] if result else 0

    def _fetch_yield(self):
        """SUM Harvest Record total_net_weight for this farm (+ plot/crop), exclude Cancelled."""
        values = {"farm": self.farm}
        where = "farm = %(farm)s AND docstatus != 2"
        if self.farm_plot:
            where += " AND farm_plot = %(farm_plot)s"
            values["farm_plot"] = self.farm_plot
        if self.crop:
            where += " AND crop = %(crop)s"
            values["crop"] = self.crop

        result = frappe.db.sql(
            f"SELECT IFNULL(SUM(total_net_weight), 0) FROM `tabHarvest Record` WHERE {where}",
            values,
        )
        self.total_yield = result[0][0] if result else 0

    # ── Calculate derived KPIs ───────────────────────────────
    def _calc_all(self):
        self.total_cost = (
            (self.labor_cost or 0)
            + (self.input_cost or 0)
            + (self.equipment_cost or 0)
            + (self.maintenance_cost or 0)
            + (self.overhead_cost or 0)
        )

        area = self.total_area or 1
        self.cost_per_ha = round(self.total_cost / area, 2) if area else 0

        yield_kg = self.total_yield or 0
        self.cost_per_kg = round(self.total_cost / yield_kg, 4) if yield_kg else 0

        self.gross_profit = (self.total_revenue or 0) - self.total_cost
        revenue = self.total_revenue or 1
        self.profit_margin = round((self.gross_profit / revenue) * 100, 2) if revenue else 0
        self.roi = round((self.gross_profit / self.total_cost) * 100, 2) if self.total_cost else 0