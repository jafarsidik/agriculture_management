# Copyright (c) 2026, Jafar Sidik and Contributors
# See license.txt

"""Siapkan shell "Reporting": Module Def, Dashboard Chart, Sidebar, Workspace.

Jalankan:
    bench --site dev16.local execute agriculture_management.demo.seed_reporting.run

Idempoten. Workspace menampilkan chart lebih dulu, lalu kartu laporan.
"""

import json

import frappe

MODULE = "Reporting"
WORKSPACE = "Reporting"
SIDEBAR = "Reporting"

REPORTS = [
	("Sales Revenue Report", "Farm Sales Order"),
	("Crop Yield Analysis", "Harvest Record"),
	("Harvest Summary Report", "Harvest Record"),
	("Farm Profitability", "Farm Cost Sheet"),
	("Input Stock Balance Report", "Input Stock Balance"),
	("Labor Cost Recap", "Labor Attendance"),
	("Farm Activity Cost", "Farm Activity"),
	("Farm Expense Recap", "Farm Expense"),
	("Farm Management Summary", "Farm"),
	("Cost Breakdown Analysis", "Farm Cost Sheet"),
	("Crop Season Progress", "Crop Season"),
	("Budget vs Actual", "Crop Season"),
	("Cost per Ha Kg Trend", "Farm Cost Sheet"),
	("Planting Register", "Planting Record"),
	("Harvest Grade Quality", "Harvest Record"),
	("Land Utilization", "Farm Plot"),
	("Procurement Register", "Farm Purchase Order"),
	("Input Usage and Cost", "Farm Activity"),
	("Sales by Customer Crop", "Farm Sales Order"),
	("AR Payment Status", "Farm Sales Order"),
	("Worker Productivity", "Farm Activity"),
	("Stock Movement Ledger", "Input Stock Record"),
	("Input Consumption vs Stock", "Input Stock Balance"),
	("Equipment Utilization", "Farm Equipment"),
	("Equipment Maintenance History", "Equipment Maintenance"),
	("Irrigation Summary", "Irrigation Log"),
	("Plant Geotag Validation", "Plant Geotag"),
	("Surveyor Productivity", "Sesi Surveyor"),
	("Farm and Plot Master", "Farm Plot"),
	("Perizinan Register", "Perizinan"),
]

CHARTS = [
	# (chart_name, doctype, group_by_field, group_by_type, aggregate_field, chart type)
	("Panen per Kebun", "Harvest Record", "farm", "Sum", "total_net_weight", "Bar"),
	("Pendapatan per Kebun", "Farm Sales Order", "farm", "Sum", "grand_total", "Bar"),
	("Biaya per Kebun", "Farm Cost Sheet", "farm", "Sum", "total_cost", "Bar"),
	("Status Validasi Tanaman", "Plant Geotag", "status_validasi", "Count", None, "Donut"),
	("Luas Kebun per Status", "Farm", "status", "Sum", "total_area", "Pie"),
]


def run():
	_ensure_module()
	_ensure_reports()
	_ensure_charts()
	_ensure_workspace()
	_ensure_sidebar()
	frappe.db.commit()
	print(f"Shell '{MODULE}' siap: workspace, sidebar, {len(CHARTS)} chart, {len(REPORTS)} laporan.")


def _ensure_module():
	if not frappe.db.exists("Module Def", MODULE):
		frappe.get_doc(
			{
				"doctype": "Module Def",
				"module_name": MODULE,
				"app_name": "agriculture_management",
				"custom": 0,
			}
		).insert(ignore_permissions=True)


def _ensure_reports():
	for title, ref_doctype in REPORTS:
		if frappe.db.exists("Report", title):
			continue
		frappe.get_doc(
			{
				"doctype": "Report",
				"name": title,
				"report_name": title,
				"ref_doctype": ref_doctype,
				"report_type": "Script Report",
				"is_standard": "Yes",
				"module": "Agriculture Management",
				"roles": [
					{"role": "System Manager"},
					{"role": "Master Admin"},
					{"role": "Admin"},
				],
			}
		).insert(ignore_permissions=True)


def _ensure_charts():
	for name, doctype, group_field, agg_type, value_field, chart_type in CHARTS:
		if frappe.db.exists("Dashboard Chart", {"chart_name": name}):
			continue
		doc = {
			"doctype": "Dashboard Chart",
			"chart_name": name,
			"chart_type": "Group By",
			"document_type": doctype,
			"group_by_based_on": group_field,
			"group_by_type": agg_type,
			"type": chart_type,
			"is_public": 1,
			"module": MODULE,
			"number_of_groups": 0,
			"filters_json": "[]",
		}
		if value_field:
			doc["aggregate_function_based_on"] = value_field
		frappe.get_doc(doc).insert(ignore_permissions=True)


