"""Sales Order customisation for Sagar Lifts — Construction Lift Order.

All business fields live directly on the standard Sales Order (no new doctype).
Shipped as Custom Fields + Property Setters so every site gets them on
install / migrate.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

# only ==, !=, &&, ||, ! — doc_events._depends_on_holds evaluates it in Python too
REINSTALL = 'eval:doc.lift_type=="Re-erection" || doc.lift_type=="Reinstalling of Construction Lift" || doc.lift_model=="Reinstalling"'

CUSTOM_FIELDS = {
	"Sales Order": [
		# --- Job Reference (Details tab, right under Customer) -----------------
		# Was the first two fields of the Lift Order tab — moved here because
		# nobody saw them by default (client feedback: "New Job number is not
		# showing up by default"). The fields themselves were never broken —
		# job_number does auto-fill to the order's own name on first save
		# (doc_events.sales_order_set_job_number) — they were just one tab away
		# from where people actually look.
		{
			"fieldname": "sl_job_reference_section",
			"label": "Job Reference",
			"fieldtype": "Section Break",
			"insert_after": "amended_from",
		},
		{
			"fieldname": "job_number",
			"label": "Job Number",
			"fieldtype": "Data",
			"read_only": 0,
			"allow_on_submit": 1,
			"description": "Defaults to the auto-assigned Job Number — the identifier that travels with this deployment for its whole life",
			"insert_after": "sl_job_reference_section",
		},
		{
			"fieldname": "sl_job_reference_col",
			"fieldtype": "Column Break",
			"insert_after": "job_number",
		},
		{
			"fieldname": "job_name",
			"label": "Job Name",
			"fieldtype": "Data",
			"reqd": 1,
			"description": 'e.g. "ABC Constructions — Bangalore — SC200/200"',
			"insert_after": "sl_job_reference_col",
		},
		# --- Lift Order tab ---------------------------------------------------
		{
			"fieldname": "sl_lift_order_tab",
			"label": "Lift Order",
			"fieldtype": "Tab Break",
			# Right after the Details tab, before Address & Contact.
			"insert_after": "pricing_rules",
		},
		{
			"fieldname": "sl_lift_details_section",
			"label": "Lift Details",
			"fieldtype": "Section Break",
			"insert_after": "sl_lift_order_tab",
		},
		{
			"fieldname": "lift_type",
			"label": "Lift Type",
			"fieldtype": "Select",
			"options": "\nConstruction Lift\nReinstalling of Construction Lift\nFire Evacuation Lift\nHome Lift\nPassenger Lift\nGoods Lift\nCar Lift\nDumb Waiter Lift\nAMC Only\nConstruction\nPermanent\nRe-erection\nDismantling",
			"reqd": 1,
			"insert_after": "sl_lift_details_section",
		},
		{
			"fieldname": "lift_model",
			"label": "Lift Model",
			"fieldtype": "Link",
			"options": "Item",
			"reqd": 1,
			"description": "Lift-model items only",
			# setup/lift_models.py
			"link_filters": '[["Item","item_group","descendants of (inclusive)","Lift Models"]]',
			"insert_after": "lift_type",
		},
		{
			"fieldname": "lift_height",
			"label": "Lift Height (m)",
			"fieldtype": "Float",
			"reqd": 1,
			"insert_after": "lift_model",
		},
		{
			"fieldname": "sl_lift_details_col",
			"fieldtype": "Column Break",
			"insert_after": "lift_height",
		},
		{
			"fieldname": "capacity_kg",
			"label": "Capacity (kg)",
			"fieldtype": "Float",
			"reqd": 1,
			"insert_after": "sl_lift_details_col",
		},
		{
			"fieldname": "cabin_size",
			"label": "Cabin Size",
			"fieldtype": "Data",
			"reqd": 1,
			"description": "e.g. 1.5m × 1.3m",
			"insert_after": "capacity_kg",
		},
		{
			"fieldname": "job_bom",
			"label": "Job BOM",
			"fieldtype": "Link",
			"options": "BOM",
			"read_only": 1,
			"allow_on_submit": 1,
			"description": "This job's own Bill of Materials, made when the order is confirmed",
			"insert_after": "cabin_size",
		},
		# --- Lift Specifications -----------------------------------------------
		{
			"fieldname": "sl_lift_specs_section",
			"label": "Lift Specifications",
			"fieldtype": "Section Break",
			"insert_after": "job_bom",
		},
		{
			"fieldname": "lift_serial_number",
			"label": "Lift Serial Number",
			"fieldtype": "Data",
			"insert_after": "sl_lift_specs_section",
		},
		{
			"fieldname": "number_of_floors",
			"label": "Number of Floors",
			"fieldtype": "Int",
			"insert_after": "lift_serial_number",
		},
		{
			"fieldname": "number_of_stops",
			"label": "Number of Stops",
			"fieldtype": "Int",
			"insert_after": "number_of_floors",
		},
		{
			"fieldname": "passenger_capacity",
			"label": "Passenger Capacity",
			"fieldtype": "Int",
			"insert_after": "number_of_stops",
		},
		{
			"fieldname": "machine_unit",
			"label": "Machine Unit",
			"fieldtype": "Select",
			"options": "\nHydraulic\nTraction",
			"insert_after": "passenger_capacity",
		},
		{
			"fieldname": "control_panel_type",
			"label": "Control Panel Type",
			"fieldtype": "Data",
			"insert_after": "machine_unit",
		},
		{
			"fieldname": "speed",
			"label": "Speed (m/min)",
			"fieldtype": "Float",
			"insert_after": "control_panel_type",
		},
		{
			"fieldname": "cabin_finish",
			"label": "Cabin Finish",
			"fieldtype": "Data",
			"insert_after": "speed",
		},
		{
			"fieldname": "motor_power_kw",
			"label": "Motor Power (kW)",
			"fieldtype": "Float",
			"insert_after": "cabin_finish",
		},
		{
			"fieldname": "cage_configuration",
			"label": "Cage Configuration",
			"fieldtype": "Data",
			"insert_after": "motor_power_kw",
		},
		{
			"fieldname": "sl_lift_specs_col",
			"fieldtype": "Column Break",
			"insert_after": "cage_configuration",
		},
		{
			"fieldname": "car_door",
			"label": "Car Door",
			"fieldtype": "Data",
			"description": "Door type",
			"insert_after": "sl_lift_specs_col",
		},
		{
			"fieldname": "total_car_doors",
			"label": "Total Car Doors",
			"fieldtype": "Int",
			"insert_after": "car_door",
		},
		{
			"fieldname": "landing_door",
			"label": "Landing Door",
			"fieldtype": "Data",
			"description": "Door type",
			"insert_after": "total_car_doors",
		},
		{
			"fieldname": "total_landing_doors",
			"label": "Total Landing Doors",
			"fieldtype": "Int",
			"insert_after": "landing_door",
		},
		{
			"fieldname": "scaffolding_by",
			"label": "Scaffolding By",
			"fieldtype": "Select",
			"options": "\nSCL\nClient",
			"insert_after": "total_landing_doors",
		},
		{
			"fieldname": "license_document_received",
			"label": "License Document Received",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"insert_after": "scaffolding_by",
		},
		{
			"fieldname": "gad_signed",
			"label": "GAD Signed",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"description": "General Arrangement Drawing signed by client",
			"insert_after": "license_document_received",
		},
		{
			"fieldname": "special_specifications",
			"label": "Special Specifications",
			"fieldtype": "Small Text",
			"insert_after": "gad_signed",
		},
		# --- Documents ----------------------------------------------------------
		# The order's paperwork, uploadable any time, also after the order is
		# confirmed. Anything else goes in the sidebar's Attachments.
		{
			"fieldname": "sl_documents_section",
			"label": "Documents",
			"fieldtype": "Section Break",
			"insert_after": "special_specifications",
		},
		{
			"fieldname": "client_po_document",
			"label": "Client Work Order / PO",
			"fieldtype": "Attach",
			"allow_on_submit": 1,
			"insert_after": "sl_documents_section",
		},
		{
			"fieldname": "gad_document",
			"label": "GAD Drawing",
			"fieldtype": "Attach",
			"allow_on_submit": 1,
			"insert_after": "client_po_document",
		},
		{
			"fieldname": "sl_documents_col",
			"fieldtype": "Column Break",
			"insert_after": "gad_document",
		},
		{
			"fieldname": "license_document",
			"label": "License Document",
			"fieldtype": "Attach",
			"allow_on_submit": 1,
			"insert_after": "sl_documents_col",
		},
		{
			"fieldname": "other_document",
			"label": "Other Document",
			"fieldtype": "Attach",
			"allow_on_submit": 1,
			"insert_after": "license_document",
		},
		# --- Site & Developer Details ------------------------------------------
		# Developer = the Customer; name/number/email/GSTIN auto-fill from it
		# but stay editable per order.
		{
			"fieldname": "sl_site_developer_section",
			"label": "Site and Developer Details",
			"fieldtype": "Section Break",
			"insert_after": "other_document",
		},
		{
			"fieldname": "developer_name",
			"label": "Developer Name",
			"fieldtype": "Data",
			"reqd": 0,
			# Required on drafts only, so records submitted before this field
			# existed can still be updated (workflow moves, after-submit edits).
			"mandatory_depends_on": "eval:doc.docstatus==0",
			"fetch_from": "customer.customer_name",
			"fetch_if_empty": 1,
			"insert_after": "sl_site_developer_section",
		},
		{
			"fieldname": "developer_contact_person",
			"label": "Developer Contact Person",
			"fieldtype": "Data",
			"reqd": 0,
			# Required on drafts only, so records submitted before this field
			# existed can still be updated (workflow moves, after-submit edits).
			"mandatory_depends_on": "eval:doc.docstatus==0",
			"insert_after": "developer_name",
		},
		{
			"fieldname": "developer_contact_number",
			"label": "Developer Contact Number",
			"fieldtype": "Data",
			"options": "Phone",
			"reqd": 0,
			# Required on drafts only, so records submitted before this field
			# existed can still be updated (workflow moves, after-submit edits).
			"mandatory_depends_on": "eval:doc.docstatus==0",
			"fetch_from": "customer.mobile_no",
			"fetch_if_empty": 1,
			"insert_after": "developer_contact_person",
		},
		{
			"fieldname": "developer_email",
			"label": "Developer Email",
			"fieldtype": "Data",
			"options": "Email",
			"fetch_from": "customer.email_id",
			"fetch_if_empty": 1,
			"insert_after": "developer_contact_number",
		},
		{
			"fieldname": "developer_gstin",
			"label": "Developer GSTIN",
			"fieldtype": "Data",
			"fetch_from": "customer.gstin",
			"fetch_if_empty": 1,
			"insert_after": "developer_email",
		},
		{
			"fieldname": "site_engineer_name",
			"label": "Site Engineer Name",
			"fieldtype": "Data",
			"insert_after": "developer_gstin",
		},
		{
			"fieldname": "site_engineer_number",
			"label": "Site Engineer Number",
			"fieldtype": "Data",
			"options": "Phone",
			"insert_after": "site_engineer_name",
		},
		{
			"fieldname": "sl_site_developer_col",
			"fieldtype": "Column Break",
			"insert_after": "site_engineer_number",
		},
		{
			"fieldname": "site_name",
			"label": "Site Name",
			"fieldtype": "Data",
			"reqd": 0,
			# Required on drafts only, so records submitted before this field
			# existed can still be updated (workflow moves, after-submit edits).
			"mandatory_depends_on": "eval:doc.docstatus==0",
			"insert_after": "sl_site_developer_col",
		},
		{
			"fieldname": "gstin",
			"label": "GSTIN / UIN",
			"fieldtype": "Data",
			"insert_after": "site_name",
		},
		{
			"fieldname": "site_gst_category",
			"label": "GST Category",
			"fieldtype": "Select",
			"hidden": 1,
			"options": "Registered Regular\nRegistered Composition\nUnregistered\nSEZ\nOverseas\nDeemed Export\nUIN Holders\nTax Deductor\nTax Collector\nInput Service Distributor",
			"default": "Unregistered",
			"insert_after": "gstin",
		},
		{
			"fieldname": "site_pin_code",
			"label": "Postal Code",
			"fieldtype": "Data",
			"reqd": 0,
			"mandatory_depends_on": "eval:doc.docstatus==0",
			"insert_after": "site_gst_category",
		},
		{
			"fieldname": "site_address_line_1",
			"label": "Address Line 1",
			"fieldtype": "Data",
			"reqd": 0,
			# Required on drafts only, so records submitted before this field
			# existed can still be updated (workflow moves, after-submit edits).
			"mandatory_depends_on": "eval:doc.docstatus==0",
			"insert_after": "site_pin_code",
		},
		{
			"fieldname": "site_address_line_2",
			"label": "Address Line 2",
			"fieldtype": "Data",
			"insert_after": "site_address_line_1",
		},
		{
			"fieldname": "site_city",
			"label": "City/Town",
			"fieldtype": "Data",
			"reqd": 0,
			# Required on drafts only, so records submitted before this field
			# existed can still be updated (workflow moves, after-submit edits).
			"mandatory_depends_on": "eval:doc.docstatus==0",
			"insert_after": "site_address_line_2",
		},
		{
			"fieldname": "site_state",
			"label": "State/Province",
			"fieldtype": "Data",
			"reqd": 0,
			"mandatory_depends_on": "eval:doc.docstatus==0",
			"insert_after": "site_city",
		},
		{
			"fieldname": "site_country",
			"label": "Country",
			"fieldtype": "Link",
			"options": "Country",
			"default": "India",
			"reqd": 0,
			"mandatory_depends_on": "eval:doc.docstatus==0",
			"insert_after": "site_state",
		},
		{
			"fieldname": "site_contact_person",
			"label": "Site Contact Person",
			"fieldtype": "Data",
			"insert_after": "site_country",
		},
		{
			"fieldname": "site_contact_number",
			"label": "Site Contact Number",
			"fieldtype": "Data",
			"options": "Phone",
			"insert_after": "site_contact_person",
		},
		# --- Contact (ERPNext's own contact fields, filled from the Quotation) --
		# Anchored to contact_email so the custom-field chain above is untouched;
		# the Manufacturing tab layout lists the fields after this section.
		{
			"fieldname": "sl_contact_section",
			"label": "Contact",
			"fieldtype": "Section Break",
			"insert_after": "contact_email",
		},
		{"fieldname": "sl_contact_col", "fieldtype": "Column Break", "insert_after": "sl_contact_section"},
		# --- Commercial Terms -------------------------------------------------
		{
			"fieldname": "sl_commercial_terms_section",
			"label": "Commercial Terms",
			"fieldtype": "Section Break",
			"insert_after": "site_contact_number",
		},
		{
			"fieldname": "contract_value",
			"label": "Contract Value (₹)",
			"fieldtype": "Currency",
			"reqd": 1,
			"read_only": 0,
			"description": "Enter the order's Contract Value (₹)",
			"insert_after": "sl_commercial_terms_section",
		},
		{
			"fieldname": "contract_value_in_words",
			"label": "Contract Value in Words",
			# Small Text, not Data: money_in_words() output is an open-ended
			# sentence (can exceed 140 chars for crore-range amounts), and
			# Text-type columns store off-page — they don't count toward
			# MariaDB's 64 KB row-size limit the way a Data/varchar does.
			"fieldtype": "Small Text",
			"read_only": 0,
			"description": "Auto-filled from Contract Value",
			"insert_after": "contract_value",
		},
		{
			"fieldname": "contract_gst_amount",
			"label": "GST @ 18% (₹)",
			"fieldtype": "Currency",
			"read_only": 1,
			"description": "18% GST calculated on Contract Value",
			"insert_after": "contract_value_in_words",
		},
		{
			"fieldname": "contract_total_with_tax",
			"label": "Total Value with GST (₹)",
			"fieldtype": "Currency",
			"read_only": 1,
			"description": "Contract Value + 18% GST",
			"insert_after": "contract_gst_amount",
		},
		{
			"fieldname": "jumping_rate",
			"label": "Jumping Rate (₹ per jump)",
			"fieldtype": "Currency",
			"reqd": 1,
			"allow_on_submit": 1,
			"description": "Enter 0 if not yet decided — Admin can fill this in later",
			"insert_after": "contract_total_with_tax",
		},
		{
			"fieldname": "jumping_rate_gst_amount",
			"label": "Jumping Rate GST @ 18% (₹)",
			"fieldtype": "Currency",
			"read_only": 1,
			"allow_on_submit": 1,
			"depends_on": "eval:flt(doc.jumping_rate) > 0",
			"insert_after": "jumping_rate",
		},
		{
			"fieldname": "jumping_rate_with_gst",
			"label": "Jumping Rate with GST (₹)",
			"fieldtype": "Currency",
			"read_only": 1,
			"allow_on_submit": 1,
			"depends_on": "eval:flt(doc.jumping_rate) > 0",
			"insert_after": "jumping_rate_gst_amount",
		},
		{
			"fieldname": "jumping_rate_decided",
			"label": "Jumping Rate Decided",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"insert_after": "jumping_rate_with_gst",
		},
		{
			"fieldname": "free_maintenance_months",
			"label": "Free Maintenance Months",
			"fieldtype": "Int",
			"reqd": 1,
			"description": "0 means no free period",
			"insert_after": "jumping_rate_decided",
		},
		{
			"fieldname": "monthly_amc_rate",
			"label": "Monthly AMC Rate (₹)",
			"fieldtype": "Currency",
			"allow_on_submit": 1,
			"description": "AMC lifecycle is tracked on a Contract",
			"insert_after": "free_maintenance_months",
		},
		{
			"fieldname": "monthly_amc_gst_amount",
			"label": "Monthly AMC GST @ 18% (₹)",
			"fieldtype": "Currency",
			"read_only": 1,
			"allow_on_submit": 1,
			"depends_on": "eval:flt(doc.monthly_amc_rate) > 0",
			"insert_after": "monthly_amc_rate",
		},
		{
			"fieldname": "monthly_amc_with_gst",
			"label": "Monthly AMC Rate with GST (₹)",
			"fieldtype": "Currency",
			"read_only": 1,
			"allow_on_submit": 1,
			"depends_on": "eval:flt(doc.monthly_amc_rate) > 0",
			"insert_after": "monthly_amc_gst_amount",
		},
		{
			"fieldname": "amc_rate_decided",
			"label": "AMC Rate Decided",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"insert_after": "monthly_amc_with_gst",
		},
		{
			"fieldname": "sl_commercial_terms_col",
			"fieldtype": "Column Break",
			"insert_after": "amc_rate_decided",
		},
		{
			"fieldname": "variation_rate_applicable",
			"label": "Variation Rate Applicable",
			"fieldtype": "Check",
			"insert_after": "sl_commercial_terms_col",
		},
		{
			"fieldname": "variation_rate_details",
			"label": "Variation Rate Details",
			"fieldtype": "Small Text",
			"depends_on": "variation_rate_applicable",
			"insert_after": "variation_rate_applicable",
		},
		{
			"fieldname": "collection_lead",
			"label": "Collection Lead",
			"fieldtype": "Link",
			"options": "User",
			"reqd": 1,
			"fetch_from": "customer.collection_lead",
			"fetch_if_empty": 1,
			"description": "Auto-filled from developer — can be overridden",
			"insert_after": "variation_rate_details",
		},
		{
			"fieldname": "secondary_collection_lead",
			"label": "Secondary Collection Lead",
			"fieldtype": "Link",
			"options": "User",
			"insert_after": "collection_lead",
		},
		{
			"fieldname": "payment_terms_notes",
			"label": "Payment Terms Notes",
			"fieldtype": "Small Text",
			"insert_after": "secondary_collection_lead",
		},
		# --- Dispatch & Advance ------------------------------------------------
		{
			"fieldname": "sl_dispatch_advance_section",
			"label": "Dispatch and Advance",
			"fieldtype": "Section Break",
			"insert_after": "payment_terms_notes",
		},
		{
			"fieldname": "advance_received",
			"label": "Advance Received",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"description": "Ticked when advance payment confirmed — unlocks dispatch",
			"insert_after": "sl_dispatch_advance_section",
		},
		{
			"fieldname": "advance_received_date",
			"label": "Advance Received Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "advance_received",
		},
		{
			"fieldname": "advance_amount_received",
			"label": "Advance Amount Received (₹)",
			"fieldtype": "Currency",
			"allow_on_submit": 1,
			"insert_after": "advance_received_date",
		},
		{
			"fieldname": "advance_pi_number",
			"label": "Advance PI Number",
			"fieldtype": "Data",
			"length": 40,
			"allow_on_submit": 1,
			"insert_after": "advance_amount_received",
		},
		{
			"fieldname": "dispatch_cleared",
			"label": "Dispatch Cleared",
			"fieldtype": "Check",
			"read_only": 1,
			"allow_on_submit": 1,
			"description": "Auto: Advance Received or Dispatch Override Approved",
			"insert_after": "advance_pi_number",
		},
		{
			"fieldname": "sl_dispatch_advance_col",
			"fieldtype": "Column Break",
			"insert_after": "dispatch_cleared",
		},
		{
			"fieldname": "dispatch_override_approved",
			"label": "Dispatch Override Approved",
			"fieldtype": "Check",
			"permlevel": 1,
			"allow_on_submit": 1,
			"description": "Admin/Management ticks if dispatch is needed without advance",
			"insert_after": "sl_dispatch_advance_col",
		},
		{
			"fieldname": "dispatch_override_by",
			"label": "Dispatch Override By",
			"fieldtype": "Link",
			"options": "User",
			"read_only": 1,
			"allow_on_submit": 1,
			"description": "Auto-filled when the override is approved",
			"insert_after": "dispatch_override_approved",
		},
		{
			"fieldname": "dispatch_override_date",
			"label": "Dispatch Override Date",
			"fieldtype": "Date",
			"read_only": 1,
			"allow_on_submit": 1,
			"insert_after": "dispatch_override_by",
		},
		{
			"fieldname": "dispatch_override_reason",
			"label": "Dispatch Override Reason",
			"fieldtype": "Small Text",
			"permlevel": 1,
			"allow_on_submit": 1,
			"depends_on": "dispatch_override_approved",
			"insert_after": "dispatch_override_date",
		},
		{
			"fieldname": "expected_dispatch_date",
			"label": "Expected Dispatch Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "dispatch_override_reason",
		},
		{
			"fieldname": "actual_dispatch_date",
			"label": "Actual Dispatch Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "expected_dispatch_date",
		},
		{
			"fieldname": "challan_number",
			"label": "Challan Number",
			"fieldtype": "Data",
			"length": 40,
			"allow_on_submit": 1,
			"insert_after": "actual_dispatch_date",
		},
		# --- Installation & Handover -------------------------------------------
		{
			"fieldname": "sl_installation_handover_section",
			"label": "Installation and Handover",
			"fieldtype": "Section Break",
			"insert_after": "challan_number",
		},
		{
			"fieldname": "installation_start_date",
			"label": "Installation Start Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "sl_installation_handover_section",
		},
		{
			"fieldname": "installation_completed_date",
			"label": "Installation Completed Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "installation_start_date",
		},
		{
			"fieldname": "installation_team_lead",
			"label": "Installation Team Lead",
			"fieldtype": "Data",
			"length": 100,
			"allow_on_submit": 1,
			"insert_after": "installation_completed_date",
		},
		{
			"fieldname": "erection_contractor_name",
			"label": "Erection Contractor Name",
			"fieldtype": "Data",
			"length": 100,
			"allow_on_submit": 1,
			"insert_after": "installation_team_lead",
		},
		{
			"fieldname": "trial_run_done",
			"label": "Trial Run Done",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"insert_after": "erection_contractor_name",
		},
		{
			"fieldname": "trial_run_date",
			"label": "Trial Run Date",
			"fieldtype": "Date",
			"depends_on": "trial_run_done",
			"allow_on_submit": 1,
			"insert_after": "trial_run_done",
		},
		{
			"fieldname": "sl_installation_handover_col",
			"fieldtype": "Column Break",
			"insert_after": "trial_run_date",
		},
		{
			"fieldname": "handover_date",
			"label": "Handover Date",
			"fieldtype": "Date",
			"description": "Filled by Manufacturing when confirming handover",
			"allow_on_submit": 1,
			"insert_after": "sl_installation_handover_col",
		},
		{
			"fieldname": "handover_done_by",
			"label": "Handover Done By",
			"fieldtype": "Link",
			"options": "User",
			"allow_on_submit": 1,
			"insert_after": "handover_date",
		},
		{
			"fieldname": "developer_representative_at_handover",
			"label": "Developer Representative at Handover",
			"fieldtype": "Data",
			"length": 100,
			"allow_on_submit": 1,
			"insert_after": "handover_done_by",
		},
		{
			"fieldname": "excess_material_returned",
			"label": "Excess Material Returned",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"insert_after": "developer_representative_at_handover",
		},
		{
			"fieldname": "handover_remarks",
			"label": "Handover Remarks",
			"fieldtype": "Small Text",
			"allow_on_submit": 1,
			"insert_after": "excess_material_returned",
		},
		# --- Deployment --------------------------------------------------------
		{
			"fieldname": "sl_deployment_section",
			"label": "Deployment Status",
			"fieldtype": "Section Break",
			"insert_after": "handover_remarks",
		},
		{
			"fieldname": "deployment_status",
			"label": "Deployment Status",
			"fieldtype": "Select",
			"options": "\nDraft\nActive\nDispatched\nInstallation\nHanded Over\nAMC\nDismantled",
			"allow_on_submit": 1,
			"description": "Workflow state field",
			"insert_after": "sl_deployment_section",
		},
		{
			"fieldname": "status_last_updated",
			"label": "Status Last Updated",
			"fieldtype": "Date",
			"read_only": 1,
			"allow_on_submit": 1,
			"insert_after": "deployment_status",
		},
		{
			"fieldname": "status_updated_by",
			"label": "Status Updated By",
			"fieldtype": "Link",
			"options": "User",
			"read_only": 1,
			"allow_on_submit": 1,
			"insert_after": "sl_deployment_col",
		},
		{
			"fieldname": "sl_deployment_col",
			"fieldtype": "Column Break",
			"insert_after": "status_last_updated",
		},
		# --- AMC Details ------------------------------------------------------
		{
			"fieldname": "sl_amc_details_section",
			"label": "AMC Details",
			"fieldtype": "Section Break",
			"insert_after": "status_updated_by",
		},
		{
			"fieldname": "amc_start_date",
			"label": "AMC Start Date",
			"fieldtype": "Date",
			"description": "Auto-filled at handover: Handover Date + Free Maintenance Months",
			"allow_on_submit": 1,
			"insert_after": "sl_amc_details_section",
		},
		{
			"fieldname": "amc_end_date",
			"label": "AMC End Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "amc_start_date",
		},
		{
			"fieldname": "amc_renewal_date",
			"label": "AMC Renewal Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "amc_end_date",
		},
		{
			"fieldname": "amc_active",
			"label": "AMC Active",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"insert_after": "amc_renewal_date",
		},
		{
			"fieldname": "zone",
			"label": "Zone",
			"fieldtype": "Data",
			"length": 40,
			"allow_on_submit": 1,
			"insert_after": "amc_active",
		},
		{
			"fieldname": "assigned_technician",
			"label": "Assigned Technician",
			"fieldtype": "Link",
			"options": "User",
			"length": 100,
			"allow_on_submit": 1,
			"insert_after": "zone",
		},
		{
			"fieldname": "backup_technician",
			"label": "Backup Technician",
			"fieldtype": "Link",
			"options": "User",
			"length": 100,
			"allow_on_submit": 1,
			"insert_after": "assigned_technician",
		},
		{
			"fieldname": "sl_amc_details_col",
			"fieldtype": "Column Break",
			"insert_after": "backup_technician",
		},
		{
			"fieldname": "current_quarter",
			"label": "Current Quarter",
			"fieldtype": "Select",
			"options": "\nQ1\nQ2\nQ3\nQ4",
			"length": 10,
			"allow_on_submit": 1,
			"insert_after": "sl_amc_details_col",
		},
		{
			"fieldname": "last_pm_date",
			"label": "Last PM Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "current_quarter",
		},
		{
			"fieldname": "last_pm_done_by",
			"label": "Last PM Done By",
			"fieldtype": "Link",
			"options": "User",
			"length": 100,
			"allow_on_submit": 1,
			"insert_after": "last_pm_date",
		},
		{
			"fieldname": "next_pm_due_date",
			"label": "Next PM Due Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "last_pm_done_by",
		},
		{
			"fieldname": "pm_compliance_status",
			"label": "PM Compliance Status",
			"fieldtype": "Select",
			"options": "\nOn Track\nDue This Month\nOverdue\nCritical",
			"length": 20,
			"allow_on_submit": 1,
			"insert_after": "next_pm_due_date",
		},
		{
			"fieldname": "pm_visit_overdue",
			"label": "PM Visit Overdue",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"read_only": 1,
			"description": "Auto-set if no PM visit is logged for this lift by the 25th of the month",
			"insert_after": "pm_compliance_status",
		},
		{
			"fieldname": "total_pm_visits_done",
			"label": "Total PM Visits Done",
			"fieldtype": "Int",
			"allow_on_submit": 1,
			"insert_after": "pm_visit_overdue",
		},
		{
			"fieldname": "pm_visits_this_year",
			"label": "PM Visits This Year",
			"fieldtype": "Int",
			"allow_on_submit": 1,
			"insert_after": "total_pm_visits_done",
		},
		# --- Jumping Records --------------------------------------------------
		{
			"fieldname": "sl_jumping_records_section",
			"label": "Jumping Records",
			"fieldtype": "Section Break",
			"insert_after": "pm_visits_this_year",
		},
		{
			"fieldname": "total_jumpings_done",
			"label": "Total Jumpings Done",
			"fieldtype": "Int",
			"allow_on_submit": 1,
			"insert_after": "sl_jumping_records_section",
		},
		{
			"fieldname": "current_floor_level",
			"label": "Current Floor Level",
			"fieldtype": "Int",
			"allow_on_submit": 1,
			"insert_after": "total_jumpings_done",
		},
		{
			"fieldname": "total_jumping_revenue",
			"label": "Total Jumping Revenue (₹)",
			"fieldtype": "Currency",
			"allow_on_submit": 1,
			"insert_after": "current_floor_level",
		},
		{
			"fieldname": "sl_jumping_records_col",
			"fieldtype": "Column Break",
			"insert_after": "total_jumping_revenue",
		},
		{
			"fieldname": "last_jumping_date",
			"label": "Last Jumping Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "sl_jumping_records_col",
		},
		{
			"fieldname": "last_jumping_from_floor",
			"label": "Last Jumping From Floor",
			"fieldtype": "Int",
			"allow_on_submit": 1,
			"insert_after": "last_jumping_date",
		},
		{
			"fieldname": "last_jumping_to_floor",
			"label": "Last Jumping To Floor",
			"fieldtype": "Int",
			"allow_on_submit": 1,
			"insert_after": "last_jumping_from_floor",
		},
		{
			"fieldname": "last_jumping_amount",
			"label": "Last Jumping Amount (₹)",
			"fieldtype": "Currency",
			"allow_on_submit": 1,
			"insert_after": "last_jumping_to_floor",
		},
		{
			"fieldname": "last_jumping_billed",
			"label": "Last Jumping Billed",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"insert_after": "last_jumping_amount",
		},
		# --- Handover Checklist --------------------------------------------
		# The guide's real handover gate (Section 4.1 MUST list) — replaces
		# the earlier placeholder of just requiring Handover Date to be filled.
		{
			"fieldname": "sl_handover_checklist_section",
			"label": "Handover Checklist",
			"fieldtype": "Section Break",
			"insert_after": "last_jumping_billed",
		},
		{
			"fieldname": "erection_completion_confirmed",
			"label": "Erection Completion Confirmed",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"description": "Confirmed by site supervisor, by way of handover paper",
			"insert_after": "sl_handover_checklist_section",
		},
		{
			"fieldname": "third_party_inspection_done",
			"label": "Third Party Inspection Done",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"description": "If applicable for this order type",
			"insert_after": "erection_completion_confirmed",
		},
		{
			"fieldname": "signed_handover_paper_received",
			"label": "Signed Handover Paper Received",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"description": "Signed by: Contractor, Inspection technician, Client representative",
			"insert_after": "third_party_inspection_done",
		},
		{
			"fieldname": "sl_handover_checklist_col",
			"fieldtype": "Column Break",
			"insert_after": "signed_handover_paper_received",
		},
		{
			"fieldname": "on_delivery_payment_cleared",
			"label": "On Delivery Payment Cleared",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"description": "Payment up to and including the On Delivery milestone must be fully received",
			"insert_after": "sl_handover_checklist_col",
		},
		{
			"fieldname": "handover_payment_override_approved",
			"label": "Handover Payment Override Approved",
			"fieldtype": "Check",
			"permlevel": 1,
			"allow_on_submit": 1,
			"description": "Admin/Management ticks if handover is needed without full On Delivery payment",
			"insert_after": "on_delivery_payment_cleared",
		},
		# --- Dismantling -------------------------------------------------------
		# The four checklist ticks are required only at Deployment Status =
		# Dismantled; wired into the AMC -> Dismantled workflow transition.
		{
			"fieldname": "sl_dismantling_checklist_section",
			"label": "Dismantling",
			"fieldtype": "Section Break",
			"insert_after": "handover_payment_override_approved",
		},
		{
			"fieldname": "dismantle_instruction_received",
			"label": "Dismantling Instruction Received",
			"fieldtype": "Check",
			"mandatory_depends_on": 'eval:doc.deployment_status=="Dismantled"',
			"allow_on_submit": 1,
			"description": "The formal developer instruction, logged before anything else proceeds",
			"insert_after": "sl_dismantling_checklist_section",
		},
		{
			"fieldname": "dismantling_instruction_date",
			"label": "Dismantling Instruction Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "dismantle_instruction_received",
		},
		{
			"fieldname": "dismantling_instruction_from",
			"label": "Dismantling Instruction From",
			"fieldtype": "Data",
			"length": 100,
			"allow_on_submit": 1,
			"insert_after": "dismantling_instruction_date",
		},
		{
			"fieldname": "dismantling_date",
			"label": "Dismantling Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "dismantling_instruction_from",
		},
		{
			"fieldname": "dismantling_done_by",
			"label": "Dismantling Done By",
			"fieldtype": "Data",
			"length": 100,
			"allow_on_submit": 1,
			"insert_after": "dismantling_date",
		},
		{
			"fieldname": "post_dismantle_instruction",
			"label": "Post Dismantle Instruction",
			"fieldtype": "Select",
			"options": "\nRe-deploy\nDeveloper Keeps\nDecision Pending",
			"allow_on_submit": 1,
			"insert_after": "dismantling_done_by",
		},
		{
			"fieldname": "lift_status",
			"label": "Lift Final Status",
			"fieldtype": "Data",
			"allow_on_submit": 1,
			"description": "e.g. Available for Re-erection, Retired from Sagar Fleet",
			"insert_after": "post_dismantle_instruction",
		},
		{
			"fieldname": "sl_dismantling_checklist_col",
			"fieldtype": "Column Break",
			"insert_after": "lift_status",
		},
		{
			"fieldname": "all_amc_billing_raised",
			"label": "All AMC Billed Before Dismantle",
			"fieldtype": "Check",
			"mandatory_depends_on": 'eval:doc.deployment_status=="Dismantled"',
			"allow_on_submit": 1,
			"description": "Every unbilled AMC amount, even a part-quarter, must have a PI raised",
			"insert_after": "sl_dismantling_checklist_col",
		},
		{
			"fieldname": "final_pm_visit_logged",
			"label": "Final PM Done Before Dismantle",
			"fieldtype": "Check",
			"mandatory_depends_on": 'eval:doc.deployment_status=="Dismantled"',
			"allow_on_submit": 1,
			"description": "Linked to the last Maintenance Visit on this lift",
			"insert_after": "all_amc_billing_raised",
		},
		{
			"fieldname": "dismantling_billing_trigger_created",
			"label": "Dismantling Billing Raised",
			"fieldtype": "Check",
			"mandatory_depends_on": 'eval:doc.deployment_status=="Dismantled"',
			"allow_on_submit": 1,
			"insert_after": "final_pm_visit_logged",
		},
		# --- Financial Summary -------------------------------------------------
		{
			"fieldname": "sl_fleet_section",
			"label": "Financial Summary",
			"fieldtype": "Section Break",
			"insert_after": "dismantling_billing_trigger_created",
		},
		{
			"fieldname": "total_billed_to_date",
			"label": "Total Billed to Date (₹)",
			"fieldtype": "Currency",
			"allow_on_submit": 1,
			"insert_after": "sl_fleet_section",
		},
		{
			"fieldname": "total_received_to_date",
			"label": "Total Received to Date (₹)",
			"fieldtype": "Currency",
			"allow_on_submit": 1,
			"insert_after": "total_billed_to_date",
		},
		{
			"fieldname": "total_outstanding",
			"label": "Total Outstanding (₹)",
			"fieldtype": "Currency",
			"read_only": 1,
			"allow_on_submit": 1,
			"description": "Billed − Received, calculated on save",
			"insert_after": "total_received_to_date",
		},
		{
			"fieldname": "bad_debt_risk",
			"label": "Bad Debt Risk",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"insert_after": "total_outstanding",
		},
		{
			"fieldname": "sl_fleet_col",
			"fieldtype": "Column Break",
			"insert_after": "bad_debt_risk",
		},
		{
			"fieldname": "outstanding_flag",
			"label": "Outstanding Flag",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"description": "Set when a PI for this developer is overdue — by hand or by the daily AMC billing check",
			"insert_after": "sl_fleet_col",
		},
		{
			"fieldname": "outstanding_flag_date",
			"label": "Outstanding Flag Date",
			"fieldtype": "Date",
			"read_only": 1,
			"allow_on_submit": 1,
			"description": "Auto-filled when the flag is raised",
			"insert_after": "outstanding_flag",
		},
		{
			"fieldname": "contractor_labour_bills_percent",
			"label": "Contractor Labour Bills % Used",
			"fieldtype": "Float",
			"read_only": 1,
			"allow_on_submit": 1,
			"description": "Running total of submitted contractor bills — updated automatically",
			"insert_after": "outstanding_flag_date",
		},
		{
			"fieldname": "contractor_labour_bills_amount",
			"label": "Contractor Labour Bills Amount (₹)",
			"fieldtype": "Currency",
			"read_only": 1,
			"allow_on_submit": 1,
			"insert_after": "contractor_labour_bills_percent",
		},
		# --- Re-erection Reference ---------------------------------------------
		# A Re-erection, or a Reinstalling order, is the same lift going up
		# again: it must point at the old job it came from.
		{
			"fieldname": "sl_re_erection_section",
			"label": "Re-erection / Reinstalling Reference",
			"fieldtype": "Section Break",
			"depends_on": REINSTALL,
			"insert_after": "contractor_labour_bills_amount",
		},
		{
			"fieldname": "original_order_reference",
			"label": "Old Job (Sales Order)",
			"fieldtype": "Link",
			"options": "Sales Order",
			"length": 40,
			"mandatory_depends_on": REINSTALL,
			"link_filters": '[["Sales Order","docstatus","=",1]]',
			"insert_after": "sl_re_erection_section",
		},
		{
			"fieldname": "original_job_number",
			"label": "Old Job Number",
			"fieldtype": "Data",
			"read_only": 1,
			"fetch_from": "original_order_reference.job_number",
			"insert_after": "original_order_reference",
		},
		{
			"fieldname": "original_site_name",
			"label": "Original Site Name",
			"fieldtype": "Data",
			"length": 100,
			"fetch_from": "original_order_reference.site_name",
			"fetch_if_empty": 1,
			"insert_after": "original_job_number",
		},
		{
			"fieldname": "original_handover_date",
			"label": "Original Handover Date",
			"fieldtype": "Date",
			"fetch_from": "original_order_reference.handover_date",
			"fetch_if_empty": 1,
			"insert_after": "original_site_name",
		},
		{
			"fieldname": "sl_re_erection_col",
			"fieldtype": "Column Break",
			"insert_after": "original_handover_date",
		},
		{
			"fieldname": "re_erection_from_site",
			"label": "Re-erection From Site",
			"fieldtype": "Data",
			"length": 100,
			"insert_after": "sl_re_erection_col",
		},
		{
			"fieldname": "re_erection_reason",
			"label": "Re-erection Reason",
			"fieldtype": "Small Text",
			"insert_after": "re_erection_from_site",
		},
		# --- Internal Notes ---------------------------------------------------
		{
			"fieldname": "sl_internal_notes_section",
			"label": "Internal Notes",
			"fieldtype": "Section Break",
			"insert_after": "re_erection_reason",
		},
		{
			"fieldname": "internal_notes",
			"label": "Internal Notes",
			"fieldtype": "Text",
			"allow_on_submit": 1,
			"insert_after": "sl_internal_notes_section",
		},
		{
			"fieldname": "special_instructions_for_site",
			"label": "Special Instructions for Site",
			"fieldtype": "Small Text",
			"allow_on_submit": 1,
			"insert_after": "internal_notes",
		},
		{
			"fieldname": "sl_internal_notes_col",
			"fieldtype": "Column Break",
			"insert_after": "special_instructions_for_site",
		},
		{
			"fieldname": "management_notes",
			"label": "Management Notes",
			"fieldtype": "Small Text",
			"allow_on_submit": 1,
			"insert_after": "sl_internal_notes_col",
		},
		{
			"fieldname": "billing_notes",
			"label": "Billing Notes",
			"fieldtype": "Small Text",
			"allow_on_submit": 1,
			"insert_after": "management_notes",
		},
		{
			"fieldname": "service_notes",
			"label": "Service Notes",
			"fieldtype": "Small Text",
			"allow_on_submit": 1,
			"insert_after": "billing_notes",
		},
		# --- Address & Contact tab: the contact's number and email ------------
		# ERPNext's own contact fields sit in the Manufacturing tab's Contact
		# section (a field shows in one place only), so this tab shows read-only
		# copies, kept in step by doc_events.sales_order_copy_contact.
		{
			"fieldname": "sl_ac_contact_section",
			"label": "Contact",
			"fieldtype": "Section Break",
			"insert_after": "contact_info",
		},
		{
			"fieldname": "sl_ac_contact_number",
			"label": "Contact Number",
			"fieldtype": "Data",
			"options": "Phone",
			"read_only": 1,
			"allow_on_submit": 1,
			"insert_after": "sl_ac_contact_section",
		},
		{"fieldname": "sl_ac_contact_col", "fieldtype": "Column Break", "insert_after": "sl_ac_contact_number"},
		{
			"fieldname": "sl_ac_contact_email",
			"label": "Contact Email",
			"fieldtype": "Data",
			"options": "Email",
			"read_only": 1,
			"allow_on_submit": 1,
			"insert_after": "sl_ac_contact_col",
		},
	]
}

# --- Payment Milestones tab ----------------------------------------------------
# Own tab, appended after the last Lift Order field so the standard
# Address & Contact tab still follows it.
MILESTONE_COUNT = 5
MILESTONE_STATUSES = "Pending\nBill Requested\nPI Raised\nTI Issued\nPaid"


def _milestone_fields():
	fields = [
		{
			"fieldname": "sl_milestones_tab",
			"label": "Payment Milestones",
			"fieldtype": "Tab Break",
			"insert_after": "service_notes",
		}
	]
	prev = "sl_milestones_tab"
	for n in range(1, MILESTONE_COUNT + 1):
		m = f"milestone_{n}"
		for field in (
			{"fieldname": f"sl_{m}_section", "label": f"Milestone {n}", "fieldtype": "Section Break"},
			{"fieldname": f"{m}_name", "label": f"Milestone {n} Name", "fieldtype": "Data", "reqd": n == 1},
			{"fieldname": f"{m}_percent", "label": f"Milestone {n} %", "fieldtype": "Percent", "reqd": n == 1},
			{
				"fieldname": f"{m}_amount",
				"label": f"Milestone {n} Amount (₹)",
				"fieldtype": "Currency",
				"read_only": 1,
				"description": "Contract Value × %, calculated on save",
			},
			{"fieldname": f"{m}_trigger_event", "label": f"Milestone {n} Trigger Event", "fieldtype": "Data"},
			{"fieldname": f"sl_{m}_col", "fieldtype": "Column Break"},
			{
				"fieldname": f"{m}_status",
				"label": f"Milestone {n} Status",
				"fieldtype": "Select",
				"options": MILESTONE_STATUSES,
				"default": "Pending",
				"allow_on_submit": 1,
			},
			{"fieldname": f"{m}_pi_number", "label": f"Milestone {n} PI Number", "fieldtype": "Data", "allow_on_submit": 1},
			{"fieldname": f"{m}_payment_date", "label": f"Milestone {n} Payment Date", "fieldtype": "Date", "allow_on_submit": 1},
		):
			fields.append({**field, "insert_after": prev})
			prev = field["fieldname"]
	fields += [
		{"fieldname": "sl_milestone_total_section", "fieldtype": "Section Break", "insert_after": prev},
		{
			"fieldname": "milestone_percent_total",
			"label": "Total Milestone %",
			"fieldtype": "Float",
			"read_only": 1,
			"description": "Auto-calculated — must equal 100",
			"insert_after": "sl_milestone_total_section",
		},
	]
	return fields


CUSTOM_FIELDS["Sales Order"] += _milestone_fields() + [
	{
		"fieldname": "quotation_reference",
		"label": "Quotation Reference",
		"fieldtype": "Link",
		"options": "Quotation",
		"read_only": 1,
		"insert_after": "po_no",
	},
	{
		"fieldname": "sl_incentive_tab",
		"label": "Incentive",
		"fieldtype": "Tab Break",
		"insert_after": "connections_tab",
	},
	{
		"fieldname": "sl_incentive_html",
		"label": "Incentive Details",
		"fieldtype": "HTML",
		"insert_after": "sl_incentive_tab",
	},
	{
		"fieldname": "sl_manufacturing_tab",
		"label": "Manufacturing",
		"fieldtype": "Tab Break",
		"insert_after": "sl_incentive_html",
	},
	{
		"fieldname": "sl_accounts_tab",
		"label": "Accounts",
		"fieldtype": "Tab Break",
		"insert_after": "sl_manufacturing_tab",
	},
]

# tabSales Order sits near MariaDB's 64 KB row limit (every varchar(140) costs
# 560 bytes), so short-valued fields get a realistic varchar length.
FIELD_LENGTHS = {
	"lift_type": 20,
	"machine_unit": 20,
	"scaffolding_by": 10,
	"deployment_status": 20,
	"post_dismantle_instruction": 20,
	"lift_serial_number": 40,
	"developer_contact_number": 20,
	"developer_gstin": 15,
	"gstin": 20,
	"site_gst_category": 40,
	"site_engineer_number": 20,
	"site_pin_code": 10,
	"site_state": 50,
	"site_country": 50,
	"site_contact_number": 20,
	# Added alongside the Section 5 field expansion — same row-size reason as
	# above, just a batch that landed after this dict was first written.
	"advance_pi_number": 30,
	"cabin_finish": 50,
	"cabin_size": 30,
	"cage_configuration": 50,
	"car_door": 50,
	"challan_number": 30,
	"control_panel_type": 50,
	"developer_contact_person": 100,
	"developer_email": 100,
	"developer_name": 120,
	"developer_representative_at_handover": 100,
	"dismantling_done_by": 100,
	"dismantling_instruction_from": 100,
	"installation_team_lead": 100,
	"erection_contractor_name": 100,
	"job_name": 120,
	"job_number": 30,
	"landing_door": 50,
	"lift_status": 50,
	"original_job_number": 30,
	"original_site_name": 100,
	"re_erection_from_site": 100,
	"site_address_line_1": 100,
	"site_address_line_2": 100,
	"site_city": 50,
	"site_contact_person": 100,
	"site_engineer_name": 100,
	"site_name": 100,
	"zone": 20,
	**{f"milestone_{n}_name": 100 for n in range(1, MILESTONE_COUNT + 1)},
	**{f"milestone_{n}_trigger_event": 100 for n in range(1, MILESTONE_COUNT + 1)},
	**{f"milestone_{n}_status": 20 for n in range(1, MILESTONE_COUNT + 1)},
	**{f"milestone_{n}_pi_number": 40 for n in range(1, MILESTONE_COUNT + 1)},
}
for _field in CUSTOM_FIELDS["Sales Order"]:
	if _field["fieldname"] in FIELD_LENGTHS:
		_field["length"] = FIELD_LENGTHS[_field["fieldname"]]

# Fields dropped from earlier versions of this setup.
REMOVED_FIELDS = [
	"milestone_6_name",
	"milestone_6_percent",
	"sl_milestones_section",
	"sl_milestones_col",
	# Not used — dropped per client request.
	"mast_section_type",
	"mast_section_length",
]


# Quotation -> Sales Order copies these (ERPNext mapping); shown on the Manufacturing tab.
CONTACT_SECTION = [
	"sl_contact_section",
	"contact_person",
	"contact_display",
	"contact_email",
	"sl_contact_col",
	"contact_mobile",
	"contact_phone",
]


def setup_sales_order_customization():
	for fieldname in REMOVED_FIELDS:
		frappe.db.delete("Custom Field", {"dt": "Sales Order", "fieldname": fieldname})
		if frappe.db.has_column("Sales Order", fieldname):
			frappe.db.sql_ddl(f"alter table `tabSales Order` drop column `{fieldname}`")
	for df in CUSTOM_FIELDS["Sales Order"]:
		if df.get("fieldtype") not in ("Section Break", "Column Break", "Tab Break", "HTML"):
			df["allow_on_submit"] = 1
			df["reqd"] = 0
			if df.get("mandatory_depends_on") == "eval:doc.docstatus==0":
				df["mandatory_depends_on"] = ""
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)
	# Naming series stays stock (SAL-ORD-.YYYY.-); drop any series overrides an
	# earlier version of this setup may have applied.
	frappe.db.delete(
		"Property Setter",
		{"doc_type": "Sales Order", "field_name": "naming_series", "property": ["in", ("options", "default")]},
	)
	# Item-less orders mirror Contract Value into these totals, so SL Admin can
	# revise Contract Value after submit (role check in sales_order_validate_contract_value).
	for field in ("net_total", "total_taxes_and_charges", "grand_total", "rounded_total"):
		frappe.make_property_setter(
			{
				"doctype": "Sales Order",
				"doctype_or_field": "DocField",
				"fieldname": field,
				"property": "allow_on_submit",
				"value": "1",
				"property_type": "Check",
			},
			is_system_generated=True,
		)
	# ERPNext hides the contact's email on Sales Order; the Contact section shows it.
	frappe.make_property_setter(
		{
			"doctype": "Sales Order",
			"doctype_or_field": "DocField",
			"fieldname": "contact_email",
			"property": "hidden",
			"value": "0",
			"property_type": "Check",
		},
		is_system_generated=True,
	)
	for field in ("items", "currency", "selling_price_list"):
		frappe.make_property_setter(
			{
				"doctype": "Sales Order",
				"doctype_or_field": "DocField",
				"fieldname": field,
				"property": "reqd",
				"value": "0",
				"property_type": "Check",
			},
			is_system_generated=True,
		)
	for field in (
		"is_subcontracted",
		"currency_and_price_list",
		"currency",
		"selling_price_list",
		"ignore_pricing_rule",
		"items_section",
		"scan_barcode",
		"set_warehouse",
		"items",
		"section_break_31",
		"total_qty",
		"total_net_weight",
		"base_total",
		"base_net_total",
		"total",
		"net_total",
		"taxes_section",
		"tax_category",
		"taxes_and_charges",
		"shipping_rule",
		"incoterm",
		"section_break_40",
		"taxes",
		"section_break_43",
		"base_total_taxes_and_charges",
		"total_taxes_and_charges",
		"totals_section",
		"grand_total",
		"in_words",
		"disable_rounded_total",
		"rounding_adjustment",
		"rounded_total",
		"base_totals_section",
		"base_grand_total",
		"base_in_words",
		"base_rounding_adjustment",
		"base_rounded_total",
		"section_break_efew",
		"advance_paid",
		"additional_discount_section",
		"apply_discount_on",
		"base_discount_amount",
		"coupon_code",
		"additional_discount_percentage",
		"discount_amount",
		"sec_tax_breakup",
		"other_charges_calculation",
		"item_wise_tax_details",
		"section_gst_breakup",
		"gst_breakup_table",
		"more_info",
		"section_break_78",
		"sales_team_section_break",
		"section_break1",
		"loyalty_points_redemption",
		"auto_repeat_section",
		"printing_details",
		"gst_section",
		"utm_analytics_section",
		"additional_info_section",
		"connections_tab",
	):
		frappe.make_property_setter(
			{
				"doctype": "Sales Order",
				"doctype_or_field": "DocField",
				"fieldname": field,
				"property": "hidden",
				"value": "1",
				"property_type": "Check",
			},
			is_system_generated=True,
		)

	for dt in ("Sales Order", "Sales Order Item"):
		frappe.make_property_setter(
			{
				"doctype": dt,
				"doctype_or_field": "DocField",
				"fieldname": "delivery_date",
				"property": "reqd",
				"value": "0",
				"property_type": "Check",
			},
			is_system_generated=True,
		)

	frappe.make_property_setter(
		{
			"doctype": "Sales Order",
			"doctype_or_field": "DocField",
			"fieldname": "sl_lift_order_tab",
			"property": "hidden",
			"value": "1",
			"property_type": "Check",
		},
		is_system_generated=True,
	)
	for tab in (
		"sl_milestones_tab",
		"contact_info",
		"payment_schedule_section",
		"sl_incentive_tab",
	):
		frappe.make_property_setter(
			{
				"doctype": "Sales Order",
				"doctype_or_field": "DocField",
				"fieldname": tab,
				"property": "hidden",
				"value": "0",
				"property_type": "Check",
			},
			is_system_generated=True,
		)

	import json

	all_fields = [f.fieldname for f in frappe.get_meta("Sales Order", cached=False).fields]
	cf_order = [df["fieldname"] for df in CUSTOM_FIELDS["Sales Order"]]

	def _slice(start_fn, end_fn):
		if start_fn not in cf_order or end_fn not in cf_order:
			return []
		s, e = cf_order.index(start_fn), cf_order.index(end_fn)
		return [fn for fn in cf_order[s : e + 1] if fn in all_fields] if s <= e else []

	front = [
		"sl_manufacturing_tab",
		"customer_section",
		"column_break0",
		"company",
		"naming_series",
		"customer",
		"customer_name",
		"column_break_7",
		"order_type",
		"transaction_date",
		"transaction_time",
		"delivery_date",
		"column_break1",
		"tax_id",
		"skip_delivery_note",
		"has_unit_price_items",
		"is_subcontracted",
		"amended_from",
		"sl_job_reference_section",
		"job_number",
		"sl_job_reference_col",
		"job_name",
		"quotation_reference",
	]
	manufacturing_tab = (
		(["sl_manufacturing_tab"] if "sl_manufacturing_tab" in all_fields else [])
		+ _slice("sl_site_developer_section", "site_contact_number")
		+ CONTACT_SECTION
		+ [f for f in front if f in all_fields and f != "sl_manufacturing_tab"]
		+ _slice("sl_lift_details_section", "job_bom")
		+ _slice("sl_lift_specs_section", "special_specifications")
		+ _slice("sl_documents_section", "other_document")
		+ _slice("sl_installation_handover_section", "handover_remarks")
		+ _slice("sl_handover_checklist_section", "handover_payment_override_approved")
		+ _slice("sl_jumping_records_section", "last_jumping_billed")
		+ _slice("sl_dismantling_checklist_section", "dismantling_billing_trigger_created")
		+ _slice("sl_re_erection_section", "re_erection_reason")
		+ _slice("sl_amc_details_section", "pm_visits_this_year")
		+ _slice("sl_deployment_section", "status_updated_by")
		+ _slice("sl_internal_notes_section", "service_notes")
	)
	accounts_tab = (
		(["sl_accounts_tab"] if "sl_accounts_tab" in all_fields else [])
		+ _slice("sl_commercial_terms_section", "payment_terms_notes")
		+ _slice("sl_dispatch_advance_section", "challan_number")
		+ _slice("sl_fleet_section", "contractor_labour_bills_amount")
	)
	milestones_tab = (
		(["sl_milestones_tab"] if "sl_milestones_tab" in all_fields else [])
		+ _slice("sl_milestone_1_section", "milestone_percent_total")
	)
	incentive_tab = [f for f in ("sl_incentive_tab", "sl_incentive_html") if f in all_fields]
	ordered_head = []
	seen = set()
	for fn in manufacturing_tab + accounts_tab + milestones_tab:
		if fn in all_fields and fn not in seen:
			ordered_head.append(fn)
			seen.add(fn)
	for fn in incentive_tab:
		seen.add(fn)
	rest = [f for f in all_fields if f not in seen]
	frappe.make_property_setter(
		{
			"doctype": "Sales Order",
			"doctype_or_field": "DocType",
			"property": "field_order",
			"value": json.dumps(ordered_head + rest + incentive_tab),
			"property_type": "Text",
		},
		is_system_generated=True,
	)

	# orders saved before the Address & Contact copies existed
	frappe.db.sql(
		"""update `tabSales Order` set sl_ac_contact_number = coalesce(nullif(contact_mobile, ''), contact_phone),
		sl_ac_contact_email = contact_email where ifnull(sl_ac_contact_number, '') = '' and ifnull(sl_ac_contact_email, '') = ''"""
	)
	frappe.clear_cache(doctype="Sales Order")
