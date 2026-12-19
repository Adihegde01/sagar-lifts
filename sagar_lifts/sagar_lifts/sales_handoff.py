"""Sales -> Operations handoff (sales guide Section 10).

Quotation -> Sales Order pre-fills the job's developer/site/lift details from
the CRM Lead, its Scout Report and the Opportunity, so the order isn't
re-typed. Submitting the Sales Order ticks Order Confirmed on the Opportunity.
"""

import frappe
from erpnext.selling.doctype.quotation.quotation import make_sales_order as erpnext_make_sales_order
from frappe.utils import today


@frappe.whitelist()
def make_sales_order(source_name: str, target_doc=None, args=None):
	# hooks.override_whitelisted_methods — the Quotation's Create -> Sales Order button
	so = erpnext_make_sales_order(source_name, target_doc, args)
	so.quotation_reference = source_name
	fill_from_crm(so, source_name)
	if so.get("customer"):
		lead, _opp = crm_sources(source_name)
		qr = frappe.db.get_value("Quotation", source_name, "quotation_request")
		addr = ensure_customer_address(so.customer, lead=lead, quotation_request=qr)
		if addr:
			if not so.get("customer_address"):
				so.customer_address = addr
			if not so.get("shipping_address_name"):
				so.shipping_address_name = addr
	return so


def _pick_address_source(lead=None, quotation_request=None):
	"""Gather site address + GST fields from Quotation Request, Lead, and Scout Report."""
	data = {}
	if quotation_request and frappe.db.exists("SL Quotation Request", quotation_request):
		qr = (
			frappe.db.get_value(
				"SL Quotation Request",
				quotation_request,
				["site_name", "developer_gstin", "site_address", "site_city"],
				as_dict=True,
			)
			or {}
		)
		if qr.get("site_name"):
			data["site_name"] = qr["site_name"]
		if qr.get("developer_gstin"):
			data["gstin"] = qr["developer_gstin"]
		if qr.get("site_address"):
			data["site_address_line_1"] = qr["site_address"]
		if qr.get("site_city"):
			data["site_city"] = qr["site_city"]

	if lead and frappe.db.exists("Lead", lead):
		ld = (
			frappe.db.get_value(
				"Lead",
				lead,
				["site_name", "developer_gstin", "site_address", "site_city", "scout_report_reference"],
				as_dict=True,
			)
			or {}
		)
		data.setdefault("site_name", ld.get("site_name"))
		data.setdefault("gstin", ld.get("developer_gstin"))
		data.setdefault("site_address_line_1", ld.get("site_address"))
		data.setdefault("site_city", ld.get("site_city"))
		sr_name = ld.get("scout_report_reference")
		if sr_name and frappe.db.exists("SL Scout Report", sr_name):
			sr_fields = [
				"site_name",
				"gstin",
				"gst_category",
				"site_pin_code",
				"site_address_line_1",
				"site_address_line_2",
				"site_city",
				"site_state",
				"site_country",
			]
			sr = frappe.db.get_value("SL Scout Report", sr_name, sr_fields, as_dict=True) or {}
			for k in sr_fields:
				if not data.get(k) and sr.get(k):
					data[k] = sr.get(k)
	return {k: v for k, v in data.items() if v}


