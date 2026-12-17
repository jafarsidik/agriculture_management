app_name = "agriculture_management"
app_title = "Agriculture Management"
app_publisher = "Jafar Sidik"
app_description = "Agriculture Management System adalah aplikasi terpadu untuk mengelola seluruh aktivitas operasional pertanian secara terstruktur, terukur, dan berbasis data. Aplikasi ini dirancang untuk membantu petani, agribisnis, maupun pengelola lahan dalam meningkatkan produktivitas, efisiensi biaya, serta memastikan kualitas hasil panen."
app_email = "jeff.sidik@gmail.com"
app_license = "mit"

# Apps
# ------------------

required_apps = ["erpnext"]

# Each item in the list will be shown as an app in the apps page
add_to_apps_screen = [
	{
		"name": "agriculture_management",
		"logo": "/assets/agriculture_management/LogoAgricultureFix.png",
		"title": "Agriculture Management",
		"route": "/desk/agriculture-management",
		#"has_permission": "agriculture_management.api.permission.has_app_permission"
	}
]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/agriculture_management/css/agriculture_management.css"
# app_include_js = "/assets/agriculture_management/js/agriculture_management.js"

# include js, css files in header of web template
# web_include_css = "/assets/agriculture_management/css/agriculture_management.css"
# web_include_js = "/assets/agriculture_management/js/agriculture_management.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "agriculture_management/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "agriculture_management/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "agriculture_management.utils.jinja_methods",
# 	"filters": "agriculture_management.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "agriculture_management.install.before_install"
# after_install = "agriculture_management.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "agriculture_management.uninstall.before_uninstall"
# after_uninstall = "agriculture_management.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "agriculture_management.utils.before_app_install"
# after_app_install = "agriculture_management.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "agriculture_management.utils.before_app_uninstall"
# after_app_uninstall = "agriculture_management.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "agriculture_management.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "agriculture_management.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

scheduler_events = {
# 	"all": [
# 		"agriculture_management.tasks.all"
# 	],
 	"daily": [
# 		"agriculture_management.tasks.daily",
	"agriculture_management.tasks.check_maintenance_due",		
	"agriculture_management.tasks.fetch_weather_data",		
	"agriculture_management.tasks.check_low_stock",
	"agriculture_management.tasks.send_plan_reminders",
	"agriculture_management.agriculture_integration.engine.retry_failed",
	"agriculture_management.agriculture_integration.engine.run_scheduled_rules",
	],
	"hourly": [
		"agriculture_management.agriculture_integration.engine.process_due_queue",
	],
	"cron": {
		"0 7 * * *": [
			"agriculture_management.tasks.notify_overdue_tasks",
		],
	},
# 	"weekly": [
# 		"agriculture_management.tasks.weekly"
# 	],
# 	"monthly": [
# 		"agriculture_management.tasks.monthly"
# 	],
}

# Document events -> integration engine (config-driven; cheap early-returns inside).
doc_events = {
	"*": {
		"after_insert": "agriculture_management.agriculture_integration.engine.on_document_event",
		"on_update": "agriculture_management.agriculture_integration.engine.on_document_event",
		"on_submit": "agriculture_management.agriculture_integration.engine.on_document_event",
		"on_cancel": "agriculture_management.agriculture_integration.engine.on_document_event",
	},
	"Employee": {
		"after_insert": "agriculture_management.employee_hooks.sync_field_officer",
		"on_update": "agriculture_management.employee_hooks.sync_field_officer",
	},
}

# Fixtures
# --------
# Diekspor dengan `bench --site <site> export-fixtures` (role + master referensi).
fixtures = [
	{"dt": "Role", "filters": [["name", "in", ["AG Manager", "AG Officer", "AG Field Officer"]]]},
	{
		"dt": "Integration Configuration",
		"filters": [
			["integration_name", "in", [
				"Farm Purchase Order -> ERPNext Purchase Order",
				"Farm Sales Order -> ERPNext Sales Order",
				"Farm Sales Order -> ERPNext Sales Invoice",
				"Farm Expense -> ERPNext Journal Entry",
				"Input Stock Record -> ERPNext Stock Entry",
				"Farm Equipment -> ERPNext Asset",
			]],
		],
	},
	{"dt": "Custom Field", "filters": [["dt", "in", ["Employee"]]]},
	{"dt": "Crop Category"},
	{"dt": "Soil Type"},
	{"dt": "Farm Activity Type"},
	{"dt": "Farm Input Category"},
	{"dt": "Harvest Grade"},
	{"dt": "Equipment Category"},
]

# Testing
# -------

