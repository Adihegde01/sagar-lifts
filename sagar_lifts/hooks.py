app_name = "sagar_lifts"
app_title = "sagar-lifts"
app_publisher = "Adi"
app_description = "sagar-lifts"
app_email = "hegdeadi01@gmail.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
add_to_apps_screen = [
	{
		"name": "sagar_lifts",
		"logo": "/assets/sagar_lifts/images/sagar-lifts-logo.svg",
		"title": "Sagar Lifts",
		"route": "/desk/sl-management",
		"has_permission": "sagar_lifts.sagar_lifts.setup.workspaces.has_app_permission",
	}
]

code_only_modules = {
	"sagar-lifts": ["SL Management"],
}

boot_session = "sagar_lifts.sagar_lifts.setup.workspaces.boot_session"

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/sagar_lifts/css/sagar_lifts.css"
# app_include_js = "/assets/sagar_lifts/js/sagar_lifts.js"

# include js, css files in header of web template
# web_include_css = "/assets/sagar_lifts/css/sagar_lifts.css"
# web_include_js = "/assets/sagar_lifts/js/sagar_lifts.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "sagar_lifts/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
doctype_js = {
	"Lead": "public/js/lead.js",
	"Quotation": "public/js/quotation.js",
	"Sales Order": "public/js/sales_order.js",
	"Sales Invoice": "public/js/sales_invoice.js",
	"Delivery Note": "public/js/delivery_note.js",
	"BOM": "public/js/bom.js",
	"Material Request": "public/js/material_request.js",
}
doctype_list_js = {"Quotation": "public/js/quotation_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "sagar_lifts/public/icons.svg"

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
jinja = {"methods": ["sagar_lifts.sagar_lifts.invoice_print.milestone_bill"]}
# jinja = {
# 	"methods": "sagar_lifts.utils.jinja_methods",
# 	"filters": "sagar_lifts.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "sagar_lifts.install.before_install"
after_install = [
	"sagar_lifts.sagar_lifts.setup.roles.after_install",
	"sagar_lifts.sagar_lifts.setup.lift_models.setup_lift_models",
	"sagar_lifts.sagar_lifts.setup.sales_order.setup_sales_order_customization",
	"sagar_lifts.sagar_lifts.setup.job_id.setup_job_id_links",
	"sagar_lifts.sagar_lifts.setup.delivery_note.setup_delivery_note_customization",
	"sagar_lifts.sagar_lifts.setup.maintenance_visit.setup_maintenance_visit_customization",
	"sagar_lifts.sagar_lifts.setup.purchase_invoice.setup_purchase_invoice_customization",
	"sagar_lifts.sagar_lifts.setup.purchase_order.setup_purchase_order_customization",
	"sagar_lifts.sagar_lifts.setup.purchase_receipt.setup_purchase_receipt_customization",
	"sagar_lifts.sagar_lifts.setup.sales_invoice.setup_sales_invoice_customization",
	"sagar_lifts.sagar_lifts.setup.payment_entry.setup_payment_entry_customization",
	"sagar_lifts.sagar_lifts.setup.maintenance_schedule.setup_maintenance_schedule_customization",
	"sagar_lifts.sagar_lifts.setup.stock_entry.setup_stock_entry_customization",
	"sagar_lifts.sagar_lifts.setup.deployment_workflow.setup_deployment_workflow",
	"sagar_lifts.sagar_lifts.setup.po_approval_workflow.setup_po_approval_workflow",
	"sagar_lifts.sagar_lifts.setup.photos.setup_photos",
	"sagar_lifts.sagar_lifts.setup.role_permissions.setup_role_permissions",
	"sagar_lifts.sagar_lifts.setup.naming_series.setup_naming_series",
	"sagar_lifts.sagar_lifts.setup.print_formats.setup_print_formats",
	"sagar_lifts.sagar_lifts.setup.warehouses.setup_warehouses",
	"sagar_lifts.sagar_lifts.setup.customer.setup_customer_customization",
	"sagar_lifts.sagar_lifts.setup.dashboards.setup_dashboards",
	"sagar_lifts.sagar_lifts.setup.client_scripts.setup_client_scripts",
	"sagar_lifts.sagar_lifts.setup.workspaces.setup_workspaces",
	"sagar_lifts.sagar_lifts.setup.notifications.setup_notifications",
	"sagar_lifts.sagar_lifts.setup.users.setup_users",
	"sagar_lifts.sagar_lifts.setup.role_profiles.setup_role_profiles",
	"sagar_lifts.sagar_lifts.setup.sales_module_crm.setup_sales_module_crm_fields",
	"sagar_lifts.sagar_lifts.setup.lead_sources.setup_lead_sources",
	"sagar_lifts.sagar_lifts.setup.sales_module_notifications.setup_sales_module_notifications",
	"sagar_lifts.sagar_lifts.setup.sales_module_reports.setup_sales_module_reports",
]

after_migrate = [
	"sagar_lifts.sagar_lifts.setup.workspaces.sync_after_migrate",
]

# Uninstallation
# ------------

# before_uninstall = "sagar_lifts.uninstall.before_uninstall"
# after_uninstall = "sagar_lifts.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "sagar_lifts.utils.before_app_install"
# after_app_install = "sagar_lifts.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "sagar_lifts.utils.before_app_uninstall"
# after_app_uninstall = "sagar_lifts.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "sagar_lifts.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "sagar_lifts.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# Sales guide Section 9: Scouters, Callers and Seniors see only their own records
permission_query_conditions = {
	"Lead": "sagar_lifts.sagar_lifts.sales_permissions.lead_query",
	"SL Scout Report": "sagar_lifts.sagar_lifts.sales_permissions.scout_report_query",
	"SL Quotation Request": "sagar_lifts.sagar_lifts.sales_permissions.quotation_request_query",
	"Quotation": "sagar_lifts.sagar_lifts.sales_permissions.quotation_query",
	"SL Incentive Record": "sagar_lifts.sagar_lifts.sales_permissions.incentive_record_query",
}
has_permission = {
	dt: "sagar_lifts.sagar_lifts.sales_permissions.has_own_record_permission"
	for dt in ("Lead", "SL Scout Report", "SL Quotation Request", "Quotation", "SL Incentive Record")
}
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

doc_events = {
	"Customer": {
		"after_insert": "sagar_lifts.sagar_lifts.sales_handoff.customer_link_lead_address",
	},
	"Lead": {
		"before_validate": "sagar_lifts.sagar_lifts.doc_events.lead_before_validate",
		"on_update": [
			"sagar_lifts.sagar_lifts.doc_events.lead_log_call_comment",
			"sagar_lifts.sagar_lifts.setup.sales_reminders.followup_set_for_today",
		],
	},
	"Quotation": {
		"validate": "sagar_lifts.sagar_lifts.doc_events.quotation_ensure_taxes_and_caller",
		"on_update": [
			"sagar_lifts.sagar_lifts.doc_events.quotation_sync_caller_assignment",
			"sagar_lifts.sagar_lifts.doc_events.quotation_notify_involved_on_change",
			"sagar_lifts.sagar_lifts.setup.sales_reminders.followup_set_for_today",
		],
		"before_change": "sagar_lifts.sagar_lifts.doc_events.quotation_guard_won_lost",
		"before_update_after_submit": [
			"sagar_lifts.sagar_lifts.doc_events.quotation_guard_won_lost",
			"sagar_lifts.sagar_lifts.doc_events.quotation_validate_admin_edit_after_submit",
		],
		"on_update_after_submit": [
			"sagar_lifts.sagar_lifts.doc_events.quotation_sync_caller_assignment",
			"sagar_lifts.sagar_lifts.doc_events.quotation_notify_involved_on_change",
			"sagar_lifts.sagar_lifts.setup.sales_reminders.followup_set_for_today",
		],
		"on_submit": [
			"sagar_lifts.sagar_lifts.doc_events.quotation_mark_request_generated",
			"sagar_lifts.sagar_lifts.doc_events.quotation_sync_caller_assignment",
		],
	},
	"Sales Order": {
		"validate": [
			"sagar_lifts.sagar_lifts.doc_events.sales_order_set_job_number",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_copy_contact",
			"sagar_lifts.sagar_lifts.milestone_billing.sales_order_sync_milestone_status",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_set_collection_lead",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_validate_same_collection_lead",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_validate_contract_value",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_validate_milestone_total",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_set_amc_start_date",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_set_dispatch_cleared",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_stamp_deployment_status",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_set_total_outstanding",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_propagate_outstanding_flag",
			"sagar_lifts.sagar_lifts.doc_events.validate_conditional_mandatory",
		],
		# Frappe only runs "validate" for the save/submit actions — editing a
		# field on an *already-submitted* order (the normal case: Manufacturing
		# fills Handover Date weeks after the order was submitted) goes through
		# "update_after_submit" instead, which never calls "validate" at all.
		# Without this, amc_start_date (and job_number, as a safety net) would
		# never actually fill in during real use. Confirmed live — see commit.
		"before_update_after_submit": [
			"sagar_lifts.sagar_lifts.doc_events.sales_order_set_job_number",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_copy_contact",
			"sagar_lifts.sagar_lifts.milestone_billing.sales_order_sync_milestone_status",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_validate_contract_value",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_set_amc_start_date",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_set_dispatch_cleared",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_stamp_deployment_status",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_set_total_outstanding",
			"sagar_lifts.sagar_lifts.doc_events.sales_order_propagate_outstanding_flag",
			"sagar_lifts.sagar_lifts.doc_events.validate_conditional_mandatory",
		],
		"on_submit": [
			"sagar_lifts.sagar_lifts.doc_events.sales_order_create_project",
			"sagar_lifts.sagar_lifts.automations.sales_order_on_confirm",
			"sagar_lifts.sagar_lifts.sales_handoff.sales_order_confirm_opportunity",
		],
		"on_cancel": "sagar_lifts.sagar_lifts.sales_handoff.sales_order_unconfirm_opportunity",
		"on_update_after_submit": "sagar_lifts.sagar_lifts.automations.sales_order_on_handover",
	},
	"Sales Invoice": {
		"before_insert": "sagar_lifts.sagar_lifts.doc_events.sales_invoice_set_naming_series",
		"validate": [
			"sagar_lifts.sagar_lifts.doc_events.sales_invoice_fill_milestone",
			"sagar_lifts.sagar_lifts.doc_events.sales_invoice_warn_previous_pi_unpaid",
			"sagar_lifts.sagar_lifts.doc_events.sales_invoice_set_amc_period",
			"sagar_lifts.sagar_lifts.doc_events.sales_invoice_validate_pi_to_ti",
			"sagar_lifts.sagar_lifts.doc_events.sales_invoice_set_outstanding_tracking",
			"sagar_lifts.sagar_lifts.doc_events.sales_invoice_set_collection_defaults",
			"sagar_lifts.sagar_lifts.doc_events.validate_conditional_mandatory",
		],
		# Collection tab is filled on submitted invoices — validate doesn't run then.
		"before_update_after_submit": [
			"sagar_lifts.sagar_lifts.doc_events.sales_invoice_set_collection_defaults",
			"sagar_lifts.sagar_lifts.doc_events.validate_conditional_mandatory",
		],
		"before_submit": "sagar_lifts.sagar_lifts.doc_events.sales_invoice_require_outstanding_acknowledgement",
		"on_submit": [
			"sagar_lifts.sagar_lifts.milestone_billing.sales_invoice_sync_milestone_status",
			"sagar_lifts.sagar_lifts.automations.sales_invoice_log_previous_unpaid",
		],
		"on_cancel": "sagar_lifts.sagar_lifts.milestone_billing.sales_invoice_sync_milestone_status",
	},
	"Payment Entry": {
		"on_submit": "sagar_lifts.sagar_lifts.milestone_billing.payment_entry_sync_milestone_status",
		"on_cancel": "sagar_lifts.sagar_lifts.milestone_billing.payment_entry_sync_milestone_status",
	},
	"Material Request": {
		"on_submit": "sagar_lifts.sagar_lifts.automations.material_request_submitted_alert",
	},
	"Purchase Order": {
		"validate": [
			"sagar_lifts.sagar_lifts.doc_events.purchase_order_set_job_id",
			"sagar_lifts.sagar_lifts.doc_events.purchase_order_stamp_approval",
			"sagar_lifts.sagar_lifts.doc_events.validate_conditional_mandatory",
		],
		"on_update": "sagar_lifts.sagar_lifts.automations.purchase_order_approval_alerts",
		"on_update_after_submit": "sagar_lifts.sagar_lifts.automations.purchase_order_approval_alerts",
	},
	"Purchase Receipt": {
		"validate": [
			"sagar_lifts.sagar_lifts.doc_events.purchase_receipt_set_job_id",
			"sagar_lifts.sagar_lifts.doc_events.validate_conditional_mandatory",
		],
		"on_submit": "sagar_lifts.sagar_lifts.automations.purchase_receipt_material_received",
	},
	"Purchase Invoice": {
		"validate": [
			"sagar_lifts.sagar_lifts.doc_events.purchase_invoice_set_manufacturing_approval",
			"sagar_lifts.sagar_lifts.doc_events.purchase_invoice_set_difference_amount",
			"sagar_lifts.sagar_lifts.doc_events.purchase_invoice_set_labour_bill_tracking",
			"sagar_lifts.sagar_lifts.doc_events.validate_conditional_mandatory",
		],
		"on_submit": "sagar_lifts.sagar_lifts.doc_events.purchase_invoice_update_order_labour_bills",
		"on_update": "sagar_lifts.sagar_lifts.automations.purchase_invoice_payment_task",
		"on_update_after_submit": "sagar_lifts.sagar_lifts.automations.purchase_invoice_payment_task",
		"on_cancel": "sagar_lifts.sagar_lifts.doc_events.purchase_invoice_update_order_labour_bills",
	},
	"Maintenance Visit": {
		"before_validate": "sagar_lifts.sagar_lifts.doc_events.maintenance_visit_add_purpose",
		"validate": [
			"sagar_lifts.sagar_lifts.doc_events.maintenance_visit_set_quarter",
			"sagar_lifts.sagar_lifts.doc_events.maintenance_visit_set_total_hours",
			"sagar_lifts.sagar_lifts.doc_events.maintenance_visit_set_schedule_variance",
			"sagar_lifts.sagar_lifts.doc_events.maintenance_visit_set_signature_received",
			"sagar_lifts.sagar_lifts.doc_events.maintenance_visit_set_breakdown_times",
			"sagar_lifts.sagar_lifts.doc_events.maintenance_visit_validate_date",
			"sagar_lifts.sagar_lifts.doc_events.maintenance_visit_validate_technician",
			"sagar_lifts.sagar_lifts.doc_events.validate_conditional_mandatory",
		],
		"on_submit": [
			"sagar_lifts.sagar_lifts.automations.maintenance_visit_last_pm_of_quarter",
			"sagar_lifts.sagar_lifts.automations.maintenance_visit_bill_spares",
		],
	},
	"Delivery Note": {
		"validate": [
			"sagar_lifts.sagar_lifts.doc_events.validate_conditional_mandatory",
			"sagar_lifts.sagar_lifts.automations.delivery_note_check_bom_qty",
			"sagar_lifts.sagar_lifts.automations.delivery_note_eway_bill",
			"sagar_lifts.sagar_lifts.automations.delivery_note_signed_challan_check",
		],
		"before_update_after_submit": "sagar_lifts.sagar_lifts.automations.delivery_note_signed_challan_check",
		"on_update": "sagar_lifts.sagar_lifts.automations.delivery_note_eway_bill_alert",
		"before_submit": [
			"sagar_lifts.sagar_lifts.automations.delivery_note_require_advance",
			"sagar_lifts.sagar_lifts.automations.delivery_note_eway_bill_before_submit",
		],
		"on_submit": [
			"sagar_lifts.sagar_lifts.automations.delivery_note_signed_challan",
			"sagar_lifts.sagar_lifts.automations.delivery_note_billing_alert_once",
		],
		"on_update_after_submit": "sagar_lifts.sagar_lifts.automations.delivery_note_signed_challan",
	},
	"BOM": {
		"on_trash": "sagar_lifts.sagar_lifts.automations.bom_unlink_from_order",
		"before_validate": "sagar_lifts.sagar_lifts.automations.bom_before_validate",
		"before_update_after_submit": "sagar_lifts.sagar_lifts.doc_events.bom_update_components_after_submit",
		"before_cancel": "sagar_lifts.sagar_lifts.automations.bom_before_cancel",
		"before_submit": "sagar_lifts.sagar_lifts.automations.bom_require_stock",
		"on_submit": "sagar_lifts.sagar_lifts.automations.bom_set_order_job_bom",
	},
	# a closed job step assigns the next one (stage-by-stage notifications)
	"Task": {
		"on_update": "sagar_lifts.sagar_lifts.doc_events.task_assign_next_steps",
	},
}

# Scheduled Tasks
# ---------------

# .SL_FY. in a naming series -> Indian FY of the posting date, e.g. 26-27
naming_series_variables = {"SL_FY": "sagar_lifts.sagar_lifts.amc_calendar.naming_fy"}

scheduler_events = {
	"daily": [
		"sagar_lifts.sagar_lifts.tasks.flag_overdue_amc_billing",
		"sagar_lifts.sagar_lifts.tasks.flag_overdue_pm_visits",
		"sagar_lifts.sagar_lifts.tasks.refresh_invoice_escalation",
		"sagar_lifts.sagar_lifts.tasks.reopen_expired_quotations",
		"sagar_lifts.sagar_lifts.automations.start_amc_after_free_period",
		"sagar_lifts.sagar_lifts.automations.amc_quarter_end",
	],
	"cron": {
		# Daily 09:00 — notify callers of clients due for follow-up today
		"0 9 * * *": ["sagar_lifts.sagar_lifts.setup.sales_reminders.send_daily_caller_followup_notifications"],
		# Mondays 09:00 — weekly CL / Accounts Caller review reminders to SL Admin
		"0 9 * * 1": [
			"sagar_lifts.sagar_lifts.collection.send_weekly_review_reminders",
			"sagar_lifts.sagar_lifts.setup.sales_reminders.send_monday_sales_reminders",
		],
		# Fridays 09:00 — weekly sales review reminder to SL Admin
		"0 9 * * 5": ["sagar_lifts.sagar_lifts.setup.sales_reminders.send_friday_sales_reminders"],
	},
}

# Testing
# -------

# before_tests = "sagar_lifts.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "sagar_lifts.custom.task.CustomTaskMixin"
# }
override_doctype_class = {
	"Lead": "sagar_lifts.sagar_lifts.doc_events.SLLead",
	"Notification": "sagar_lifts.sagar_lifts.doc_events.SLNotification",
	"Sales Order": "sagar_lifts.sagar_lifts.doc_events.SLSalesOrder",
}

# Overriding Methods
# ------------------------------
#
override_whitelisted_methods = {
	# Quotation -> Sales Order pre-fills the job from the CRM Lead/Opportunity
	"erpnext.selling.doctype.quotation.quotation.make_sales_order": "sagar_lifts.sagar_lifts.sales_handoff.make_sales_order",
}
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "sagar_lifts.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "sagar_lifts.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["sagar_lifts.utils.before_request"]
# after_request = ["sagar_lifts.utils.after_request"]

# Job Events
# ----------
# before_job = ["sagar_lifts.utils.before_job"]
# after_job = ["sagar_lifts.utils.after_job"]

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
# 	"sagar_lifts.auth.validate"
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