def ensure_customer_address(customer, lead=None, quotation_request=None):
	"""Ensure `customer` has a Billing/Shipping Address with GSTIN and GST Category."""
	existing = frappe.db.get_value(
		"Dynamic Link",
		{"parenttype": "Address", "link_doctype": "Customer", "link_name": customer},
		"parent",
	)
	if existing:
		return existing

	data = _pick_address_source(lead=lead, quotation_request=quotation_request)

	# If the Lead already has an Address, link it to this Customer and enrich GST fields if missing.
	if lead:
		lead_addr = frappe.db.get_value(
			"Dynamic Link",
			{"parenttype": "Address", "link_doctype": "Lead", "link_name": lead},
			"parent",
		)
		if lead_addr:
			addr = frappe.get_doc("Address", lead_addr)
			addr.append("links", {"link_doctype": "Customer", "link_name": customer})
			if data.get("gstin") and not addr.get("gstin"):
				addr.gstin = data["gstin"]
			if data.get("gst_category") and not addr.get("gst_category"):
				addr.gst_category = data["gst_category"]
			addr.save(ignore_permissions=True)
			_sync_customer_gst(customer, data)
			return addr.name

	country = data.get("site_country") or "India"
	if not (data.get("site_address_line_1") and data.get("site_city")) or (country == "India" and not data.get("site_state")):
		_sync_customer_gst(customer, data)
		return None

	addr_doc = frappe.get_doc({
		"doctype": "Address",
		"address_title": data.get("site_name") or customer,
		"address_type": "Billing",
		"address_line1": data["site_address_line_1"],
		"address_line2": data.get("site_address_line_2"),
		"city": data["site_city"],
		"state": data.get("site_state"),
		"pincode": data.get("site_pin_code"),
		"country": data.get("site_country") or "India",
		"gstin": data.get("gstin"),
		"gst_category": data.get("gst_category") or "Unregistered",
		"is_primary_address": 1,
		"is_shipping_address": 1,
		"links": [
			{"link_doctype": "Customer", "link_name": customer},
			*( [{"link_doctype": "Lead", "link_name": lead}] if lead else [] ),
		],
	}).insert(ignore_permissions=True)
	_sync_customer_gst(customer, data)
	return addr_doc.name


def _sync_customer_gst(customer, data):
	updates = {}
	if data.get("gstin") and not frappe.db.get_value("Customer", customer, "gstin"):
		updates["gstin"] = data["gstin"]
	if data.get("gst_category") and not frappe.db.get_value("Customer", customer, "gst_category"):
		updates["gst_category"] = data["gst_category"]
	if updates:
		frappe.db.set_value("Customer", customer, updates)


def customer_link_lead_address(doc, method=None):
	"""Hook on Customer after_insert: create/link Address with GST when converted from Lead."""
	if doc.get("lead_name"):
		ensure_customer_address(doc.name, lead=doc.lead_name)


def crm_sources(quotation):
	"""(lead, opportunity) names behind a Quotation — either may be None."""
	q = frappe.db.get_value("Quotation", quotation, ["quotation_to", "party_name", "opportunity"], as_dict=True)
	if not q:
		return None, None
	lead = q.party_name if q.quotation_to == "Lead" else frappe.db.get_value("Customer", q.party_name, "lead_name")
	opportunity = q.opportunity
	if not opportunity and lead:
		opportunity = frappe.db.get_value(
			"Opportunity", {"opportunity_from": "Lead", "party_name": lead, "status": ("!=", "Lost")}, "name",
			order_by="creation desc",
		)
	if not lead and opportunity:
		opp = frappe.db.get_value("Opportunity", opportunity, ["opportunity_from", "party_name"], as_dict=True)
		lead = opp.party_name if opp.opportunity_from == "Lead" else None
	return lead, opportunity


