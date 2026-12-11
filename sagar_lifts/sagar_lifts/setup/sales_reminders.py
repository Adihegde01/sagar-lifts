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


def send_daily_caller_followup_notifications():
	"""Daily notification to each caller listing their Leads & Quotations due for follow-up today."""
	current_date = today()
	by_caller = {}

	leads = frappe.get_all(
		"Lead",
		filters={
			"assigned_caller": ["is", "set"],
			"next_follow_up_date": ["<=", current_date],
			"status": ["not in", ["Converted", "Do Not Contact"]],
		},
		fields=["name", "lead_name", "developer_name", "mobile_no", "next_follow_up_date", "assigned_caller"],
		order_by="next_follow_up_date asc",
	)
	for ld in leads:
		entry = by_caller.setdefault(ld.assigned_caller, {"leads": [], "quotations": []})
		entry["leads"].append(ld)

	quotations = frappe.get_all(
		"Quotation",
		filters={
			"next_follow_up_date": ["<=", current_date],
			"docstatus": 1,
			"status": ["not in", ["Won", "Lost", "Ordered", "Cancelled"]],
		},
		fields=["name", "customer_name", "party_name", "next_follow_up_date", "assigned_caller", "owner"],
		order_by="next_follow_up_date asc",
	)
	for qtn in quotations:
		targets = {qtn.assigned_caller} if qtn.assigned_caller else set()
		if not targets:
			targets.update(
				frappe.get_all(
					"ToDo",
					filters={"reference_type": "Quotation", "reference_name": qtn.name, "status": "Open"},
					pluck="allocated_to",
				)
			)
		if not targets and qtn.owner and qtn.owner != "Administrator":
			targets.add(qtn.owner)
		for target in targets:
			if target and target != "Guest":
				entry = by_caller.setdefault(target, {"leads": [], "quotations": []})
				entry["quotations"].append(qtn)

	can_email = frappe.db.exists("Email Account", {"default_outgoing": 1, "enable_outgoing": 1})
	for caller, items in by_caller.items():
		total_due = len(items["leads"]) + len(items["quotations"])
		if not total_due:
			continue

		lines = [f"<p>You have <b>{total_due}</b> client(s) scheduled for follow-up as of {formatdate(current_date)}:</p>"]
		if items["leads"]:
			lines.append("<p><b>Leads:</b></p><ul>")
			for ld in items["leads"]:
				label = ld.developer_name or ld.lead_name or ld.name
				phone = f" ({ld.mobile_no})" if ld.mobile_no else ""
				lines.append(f"<li>{label}{phone} — Due: {formatdate(ld.next_follow_up_date)} [{ld.name}]</li>")
			lines.append("</ul>")
		if items["quotations"]:
			lines.append("<p><b>Quotations:</b></p><ul>")
			for qtn in items["quotations"]:
				label = qtn.customer_name or qtn.party_name or qtn.name
				lines.append(f"<li>{label} — Due: {formatdate(qtn.next_follow_up_date)} [{qtn.name}]</li>")
			lines.append("</ul>")

		subject = f"Daily Follow-up Reminder: {total_due} client(s) to contact today"
		message = "".join(lines)
		doc_type = "Lead" if items["leads"] else "Quotation"
		doc_name = items["leads"][0].name if items["leads"] else items["quotations"][0].name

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
		if can_email:
			frappe.sendmail(recipients=[caller], subject=subject, message=message)