def _link(label, link_type, link_to, indent=1):
	return {
		"type": "Link",
		"label": label,
		"link_type": link_type,
		"link_to": link_to,
		"indent": indent,
		"child": 1 if indent else 0,
		"added": 0,
		"collapsible": 1,
		"hidden": 0,
		"keep_closed": 0,
		"open_in_new_tab": 0,
		"show_arrow": 0,
		"is_default_module": 0,
	}


def _section(label, icon):
	return {
		"type": "Section Break",
		"label": label,
		"icon": icon,
		"indent": 1,
		"child": 0,
		"added": 0,
		"collapsible": 1,
		"hidden": 0,
		"keep_closed": 1,
		"open_in_new_tab": 1,
		"show_arrow": 0,
		"is_default_module": 0,
		"link_type": "DocType",
	}


def _ensure_sidebar():
	items = [_link("Home", "Workspace", WORKSPACE, indent=0)]
	groups = {
		"Executive": ["Farm Management Summary", "Cost Breakdown Analysis", "Budget vs Actual", "Cost per Ha Kg Trend", "Farm Profitability"],
		"Production": ["Harvest Summary Report", "Crop Yield Analysis", "Planting Register", "Harvest Grade Quality", "Land Utilization", "Crop Season Progress"],
		"Finance": ["Sales Revenue Report", "Sales by Customer Crop", "AR Payment Status", "Farm Expense Recap", "Procurement Register"],
		"Labor": ["Labor Cost Recap", "Worker Productivity"],
		"Inventory": ["Input Stock Balance Report", "Stock Movement Ledger", "Input Consumption vs Stock", "Input Usage and Cost"],
		"Equipment": ["Equipment Utilization", "Equipment Maintenance History"],
		"Field Operations": ["Farm Activity Cost", "Irrigation Summary"],
		"WebGIS": ["Plant Geotag Validation", "Surveyor Productivity"],
		"Master": ["Farm and Plot Master", "Perizinan Register"],
	}
	for label, reports in groups.items():
		items.append(_section(label, "chart"))
		for report in reports:
			items.append(_link(report, "Report", report))

	data = {
		"doctype": "Sidebar",
		"module": MODULE,
		"app": "agriculture_management",
		"title": SIDEBAR,
		"header_icon": "chart",
		"items": items,
	}
	if frappe.db.exists("Sidebar", SIDEBAR):
		doc = frappe.get_doc("Sidebar", SIDEBAR)
		doc.update(data)
		doc.save(ignore_permissions=True)
	else:
		frappe.get_doc(data).insert(ignore_permissions=True)


def _ensure_workspace():
	chart_rows = [{"chart_name": name, "label": name} for name, *_ in CHARTS]
	links = [{"hidden": 0, "is_query_report": 0, "label": "Reports", "link_count": len(REPORTS), "link_type": "DocType", "onboard": 0, "type": "Card Break"}]
	for report, _ref in REPORTS:
		links.append(
			{
				"hidden": 0,
				"is_query_report": 1,
				"label": report,
				"link_count": 0,
				"link_to": report,
				"link_type": "Report",
				"onboard": 0,
				"type": "Link",
			}
		)

	content = [{"id": "rpt-header", "type": "header", "data": {"text": '<span class="h4">Reporting</span>', "col": 12}}]
	for name, *_ in CHARTS:
		content.append({"id": "chart-" + name.replace(" ", "-").lower(), "type": "chart", "data": {"chart_name": name, "col": 6}})
	content.append({"id": "rpt-spacer", "type": "spacer", "data": {"col": 12}})
	content.append({"id": "rpt-reports", "type": "card", "data": {"card_name": "Reports", "col": 12}})

	data = {
		"doctype": "Workspace",
		"module": MODULE,
		"label": WORKSPACE,
		"title": WORKSPACE,
		"public": 1,
		"icon": "chart",
		"sequence_id": 1,
		"charts": chart_rows,
		"links": links,
		"content": json.dumps(content, separators=(",", ":")),
	}
	if frappe.db.exists("Workspace", WORKSPACE):
		doc = frappe.get_doc("Workspace", WORKSPACE)
		doc.update(data)
		doc.save(ignore_permissions=True)
	else:
		frappe.get_doc(data).insert(ignore_permissions=True)