def fill_from_crm(so, quotation):
	lead, opportunity = crm_sources(quotation)
	values = {}
	if lead:
		ld = frappe.db.get_value(
			"Lead", lead,
			["company_name", "lead_name", "mobile_no", "email_id", "city",
			 "developer_name", "developer_contact_name", "developer_contact_number",
			 "developer_email", "developer_gstin", "site_name", "site_address", "site_city",
			 "estimated_height_m", "scout_report_reference"],
			as_dict=True,
		)
		values.update({
			"developer_name": ld.developer_name or ld.company_name or ld.lead_name,
			"developer_contact_person": ld.developer_contact_name or ld.lead_name,
			"developer_contact_number": ld.developer_contact_number or ld.mobile_no,
			"developer_email": ld.developer_email or ld.email_id,
			"site_name": ld.site_name,
			"gstin": ld.developer_gstin,
			"site_gst_category": "Unregistered",
			"site_address_line_1": ld.site_address,
			"site_city": ld.site_city or ld.city,
			"site_country": "India",
			"lift_height": ld.estimated_height_m,
		})
		if ld.scout_report_reference:
			sr = frappe.get_doc("SL Scout Report", ld.scout_report_reference)
			values.update({
				"gstin": values.get("gstin") or sr.get("gstin"),
				"site_gst_category": values.get("site_gst_category") or sr.get("gst_category") or "Unregistered",
				"site_address_line_1": values.get("site_address_line_1") or sr.site_address_line_1,
				"site_address_line_2": values.get("site_address_line_2") or sr.site_address_line_2,
				"site_pin_code": values.get("site_pin_code") or sr.site_pin_code,
				"site_city": values["site_city"] or sr.site_city,
				"site_state": values.get("site_state") or sr.get("site_state"),
				"site_country": values.get("site_country") or sr.get("site_country") or "India",
				"site_engineer_name": sr.site_engineer_name,
				"site_engineer_number": sr.site_engineer_contact,
				"site_contact_person": sr.site_supervisor_name,
				"site_contact_number": sr.site_supervisor_contact,
				"capacity_kg": sr.estimated_capacity_needed,
				"number_of_floors": sr.proposed_building_height,
				"lift_height": values["lift_height"] or sr.estimated_height_needed,
			})
	if opportunity:
		opp = frappe.db.get_value("Opportunity", opportunity, ["site_name", "lift_type", "estimated_height_m"], as_dict=True)
		lift_types = (frappe.get_meta("Sales Order").get_field("lift_type").options or "").split("\n")
		values.update({
			"site_name": opp.site_name or values.get("site_name"),
			"lift_type": opp.lift_type if opp.lift_type in lift_types else None,
			"lift_height": opp.estimated_height_m or values.get("lift_height"),
		})
	if quotation and frappe.db.exists("Quotation", quotation):
		qtn = frappe.db.get_value("Quotation", quotation, ["lift_type", "site_name"], as_dict=True)
		if qtn:
			if qtn.lift_type:
				values["lift_type"] = qtn.lift_type
			if qtn.site_name:
				values["site_name"] = qtn.site_name
	# Lift Model: the quotation's lift item, when it is one (setup/lift_models.py)
	for item in so.get("items") or []:
		if frappe.db.get_value("Item", item.item_code, "item_group") in lift_model_groups():
			values["lift_model"] = item.item_code
			break
	if not so.get("job_name") and values.get("developer_name"):
		values["job_name"] = " — ".join(filter(None, [values["developer_name"], values.get("site_city"), values.get("lift_model")]))

	for field, value in values.items():
		if value and not so.get(field):
			so.set(field, value)


def lift_model_groups():
	lft, rgt = frappe.db.get_value("Item Group", "Lift Models", ["lft", "rgt"]) or (0, 0)
	return frappe.get_all("Item Group", filters={"lft": (">=", lft), "rgt": ("<=", rgt)}, pluck="name")


def _quotations(so):
	return {i.prevdoc_docname for i in so.get("items") or [] if i.get("prevdoc_docname")}


def sales_order_confirm_opportunity(doc, method=None):
	# Sales guide 1.2 step 9: order confirmed -> Opportunity Order Confirmed, Sales Order Number.
	for quotation in _quotations(doc):
		_, opportunity = crm_sources(quotation)
		if opportunity:
			frappe.db.set_value("Opportunity", opportunity, {
				"order_confirmed": 1, "sales_order_number": doc.name, "order_confirmed_date": doc.transaction_date or today(),
			})


def sales_order_unconfirm_opportunity(doc, method=None):
	for opportunity in frappe.get_all("Opportunity", {"sales_order_number": doc.name}, pluck="name"):
		frappe.db.set_value("Opportunity", opportunity, {
			"order_confirmed": 0, "sales_order_number": None, "order_confirmed_date": None,
		})
