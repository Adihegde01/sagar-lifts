"""Weekly sales-cadence reminders (Sales Module Guide, Section 6.6, #22-24).

"Every Monday"/"Every Friday" triggers have no document to hang a Frappe
Notification off of, so they're sent as scheduler cron jobs instead (wired
in hooks.scheduler_events), following the same bell-plus-email pattern
already used for collection review reminders (collection.py).
"""

import frappe
from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification
from frappe.utils import formatdate, today
from frappe.utils.user import get_users_with_role

MONDAY_REMINDERS = [
	(
		"Weekly Scout Report Submission Due",
		"Please submit this week's SL Scout Report(s) before end of day.",
		"SL Scouter",
	),
	(
		"Weekly Caller Log Review Due",
		"Please review this week's Lead follow-up logs and caller remarks.",
		"SL Sales Supervisor",
	),
]

FRIDAY_REMINDERS = [
	(
		"Weekly Sales Review Due",
		"Please review this week's sales activity — caller logs, meetings held, and pipeline status.",
		"SL Sales Admin",
	),
]


def _send_reminders(items):
	can_email = frappe.db.exists("Email Account", {"default_outgoing": 1, "enable_outgoing": 1})
	for subject, message, role in items:
		users = get_users_with_role(role)
		if not users:
			continue
		enqueue_create_notification(
			users, {"type": "Alert", "subject": subject, "email_content": message, "document_type": "Lead"}
		)
		if can_email:
			frappe.sendmail(recipients=users, subject=subject, message=message)


def send_monday_sales_reminders():
	_send_reminders(MONDAY_REMINDERS)


def send_friday_sales_reminders():
	_send_reminders(FRIDAY_REMINDERS)


DAILY_RUN_HOUR = 9  # hooks.scheduler_events cron "0 9 * * *"


def _quotation_followup_targets(qtn):
	targets = {qtn.assigned_caller} if qtn.get("assigned_caller") else set()
	if not targets:
		targets.update(
			frappe.get_all(
				"ToDo",
				filters={"reference_type": "Quotation", "reference_name": qtn.name, "status": "Open"},
				pluck="allocated_to",
			)
		)
	if not targets and qtn.get("owner") and qtn.owner != "Administrator":
		targets.add(qtn.owner)
	return {t for t in targets if t and t != "Guest"}


def send_daily_caller_followup_notifications():
	"""Daily notification to each caller listing the Leads & Quotations whose follow-up is today.

	Only today's: overdue ones have their own "SL Follow Up Overdue" notification,
	and repeating them here made every day's reminder look the same.
	"""
	current_date = today()
	by_caller = {}

	leads = frappe.get_all(
		"Lead",
		filters={
			"assigned_caller": ["is", "set"],
			"next_follow_up_date": current_date,
			"status": ["not in", ["Converted", "Do Not Contact"]],
		},
		fields=["name", "lead_name", "developer_name", "mobile_no", "next_follow_up_date", "assigned_caller"],
	)
	for ld in leads:
		by_caller.setdefault(ld.assigned_caller, {"leads": [], "quotations": []})["leads"].append(ld)

	quotations = frappe.get_all(
		"Quotation",
		filters={
			"next_follow_up_date": current_date,
			"docstatus": 1,
			"status": ["not in", ["Won", "Lost", "Ordered", "Cancelled"]],
		},
		fields=["name", "customer_name", "party_name", "next_follow_up_date", "assigned_caller", "owner"],
	)
	for qtn in quotations:
		for target in _quotation_followup_targets(qtn):
			by_caller.setdefault(target, {"leads": [], "quotations": []})["quotations"].append(qtn)

	for caller, items in by_caller.items():
		_send_followup_reminder(caller, items["leads"], items["quotations"], current_date)


def _send_followup_reminder(caller, leads, quotations, current_date):
	total_due = len(leads) + len(quotations)
	if not total_due:
		return

	lines = [f"<p>You have <b>{total_due}</b> client(s) scheduled for follow-up on {formatdate(current_date)}:</p>"]
	if leads:
		lines.append("<p><b>Leads:</b></p><ul>")
		for ld in leads:
			label = ld.developer_name or ld.lead_name or ld.name
			phone = f" ({ld.mobile_no})" if ld.mobile_no else ""
			lines.append(f"<li>{label}{phone} [{ld.name}]</li>")
		lines.append("</ul>")
	if quotations:
		lines.append("<p><b>Quotations:</b></p><ul>")
		for qtn in quotations:
			label = qtn.customer_name or qtn.party_name or qtn.name
			lines.append(f"<li>{label} [{qtn.name}]</li>")
		lines.append("</ul>")

	subject = f"Daily Follow-up Reminder: {total_due} client(s) to contact today"
	message = "".join(lines)
	doc_type = "Lead" if leads else "Quotation"
	doc_name = leads[0].name if leads else quotations[0].name

	enqueue_create_notification(
		[caller],
		{
			"type": "Alert",
			"subject": subject,
			"email_content": message,
			"document_type": doc_type,
			"document_name": doc_name,
		},
	)
	if frappe.db.exists("Email Account", {"default_outgoing": 1, "enable_outgoing": 1}):
		frappe.sendmail(recipients=[caller], subject=subject, message=message)


def followup_set_for_today(doc, method=None):
	"""Follow-up date set to today after the 09:00 run: remind the caller now, not tomorrow."""
	if str(doc.get("next_follow_up_date") or "") != today() or not doc.has_value_changed("next_follow_up_date"):
		return
	if frappe.utils.now_datetime().hour < DAILY_RUN_HOUR:
		return  # the 09:00 run will include it
	if doc.doctype == "Lead":
		if doc.status in ("Converted", "Do Not Contact") or not doc.assigned_caller:
			return
		_send_followup_reminder(doc.assigned_caller, [doc], [], today())
	elif doc.docstatus == 1 and doc.status not in ("Won", "Lost", "Ordered", "Cancelled"):
		for target in _quotation_followup_targets(doc):
			_send_followup_reminder(target, [], [doc], today())