# before_tests = "agriculture_management.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "agriculture_management.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "agriculture_management.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "agriculture_management.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["agriculture_management.utils.before_request"]
# after_request = ["agriculture_management.utils.after_request"]

# Job Events
# ----------
# before_job = ["agriculture_management.utils.before_job"]
# after_job = ["agriculture_management.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"agriculture_management.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

website_route_rules = [
	{"from_route": "/agriculture-management/<path:app_path>", "to_route": "agriculture-management"},
	{"from_route": "/agriculture-management", "to_route": "agriculture-management"},
	{"from_route": "/share/<path:app_path>", "to_route": "share"},
]

# Geotag DAS API
# --------------
# API lapangan untuk klien pihak ketiga (app mobile, device GPS). Modul aslinya
# `agriculture_management.field_api.api.*`. Nama publik baru `field_api.api.*`
# (ditambahkan di bawah) dan nama lama `geotag_das.api.*` tetap dialias agar klien
# yang sudah terpasang tidak putus.
override_whitelisted_methods = {
	"geotag_das.api.gis.get_features": "agriculture_management.field_api.api.gis.get_features",
	"geotag_das.api.gis.get_feature_detail": "agriculture_management.field_api.api.gis.get_feature_detail",
	"geotag_das.api.gis.get_devices": "agriculture_management.field_api.api.gis.get_devices",
	"geotag_das.api.gis.review_validation": "agriculture_management.field_api.api.gis.review_validation",
	"geotag_das.api.gis.get_field_officer_live": "agriculture_management.field_api.api.gis.get_field_officer_live",
	"geotag_das.api.gis.import_boundary": "agriculture_management.field_api.api.gis.import_boundary",
	"geotag_das.api.gis.import_status": "agriculture_management.field_api.api.gis.import_status",
	"geotag_das.api.dashboard.get_progress": "agriculture_management.field_api.api.dashboard.get_progress",
	"geotag_das.api.dashboard.get_overview": "agriculture_management.field_api.api.dashboard.get_overview",
	"geotag_das.api.field_officer.decide_device": "agriculture_management.field_api.api.field_officer.decide_device",
	"geotag_das.api.report.export_status": "agriculture_management.field_api.api.report.export_status",
	"geotag_das.api.share.get_public_view": "agriculture_management.field_api.api.share.get_public_view",
	"geotag_das.api.share.get_public_features": "agriculture_management.field_api.api.share.get_public_features",
	"geotag_das.api.auth.login_device": "agriculture_management.field_api.api.mobile.login_device",
	"geotag_das.api.mobile.get_bundle": "agriculture_management.field_api.api.mobile.get_bundle",
	"geotag_das.api.mobile.sync_batch": "agriculture_management.field_api.api.mobile.sync_batch",
	"geotag_das.api.mobile.upload_photo": "agriculture_management.field_api.api.mobile.upload_photo",
	"geotag_das.api.mobile.upload_attachment": "agriculture_management.field_api.api.mobile.upload_attachment",
	"geotag_das.api.mobile.get_evidence_targets": "agriculture_management.field_api.api.mobile.get_evidence_targets",
	"geotag_das.api.mobile.upload_evidence": "agriculture_management.field_api.api.mobile.upload_evidence",
	"geotag_das.api.weather.get_weather": "agriculture_management.field_api.api.weather.get_weather",
	"geotag_das.api.diagnosis.diagnose": "agriculture_management.field_api.api.diagnosis.diagnose",
	"geotag_das.api.traceability.get_traceability": "agriculture_management.field_api.api.traceability.get_traceability",
	"geotag_das.api.traceability.get_label": "agriculture_management.field_api.api.traceability.get_label",
	"geotag_das.api.tasks.list_tasks": "agriculture_management.field_api.api.tasks.list_tasks",
	"geotag_das.api.tasks.complete_task": "agriculture_management.field_api.api.tasks.complete_task",
}

# Alias publik baru untuk pihak ketiga; `geotag_das.api.*` dipertahankan sebagai alias.
override_whitelisted_methods.update(
	{
		key.replace("geotag_das.api.", "field_api.api."): value
		for key, value in list(override_whitelisted_methods.items())
		if key.startswith("geotag_das.api.")
	}
)

# Alias pendek `field_api.api.*` mengikuti path modul sebenarnya (termasuk `mobile.login_device`).
override_whitelisted_methods.update(
	{
		value.replace("agriculture_management.", ""): value
		for value in list(override_whitelisted_methods.values())
		if isinstance(value, str) and value.startswith("agriculture_management.field_api.api.")
	}
)
