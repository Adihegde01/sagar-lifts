# Copyright (c) 2026, Sagar Lifts and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class SLScoutReport(Document):
	def validate(self):
		# A scouter files reports as themselves only — the field is read-only for
		# them in the form, this keeps API/import writes honest too.
		if not frappe.utils.has_common(
			frappe.get_roles(), ["SL Admin", "SL Sales Admin", "System Manager"]
		):
			self.scouter_name = frappe.session.user

	def on_submit(self):
		# Sales guide 1.2 step 2: every submitted scout report becomes a CRM Lead.
		# An amended report takes over its cancelled original's Lead instead of
		# creating a duplicate.
		lead = self.lead_reference or (
			self.amended_from and frappe.db.get_value("Lead", {"scout_report_reference": self.amended_from})
		)
		if lead:
			frappe.db.set_value("Lead", lead, "scout_report_reference", self.name)
		else:
			lead = frappe.get_doc({"doctype": "Lead", **self.lead_values()}).insert(ignore_permissions=True).name
			self._create_lead_address(lead)
			frappe.msgprint(
				frappe._("Lead {0} created").format(frappe.utils.get_link_to_form("Lead", lead)), alert=True
			)
		self.db_set({"lead_created": 1, "lead_reference": lead})

	def _create_lead_address(self, lead):
		country = self.get("site_country") or "India"
		if not (self.site_address_line_1 and self.site_city) or (country == "India" and not self.get("site_state")):
			return
		frappe.get_doc({
			"doctype": "Address",
			"address_title": self.site_name or self.developer_builder_name or lead,
			"address_type": "Billing",
			"address_line1": self.site_address_line_1,
			"address_line2": self.site_address_line_2,
			"city": self.site_city,
			"state": self.get("site_state"),
			"pincode": self.site_pin_code,
			"country": country,
			"gstin": self.get("gstin"),
			"gst_category": self.get("gst_category") or "Unregistered",
			"is_primary_address": 1,
			"links": [{"link_doctype": "Lead", "link_name": lead}],
		}).insert(ignore_permissions=True)

	def before_update_after_submit(self):
		if self.has_value_changed("assigned_to_caller") and self.assigned_to_caller and not self.assignment_date:
			self.assignment_date = frappe.utils.today()

	def on_update_after_submit(self):
		# Sales Admin assigns the caller here after submit; the Lead is what the
		# caller works from, so push it across (via save, so the "New Lead
		# Assigned to Caller" notification fires).
		if not (self.lead_reference and self.assigned_to_caller):
			return
		if not self.has_value_changed("assigned_to_caller"):
			return
		lead = frappe.get_doc("Lead", self.lead_reference)
		if lead.assigned_caller != self.assigned_to_caller:
			lead.assigned_caller = self.assigned_to_caller
			lead.save(ignore_permissions=True)

	def lead_values(self):
		# "A — Hot Lead" -> "A Hot" (Lead's Lead Quality options)
		grade, _, label = (self.lead_quality_rating or "").partition(" — ")
		return {
			"customer_name": self.developer_builder_name,
			"company_name": self.developer_builder_name,
			"first_name": self.decision_maker_name or self.developer_builder_name,
			"mobile_no": self.decision_maker_contact or self.site_supervisor_contact,
			"email_id": self.decision_maker_email,
			"city": self.site_city,
			"utm_source": "Scouting",
			"scout_report_reference": self.name,
			"assigned_caller": self.assigned_to_caller,
			"lead_quality": f"{grade} {label.split()[0]}" if label else None,
			"developer_name": self.developer_builder_name,
			"developer_company": self.developer_builder_name,
			"developer_contact_name": self.decision_maker_name or self.developer_builder_name,
			"developer_contact_number": self.decision_maker_contact or self.site_supervisor_contact,
			"developer_email": self.decision_maker_email,
			"developer_gstin": self.get("gstin"),
			"developer_office_address": self.developer_office_address,
			"site_name": self.site_name,
			"site_address": "\n".join(filter(None, [
				self.site_address_line_1,
				self.site_address_line_2,
				self.site_city,
				self.site_pin_code,
			])),
			"site_city": self.site_city,
			"proposed_building_height_floors": self.proposed_building_height,
			"estimated_lifts_required": self.estimated_number_of_lifts,
			"estimated_height_m": self.estimated_height_needed,
			"competitor_at_site": self.competitor_lift_present_on_site,
			"competitor_name": self.competitor_name,
			"caller_remarks": self.special_notes_for_calling_team,
		}
