# Copyright (c) 2026, Sagar Lifts and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

SHARE_AMOUNT_FIELDS = (
	"scouter_share",
	"caller_share",
	"senior_share",
	"admin_share",
	"additional_member_1_share",
)
SHARE_PERCENT_FIELDS = (
	"scouter_share_percent",
	"caller_share_percent",
	"senior_share_percent",
	"admin_share_percent",
)


INCENTIVE_ROLES = ("scouter", "caller", "senior", "admin")


class SLIncentiveRecord(Document):
	def validate(self):
		total_amount = flt(self.total_incentive_amount)
		for role in INCENTIVE_ROLES:
			if not self.get(f"{role}_involved"):
				self.set(f"{role}_share", 0)
				self.set(f"{role}_share_percent", 0)
			elif total_amount > 0:
				pct = flt(self.get(f"{role}_share_percent"))
				share = flt(self.get(f"{role}_share"))
				if pct > 0 and not share:
					self.set(f"{role}_share", flt((total_amount * pct) / 100.0, 2))
				elif share > 0 and not pct:
					self.set(f"{role}_share_percent", flt((share / total_amount) * 100.0, 2))

		self.total_shares_allocated = flt(sum(flt(self.get(f)) for f in SHARE_AMOUNT_FIELDS), 2)
		self.total_percent_allocated = flt(sum(flt(self.get(f)) for f in SHARE_PERCENT_FIELDS), 2)
		self.balance_unallocated = flt(total_amount - flt(self.total_shares_allocated), 2)

	def after_insert(self):
		_notify_accounts_for_incentive_payment(self)

	def on_update(self):
		# Runs on insert too; there is no "before" then, and after_insert notifies.
		_notify_accounts_if_changed(self)

	def on_submit(self):
		if not frappe.db.exists(
			"Notification Log",
			{"document_type": "SL Incentive Record", "document_name": self.name},
		):
			_notify_accounts_for_incentive_payment(self)

	def on_update_after_submit(self):
		self.validate()
		self.db_update()
		if self.has_value_changed("incentive_paid") and self.incentive_paid:
			_notify_incentive_paid(self)
		else:
			_notify_accounts_if_changed(self)


def _accounts_payment_recipients():
	from frappe.utils.user import get_users_with_role

	users = set()
	for role in ("SL Billing", "SL Accounts Caller", "Accounts Manager", "Accounts User"):
		users.update(get_users_with_role(role))
	return [u for u in users if u and u != "Guest" and u != frappe.session.user]


# Changes that matter to whoever pays the incentive.
WATCHED_FIELDS = (
	"total_incentive_amount",
	*SHARE_AMOUNT_FIELDS,
	*(f"{role}_{suffix}" for role in INCENTIVE_ROLES for suffix in ("name", "involved")),
	"additional_member_1",
)


def _notify_accounts_if_changed(doc):
	from sagar_lifts.sagar_lifts.doc_events import changed_field_labels

	changed = changed_field_labels(doc, WATCHED_FIELDS)
	if changed:
		_notify_accounts_for_incentive_payment(doc, changed=changed)


def _notify_accounts_for_incentive_payment(doc, changed=None):
	from frappe.utils.user import get_users_with_role
	from sagar_lifts.sagar_lifts.doc_events import _send_system_and_email_notification

	recipients = _accounts_payment_recipients()
	if not recipients:
		return

	ref = doc.get("quotation_reference") or doc.get("quotation_request_reference") or doc.name
	total = frappe.utils.fmt_money(flt(doc.total_incentive_amount), 2, "INR")
	lines = []
	for role, label in (("scouter", "Scouter"), ("caller", "Caller"), ("senior", "Senior"), ("admin", "Admin")):
		user = doc.get(f"{role}_name")
		share = flt(doc.get(f"{role}_share"))
		if doc.get(f"{role}_involved") and share > 0:
			lines.append(f"<li>{label} ({frappe.utils.escape_html(frappe.utils.get_fullname(user) if user else '-')}): ₹{share:,.2f}</li>")
	if doc.get("additional_member_1") and flt(doc.get("additional_member_1_share")) > 0:
		lines.append(
			f"<li>Additional ({frappe.utils.escape_html(frappe.utils.get_fullname(doc.additional_member_1))}): "
			f"₹{flt(doc.additional_member_1_share):,.2f}</li>"
		)
	breakdown = f"<ul>{''.join(lines)}</ul>" if lines else ""

	if changed:
		subject = f"Incentive Updated: {doc.name} ({total})"
		intro = (
			f"was updated by {frappe.utils.escape_html(frappe.utils.get_fullname(frappe.session.user))} "
			f"— changed: {frappe.utils.escape_html(', '.join(changed))}."
		)
	else:
		subject = f"Incentive Payment Due: {doc.name} ({total})"
		intro = "is approved and ready for payment by Accounts."
	message = (
		f"<p>Incentive Record <b>{frappe.utils.escape_html(doc.name)}</b> (Ref: {frappe.utils.escape_html(ref)}) "
		f"{intro}</p>"
		f"<p><b>Total Incentive Amount:</b> {total}</p>{breakdown}"
	)
	_send_system_and_email_notification(recipients, subject, message, "SL Incentive Record", doc.name)

	for billing_user in get_users_with_role("SL Billing"):
		if billing_user and billing_user != "Guest" and not frappe.db.exists(
			"ToDo",
			{"reference_type": "SL Incentive Record", "reference_name": doc.name, "allocated_to": billing_user, "status": "Open"},
		):
			frappe.get_doc({
				"doctype": "ToDo",
				"allocated_to": billing_user,
				"reference_type": "SL Incentive Record",
				"reference_name": doc.name,
				"date": frappe.utils.today(),
				"description": f"Process incentive payment for {doc.name} ({total})",
			}).insert(ignore_permissions=True)


def _notify_incentive_paid(doc):
	from frappe.utils.user import get_users_with_role
	from sagar_lifts.sagar_lifts.doc_events import _send_system_and_email_notification

	frappe.db.sql(
		"UPDATE `tabToDo` SET status = 'Closed' WHERE reference_type = 'SL Incentive Record' AND reference_name = %s AND status = 'Open'",
		doc.name,
	)

	recipients = set()
	for field in ("scouter_name", "caller_name", "senior_name", "admin_name", "additional_member_1"):
		if doc.get(field):
			recipients.add(doc.get(field))
	for role in ("SL Admin", "SL Sales Admin"):
		recipients.update(get_users_with_role(role))
	recipients.discard(frappe.session.user)

	total = frappe.utils.fmt_money(flt(doc.total_incentive_amount), 2, "INR")
	ref_no = f" (Ref: {frappe.utils.escape_html(doc.payment_reference)})" if doc.get("payment_reference") else ""
	subject = f"Incentive Paid: {doc.name} ({total})"
	message = (
		f"<p>Incentive payment for <b>{frappe.utils.escape_html(doc.name)}</b> ({total}) "
		f"has been marked as <b>Paid</b>{ref_no}.</p>"
	)
	_send_system_and_email_notification(list(recipients), subject, message, "SL Incentive Record", doc.name)


@frappe.whitelist()
def send_to_accounts_for_payment(incentive_record):
	"""Send an Incentive Record payment update to the Accounts department."""
	frappe.has_permission("SL Incentive Record", "read", incentive_record, throw=True)
	doc = frappe.get_doc("SL Incentive Record", incentive_record)
	_notify_accounts_for_incentive_payment(doc)
	return {"notified": True}
