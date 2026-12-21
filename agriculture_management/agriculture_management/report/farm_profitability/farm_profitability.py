# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

from frappe import _

from agriculture_management.cost_sheet import get_cost_sheet


def execute(filters=None):
	filters = filters or {}
	columns = get_columns()
	data, chart = get_data(filters)
	return columns, data, None, chart


def get_columns():
	return [
		{"label": _("Season"), "fieldname": "season", "fieldtype": "Link", "options": "Crop Season", "width": 160},
		{"label": _("Farm"), "fieldname": "farm", "fieldtype": "Link", "options": "Farm", "width": 150},
		{"label": _("Plot"), "fieldname": "farm_plot", "fieldtype": "Link", "options": "Farm Plot", "width": 140},
		{"label": _("Crop"), "fieldname": "crop", "fieldtype": "Link", "options": "Crop", "width": 130},
		{"label": _("Area (Ha)"), "fieldname": "total_area", "fieldtype": "Float", "width": 90},
		{"label": _("Revenue"), "fieldname": "total_revenue", "fieldtype": "Currency", "width": 130},
		{"label": _("Labor Cost"), "fieldname": "labor_cost", "fieldtype": "Currency", "width": 120},
		{"label": _("Input Cost"), "fieldname": "input_cost", "fieldtype": "Currency", "width": 120},
		{"label": _("Equipment Cost"), "fieldname": "equipment_cost", "fieldtype": "Currency", "width": 120},
		{"label": _("Maintenance"), "fieldname": "maintenance_cost", "fieldtype": "Currency", "width": 120},
		{"label": _("Overhead"), "fieldname": "overhead_cost", "fieldtype": "Currency", "width": 110},
		{"label": _("Total Cost"), "fieldname": "total_cost", "fieldtype": "Currency", "width": 120},
		{"label": _("Gross Profit"), "fieldname": "gross_profit", "fieldtype": "Currency", "width": 120},
		{"label": _("Margin (%)"), "fieldname": "profit_margin", "fieldtype": "Float", "width": 90},
		{"label": _("ROI (%)"), "fieldname": "roi", "fieldtype": "Float", "width": 80},
		{"label": _("Cost / Ha"), "fieldname": "cost_per_ha", "fieldtype": "Currency", "width": 110},
		{"label": _("Revenue / Ha"), "fieldname": "revenue_per_ha", "fieldtype": "Currency", "width": 110},
	]


def get_data(filters):
	sheet = get_cost_sheet(
		farm=filters.get("farm"),
		farm_plot=filters.get("farm_plot"),
		season=filters.get("season"),
		include_draft=filters.get("include_draft", 1),
	)
	rows = sheet["rows"]
	if filters.get("crop"):
		rows = [row for row in rows if row.get("crop") == filters["crop"]]

	labels = [f"{r.get('farm_name') or r.get('farm')} / {r.get('crop_name') or r.get('crop')}" for r in rows]
	chart = {
		"data": {
			"labels": labels,
			"datasets": [
				{"name": _("Revenue"), "values": [r.get("total_revenue") or 0 for r in rows]},
				{"name": _("Total Cost"), "values": [r.get("total_cost") or 0 for r in rows]},
				{"name": _("Gross Profit"), "values": [r.get("gross_profit") or 0 for r in rows]},
			],
		},
		"type": "bar",
		"colors": ["#2E7D32", "#E65100", "#1565C0"],
		"height": 300,
		"barOptions": {"stacked": False},
	}
	return rows, (chart if rows else None)