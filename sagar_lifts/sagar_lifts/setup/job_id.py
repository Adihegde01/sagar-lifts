"""Job ID — the deployment's lifelong identifier.

The originating Sales Order's name (JOB-.####.) is stamped on every downstream
document so the whole lifecycle — delivery, billing, service, AMC — can be
traced back to one job.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def _job_id_field(insert_after, reqd=0, label="Job ID"):
	return {
		"fieldname": "job_id",
		"label": label,
		"fieldtype": "Link",
		"options": "Sales Order",
		"reqd": reqd,
		"insert_after": insert_after,
		"in_standard_filter": 1,
		"description": "The deployment's lifelong identifier — its originating Sales Order (Job Number)",
	}


def _job_number_field(insert_after="job_id"):
	return {
		"fieldname": "job_number",
		"label": "Job Number",
		"fieldtype": "Data",
		"fetch_from": "job_id.job_number",
		"read_only": 1,
		"insert_after": insert_after,
	}


def _job_name_field(insert_after="job_id"):
	return {
		"fieldname": "job_name",
		"label": "Job Name",
		"fieldtype": "Data",
		"fetch_from": "job_id.job_name",
		"read_only": 1,
		"insert_after": insert_after,
		"description": "Fetched from the Job — keeps the deployment identifiable end to end",
	}


CUSTOM_FIELDS = {
	"Delivery Note": [
		_job_id_field("customer_name", reqd=1, label="Linked Sales Order"),
		# No job_number here — Sales Order's own job_number defaults to the
		# order's own name (doc_events.sales_order_set_job_number), so it
		# duplicated Job ID's value verbatim. Dropped 2026-09-30.
		_job_name_field(insert_after="job_id"),
	],
	# Maintenance Visit, Purchase Invoice and Sales Invoice own their own
	# job_id/job_number/job_name — see setup/maintenance_visit.py,
	# setup/purchase_invoice.py and setup/sales_invoice.py
	"Contract": [_job_id_field("party_full_name")],
	# each job's own BOM (doc_events.sales_order_create_bom_skeleton)
	"BOM": [_job_id_field("project")],
}


def setup_job_id_links():
	# Drop the now-redundant Job Number field this used to add to Delivery
	# Note — see the CUSTOM_FIELDS comment above.
	frappe.db.delete("Custom Field", {"dt": "Delivery Note", "fieldname": "job_number"})
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)
	frappe.clear_cache(doctype="Delivery Note")
	hide_bom_configuration_tab()


# BOM Configuration tab is not used: its settings keep their defaults
# (Is Active / Is Default on, no phantom BOM, no quality inspection). The
# sections are hidden with the tab so their fields don't fall into the
# Production Item tab.
BOM_CONFIGURATION_TAB = (
	"bom_conf_tab",
	"bom_configuration_section",
	"quality_inspection_section_break",
	"default_warehouse_section",
	"consume_components_section",
	# Production Item tab: not used either (no operations / routing, no process
	# loss, no secondary items); defaults hold (100% cost allocation, no operations).
	"cost_allocation__process_loss_section",
	"operations_section_section",
	"fg_based_section_section",
	"operations_section",
	"section_break_hygk",  # Secondary Items
	# More Info tab: currency (defaults to the company's, INR), price list and
	# the item's name/description/image (fetched from the item). Job ID and
	# Project moved to the Production Item tab (BOM_MOVES).
	"more_info_tab",
	"currency_detail",
	"production_item_info_section",
	"section_break_ouuf",
	"connections_tab",  # linked Work Orders / Job Cards etc. — not used
)


def hide_bom_configuration_tab():
	for fieldname in BOM_CONFIGURATION_TAB:
		frappe.make_property_setter(
			{
				"doctype": "BOM",
				"doctype_or_field": "DocField",
				"fieldname": fieldname,
				"property": "hidden",
				"value": "1",
				"property_type": "Check",
			},
			is_system_generated=True,
		)
	move_bom_job_fields()
	unlock_bom_components()
	frappe.clear_cache(doctype="BOM")


# Components stay editable on a submitted BOM (doc_events.bom_update_components_after_submit
# recalculates costs and limits it to Manufacturing / Admin).
BOM_ITEM_EDITABLE = (
	"item_code", "item_name", "description", "qty", "uom", "conversion_factor", "rate",
	"source_warehouse", "bom_no", "do_not_explode", "allow_alternative_item",
	"include_item_in_manufacturing", "sourced_by_supplier",
)


def unlock_bom_components():
	for doctype, fields in (("BOM", ("items",)), ("BOM Item", BOM_ITEM_EDITABLE)):
		for fieldname in fields:
			frappe.make_property_setter(
				{
					"doctype": doctype,
					"doctype_or_field": "DocField",
					"fieldname": fieldname,
					"property": "allow_on_submit",
					"value": "1",
					"property_type": "Check",
				},
				is_system_generated=True,
			)
	frappe.clear_cache(doctype="BOM Item")


# Job ID (and the job's Project) belong with the item being made, not in More Info:
# Company / Job ID / Item to Manufacture | Quantity / UOM / Project.
BOM_MOVES = (("job_id", "company"), ("project", "uom"))


def move_bom_job_fields():
	frappe.db.delete("Property Setter", {"doc_type": "BOM", "property": "field_order"})
	frappe.clear_cache(doctype="BOM")
	order = [df.fieldname for df in frappe.get_meta("BOM").fields]
	for fieldname, after in BOM_MOVES:
		if fieldname in order and after in order:
			order.remove(fieldname)
			order.insert(order.index(after) + 1, fieldname)
	frappe.make_property_setter(
		{
			"doctype": "BOM",
			"doctype_or_field": "DocType",
			"property": "field_order",
			"value": frappe.as_json(order),
			"property_type": "Text",
		},
		is_system_generated=True,
	)
