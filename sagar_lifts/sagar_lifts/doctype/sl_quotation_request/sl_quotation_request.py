
# Copyright (c) 2026, Sagar Lifts and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class SLQuotationRequest(Document):
	def on_submit(self):
		if self.lead_reference:
			frappe.db.set_value("Lead", self.lead_reference, "quotation_request_submitted", 1)


@frappe.whitelist()
def get_lead_values(lead):
	"""Quotation Request fields pre-filled from the Lead and its Scout Report
	(sales guide 1.2 step 4) — the form only fills the ones still empty."""
	frappe.has_permission("Lead", "read", lead, throw=True)
	ld = frappe.get_doc("Lead", lead)
	values = {
		"developer_name": ld.get("developer_name") or ld.company_name or ld.lead_name,
		"developer_company": ld.get("developer_company") or ld.company_name,
		"developer_contact_name": ld.get("developer_contact_name") or ld.lead_name,
		"developer_contact_number": ld.get("developer_contact_number") or ld.mobile_no or ld.phone,
		"developer_email": ld.get("developer_email") or ld.email_id,
		"developer_gstin": ld.get("developer_gstin") or ld.get("gstin"),
		"developer_office_address": ld.get("developer_office_address"),
		"site_name": ld.get("site_name"),
		"site_address": ld.get("site_address") or "\n".join(filter(None, [
			ld.get("site_address_line_1"),
			ld.get("site_address_line_2"),
			ld.get("site_city") or ld.city,
			ld.get("site_state"),
			ld.get("site_pin_code"),
		])),
		"site_city": ld.get("site_city") or ld.city,
		"number_of_lifts": ld.get("estimated_lifts_required"),
		"required_height": ld.get("estimated_height_m"),
		"approximate_budget": ld.get("estimated_contract_value"),
		"scout_report_reference": ld.get("scout_report_reference"),
		"caller_involved": 1 if ld.get("assigned_caller") else 0,
		"caller_name": ld.get("assigned_caller"),
		"senior_involved": 1 if ld.get("assigned_senior") else 0,
		"senior_name": ld.get("assigned_senior"),
	}
	if values["scout_report_reference"]:
		sr = frappe.get_doc("SL Scout Report", values["scout_report_reference"])
		values.update({
			"site_address": values.get("site_address") or "\n".join(filter(None, [sr.site_address_line_1, sr.site_address_line_2, sr.site_city, sr.site_pin_code])),
			"site_city": values.get("site_city") or sr.site_city,
			"developer_office_address": values.get("developer_office_address") or sr.developer_office_address,
			"required_capacity": sr.estimated_capacity_needed,
			"budget_discussed": sr.budget_discussed,
			"competitor_rates_known": 1 if sr.competitor_rate else 0,
			"competitor_rate": sr.competitor_rate,
			"scouter_involved": 1,
			"scouter_name": sr.scouter_name,
		})
		values["number_of_lifts"] = values["number_of_lifts"] or sr.estimated_number_of_lifts
		values["required_height"] = values["required_height"] or sr.estimated_height_needed
		values["approximate_budget"] = values["approximate_budget"] or sr.approximate_budget
	return {k: v for k, v in values.items() if v}


@frappe.whitelist()
def get_incentive_record_values(quotation_request):
	"""Return SL Incentive Record defaults pre-filled from an SL Quotation Request."""
	frappe.has_permission("SL Quotation Request", "read", quotation_request, throw=True)
	qr = frappe.get_doc("SL Quotation Request", quotation_request)
	values = {
		"developer_name": qr.developer_name,
		"site_name": qr.site_name,
		"quotation_reference": qr.quotation_reference,
		"scouter_involved": qr.scouter_involved,
		"scouter_name": qr.scouter_name,
		"caller_involved": qr.caller_involved,
		"caller_name": qr.caller_name,
		"senior_involved": qr.senior_involved,
		"senior_name": qr.senior_name,
		"additional_member_1": qr.additional_team_member,
		"notes": qr.notes_on_involvement,
	}

	if qr.quotation_reference:
		qtn = frappe.db.get_value(
			"Quotation",
			qr.quotation_reference,
			["opportunity", "grand_total"],
			as_dict=True,
		)
		if qtn:
			values["opportunity_reference"] = qtn.opportunity
			values["contract_value"] = qtn.grand_total

		so_name = frappe.db.get_value(
			"Sales Order Item",
			{"prevdoc_docname": qr.quotation_reference, "docstatus": ["<", 2]},
			"parent",
		)
		if so_name:
			so = frappe.db.get_value(
				"Sales Order",
				so_name,
				["name", "transaction_date", "grand_total"],
				as_dict=True,
			)
			if so:
				values["sales_order"] = so.name
				values["order_confirmation_date"] = so.transaction_date
				values["contract_value"] = so.grand_total or values.get("contract_value")

	if not values.get("opportunity_reference") and qr.lead_reference:
		values["opportunity_reference"] = frappe.db.get_value(
			"Opportunity",
			{"opportunity_from": "Lead", "party_name": qr.lead_reference},
			"name",
		)

	return {k: v for k, v in values.items() if v}
