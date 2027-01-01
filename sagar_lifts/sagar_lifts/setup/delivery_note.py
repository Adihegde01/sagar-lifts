"""Delivery Note customisation for Sagar Lifts — the Challan.

Extends the standard Delivery Note so native stock-reduction-on-submit
behaviour is reused as-is; only the Sagar Lifts dispatch fields are added
via Customize Form. Depends on setup_job_id_links having already added
job_id/job_number/job_name to Delivery Note.
"""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

CUSTOM_FIELDS = {
	"Delivery Note": [
		{
			"fieldname": "sl_challan_section",
			"label": "Challan Details",
			"fieldtype": "Section Break",
			"insert_after": "job_name",
		},
		{
			"fieldname": "challan_type",
			"label": "Challan Type",
			"fieldtype": "Select",
			"options": "Main Dispatch\nAdditional Dispatch\nJumping Material\nSpare Parts\nAMC Material\nReplacement",
			"reqd": 1,
			"insert_after": "sl_challan_section",
		},
		{
			# Picking one fills the challan's items from it (public/js/delivery_note.js)
			"fieldname": "material_request",
			"label": "Material Request",
			"fieldtype": "Link",
			"options": "Material Request",
			"link_filters": '[["Material Request","docstatus","=",1],["Material Request","status","not in",["Stopped","Cancelled"]]]',
			"insert_after": "challan_type",
		},
		{
			"fieldname": "developer_name",
			"label": "Developer Name",
			"fieldtype": "Data",
			"fetch_from": "job_id.developer_name",
			"fetch_if_empty": 1,
			"insert_after": "material_request",
		},
		{
			"fieldname": "site_name",
			"label": "Site Name",
			"fieldtype": "Data",
			"fetch_from": "job_id.site_name",
			"fetch_if_empty": 1,
			"insert_after": "developer_name",
		},
		{
			"fieldname": "challan_date",
			"label": "Challan Date",
			"fieldtype": "Date",
			"reqd": 0,
			# Required on drafts only, so records submitted before this field
			# existed can still be updated (workflow moves, after-submit edits).
			"mandatory_depends_on": "eval:doc.docstatus==0",
			"default": "Today",
			"insert_after": "site_name",
		},
		{
			"fieldname": "sl_challan_col",
			"fieldtype": "Column Break",
			"insert_after": "challan_date",
		},
		{
			"fieldname": "challan_prepared_by",
			"label": "Challan Prepared By",
			"fieldtype": "Link",
			"options": "User",
			"default": "__user",
			"insert_after": "sl_challan_col",
		},
		{
			"fieldname": "challan_verified_by",
			"label": "Challan Verified By",
			"fieldtype": "Link",
			"options": "User",
			"insert_after": "challan_prepared_by",
		},
		# --- Vehicle & Transport ------------------------------------------------
		{
			"fieldname": "sl_vehicle_transport_section",
			"label": "Vehicle and Transport",
			"fieldtype": "Section Break",
			"insert_after": "challan_verified_by",
		},
		{
			"fieldname": "vehicle_number",
			"label": "Vehicle Number",
			"fieldtype": "Data",
			"reqd": 1,
			"insert_after": "sl_vehicle_transport_section",
		},
		{
			# Not "driver_name" — Delivery Note already has a native field with
			# that name (idx 126, unrelated Transporter Info section); reusing
			# it would silently hijack this field's position and orphan every
			# field chained after it via insert_after.
			"fieldname": "sl_driver_name",
			"label": "Driver Name",
			"fieldtype": "Data",
			"insert_after": "vehicle_number",
		},
		{
			"fieldname": "driver_contact_number",
			"label": "Driver Contact Number",
			"fieldtype": "Data",
			"options": "Phone",
			"insert_after": "sl_driver_name",
		},
		{
			"fieldname": "transport_company",
			"label": "Transport Company",
			"fieldtype": "Data",
			"insert_after": "driver_contact_number",
		},
		{
			"fieldname": "sl_vehicle_transport_col",
			"fieldtype": "Column Break",
			"insert_after": "transport_company",
		},
		{
			"fieldname": "dispatched_by",
			"label": "Dispatched By",
			"fieldtype": "Link",
			"options": "User",
			"insert_after": "sl_vehicle_transport_col",
		},
		{
			"fieldname": "expected_arrival_date",
			"label": "Expected Arrival Date",
			"fieldtype": "Date",
			"insert_after": "dispatched_by",
		},
		{
			"fieldname": "expected_arrival_time",
			"label": "Expected Arrival Time",
			"fieldtype": "Time",
			"insert_after": "expected_arrival_date",
		},
		{
			"fieldname": "transport_cost",
			"label": "Transport Cost",
			"fieldtype": "Currency",
			"insert_after": "expected_arrival_time",
		},
		# --- E-Way Bill -----------------------------------------------------------
		{
			"fieldname": "sl_eway_bill_section",
			"label": "E-Way Bill",
			"fieldtype": "Section Break",
			"insert_after": "transport_cost",
		},
		{
			# Accounts' call (SL Billing / SL Admin only — automations.delivery_note_eway_bill).
			"fieldname": "eway_bill_decision",
			"label": "E-Way Bill Decision (Accounts)",
			"fieldtype": "Select",
			"options": "\nRequired\nNot Required",
			"description": "At or above the GST e-way bill threshold Accounts must decide before the challan is submitted",
			"insert_after": "sl_eway_bill_section",
		},
		{
			"fieldname": "eway_bill_required",
			"label": "E-Way Bill Required",
			"fieldtype": "Check",
			"read_only": 1,
			"description": "Follows the Accounts decision",
			"insert_after": "eway_bill_decision",
		},
		{
			"fieldname": "eway_bill_number",
			"label": "E-Way Bill Number",
			"fieldtype": "Data",
			"depends_on": "eway_bill_required",
			"insert_after": "eway_bill_required",
		},
		{
			"fieldname": "sl_eway_bill_col",
			"fieldtype": "Column Break",
			"insert_after": "eway_bill_number",
		},
		{
			"fieldname": "eway_bill_valid_till",
			"label": "E-Way Bill Valid Till",
			"fieldtype": "Date",
			"depends_on": "eway_bill_required",
			"insert_after": "sl_eway_bill_col",
		},
		{
			"fieldname": "eway_bill_generated_by",
			"label": "E-Way Bill Generated By",
			"fieldtype": "Link",
			"options": "User",
			"depends_on": "eway_bill_required",
			"insert_after": "eway_bill_valid_till",
		},
		# --- Stores Verification ------------------------------------------------
		{
			"fieldname": "sl_stores_verification_section",
			"label": "Stores Verification",
			"fieldtype": "Section Break",
			"insert_after": "eway_bill_generated_by",
		},
		{
			"fieldname": "stores_quantity_verified",
			"label": "Stores Quantity Verified",
			"fieldtype": "Check",
			"reqd": 1,
			"description": "Stores must tick before dispatch — confirms quantities match the challan",
			"insert_after": "sl_stores_verification_section",
		},
		{
			"fieldname": "verified_by_stores",
			"label": "Verified By Stores",
			"fieldtype": "Link",
			"options": "User",
			"insert_after": "stores_quantity_verified",
		},
		{
			"fieldname": "stores_verification_date",
			"label": "Stores Verification Date",
			"fieldtype": "Date",
			"insert_after": "verified_by_stores",
		},
		{
			"fieldname": "stores_remarks",
			"label": "Stores Remarks",
			"fieldtype": "Small Text",
			"insert_after": "stores_verification_date",
		},
		{
			"fieldname": "sl_stores_verification_col",
			"fieldtype": "Column Break",
			"insert_after": "stores_remarks",
		},
		{
			"fieldname": "packing_done",
			"label": "Packing Done",
			"fieldtype": "Check",
			"insert_after": "sl_stores_verification_col",
		},
		{
			"fieldname": "packing_done_by",
			"label": "Packing Done By",
			"fieldtype": "Link",
			"options": "User",
			"depends_on": "packing_done",
			"insert_after": "packing_done",
		},
		# --- Signed Challan Return ---------------------------------------------
		{
			"fieldname": "sl_signed_challan_section",
			"label": "Signed Challan Return",
			"fieldtype": "Section Break",
			"insert_after": "packing_done_by",
		},
		{
			"fieldname": "signed_challan_received",
			"label": "Signed Challan Received",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"description": "Dispatch ticks this when the signed copy returns from site",
			"insert_after": "sl_signed_challan_section",
		},
		{
			"fieldname": "signed_challan_date",
			"label": "Signed Challan Received Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"mandatory_depends_on": "signed_challan_received",
			"insert_after": "signed_challan_received",
		},
		{
			"fieldname": "received_by_our_team",
			"label": "Received By (Our Team)",
			"fieldtype": "Link",
			"options": "User",
			"allow_on_submit": 1,
			"insert_after": "signed_challan_date",
		},
		{
			"fieldname": "signed_challan_scanned",
			"label": "Signed Challan Scanned",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"insert_after": "received_by_our_team",
		},
		{
			# the signed copy itself (photo / scan from site) — needed before
			# Signed Challan Received can be ticked
			"fieldname": "signed_challan_copy",
			"label": "Signed Challan (Upload)",
			"fieldtype": "Attach",
			"allow_on_submit": 1,
			"mandatory_depends_on": "signed_challan_received",
			"insert_after": "signed_challan_scanned",
		},
		{
			"fieldname": "delivery_executive",
			"label": "Delivery Executive",
			"fieldtype": "Data",
			"allow_on_submit": 1,
			"mandatory_depends_on": "signed_challan_received",
			"description": "Who delivered the material and brought the signed copy back",
			"insert_after": "signed_challan_copy",
		},
		{
			"fieldname": "sl_signed_challan_col",
			"fieldtype": "Column Break",
			"insert_after": "delivery_executive",
		},
		{
			"fieldname": "signed_by_at_site",
			"label": "Signed By at Site",
			"fieldtype": "Data",
			"allow_on_submit": 1,
			"insert_after": "sl_signed_challan_col",
		},
		{
			"fieldname": "signed_by_designation",
			"label": "Signed By Designation",
			"fieldtype": "Data",
			"allow_on_submit": 1,
			"insert_after": "signed_by_at_site",
		},
		{
			"fieldname": "signed_challan_remarks",
			"label": "Signed Challan Remarks",
			"fieldtype": "Small Text",
			"allow_on_submit": 1,
			"insert_after": "signed_by_designation",
		},
		# --- Jumping Specific -------------------------------------------------
		{
			"fieldname": "sl_jumping_section",
			"label": "Jumping Specific",
			"fieldtype": "Section Break",
			"depends_on": 'eval:doc.challan_type=="Jumping Material"',
			"insert_after": "signed_challan_remarks",
		},
		{
			"fieldname": "jumping_from_floor",
			"label": "Jumping From Floor",
			"fieldtype": "Int",
			"insert_after": "sl_jumping_section",
		},
		{
			"fieldname": "jumping_to_floor",
			"label": "Jumping To Floor",
			"fieldtype": "Int",
			"insert_after": "jumping_from_floor",
		},
		{
			"fieldname": "sl_jumping_col",
			"fieldtype": "Column Break",
			"insert_after": "jumping_to_floor",
		},
		{
			"fieldname": "jumping_reference_number",
			"label": "Jumping Reference Number",
			"fieldtype": "Data",
			"insert_after": "sl_jumping_col",
		},
		# --- Dispatch Notes ---------------------------------------------------
		{
			"fieldname": "sl_dispatch_notes_section",
			"label": "Dispatch Notes",
			"fieldtype": "Section Break",
			"insert_after": "jumping_reference_number",
		},
		{
			"fieldname": "dispatch_notes",
			"label": "Dispatch Notes",
			"fieldtype": "Small Text",
			"insert_after": "sl_dispatch_notes_section",
		},
		{
			"fieldname": "special_handling_instructions",
			"label": "Special Handling Instructions",
			"fieldtype": "Small Text",
			"insert_after": "dispatch_notes",
		},
		{
			"fieldname": "sl_dispatch_notes_col",
			"fieldtype": "Column Break",
			"insert_after": "special_handling_instructions",
		},
		{
			"fieldname": "site_receiving_confirmation",
			"label": "Site Receiving Confirmation",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"insert_after": "sl_dispatch_notes_col",
		},
		{
			"fieldname": "site_receiving_date",
			"label": "Site Receiving Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "site_receiving_confirmation",
		},
		{
			"fieldname": "site_receiving_remarks",
			"label": "Site Receiving Remarks",
			"fieldtype": "Small Text",
			"allow_on_submit": 1,
			"insert_after": "site_receiving_date",
		},
		{
			# Unlabeled boundary — without it, native fields that follow
			# (Date, Posting Time, Is Return, ...) render as if they belong
			# under the "Signed Challan" heading above.
			"fieldname": "sl_challan_end_section",
			"fieldtype": "Section Break",
			"insert_after": "site_receiving_remarks",
		},
	]
}


def setup_delivery_note_customization():
	import frappe

	# Drop the earlier "driver_name" custom field — it collided with Delivery
	# Note's own native field of that name and was replaced by sl_driver_name.
	frappe.db.delete("Custom Field", {"dt": "Delivery Note", "fieldname": "driver_name"})
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)
	# E-Way Bill straight from the challan (India Compliance). Generating one
	# still needs the India Compliance API account and the e-Waybill login in
	# GST Settings, which only Sagar Lifts can enter.
	if frappe.db.exists("DocType", "GST Settings"):
		frappe.db.set_single_value("GST Settings", {"enable_e_waybill": 1, "enable_e_waybill_from_dn": 1})
	frappe.clear_cache(doctype="Delivery Note")
