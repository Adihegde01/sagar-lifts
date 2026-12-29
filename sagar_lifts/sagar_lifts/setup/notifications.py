"""Notification & Alert Specification (implementation plan, Section 8).

Every automation trigger delivered as a Frappe Notification — Email plus a
System Notification (bell icon) — rather than as custom code. Recipients are
either a Role (everyone holding it gets notified) or a document field holding
a User (e.g. the Collection Lead resolved for that invoice's job).

Two adaptations from the plan's literal wording, called out inline below:
  - PM Overdue targets Maintenance Schedule Detail, which has no sales_order
    field of its own; the subject uses the item/parent schedule instead.
  - The escalation ladder adds `outstanding_amount > 0` to every rung so a
    settled invoice doesn't keep re-alerting — implicit in "escalation",
    not spelled out in the plan's trigger table.
"""

import frappe
from frappe.email.doctype.notification.notification import create_notifications


def _role(role):
	return {"receiver_by_role": role}


def _field(fieldname):
	return {"receiver_by_document_field": fieldname}


BASE = {
	"channel": "Email",
	"send_system_notification": 1,
	"notification_type": "Alert",
	"condition_type": "Python",
}

NOTIFICATIONS = [
	# --- Event-based notifications ---------------------------------------
	{
		**BASE,
		"name": "SL New Order - Billing",
		"document_type": "Sales Order",
		"event": "Submit",
		"subject": "New Order Confirmed — {{ doc.name }} — Advance PI drafted, review and submit",
		"recipients": [_role("SL Billing")],
	},
	{
		**BASE,
		"name": "SL New Order - Manufacturing",
		"document_type": "Sales Order",
		"event": "Submit",
		"condition": "doc.lift_type == 'Construction'",
		"subject": "New Production Order — {{ doc.name }} — {{ doc.lift_model }}",
		"message": "<p>New Install order {{ doc.name }} ({{ doc.job_name or doc.customer_name }}) is confirmed.</p>"
		"<p>Its Job BOM is drafted from the {{ doc.lift_model }} template — open the order's Manufacturing tab to"
		" review it. If the model has no template BOM yet, use Create BOM there.</p>",
		"recipients": [_role("SL Manufacturing")],
	},
	{
		**BASE,
		"name": "SL Advance Received - Dispatch",
		"document_type": "Sales Order",
		"event": "Value Change",
		"value_changed": "advance_received",
		"condition": "doc.advance_received == 1",
		"subject": "Dispatch Cleared — Advance Received — {{ doc.name }}",
		"recipients": [_role("SL Dispatch")],
	},
	{
		**BASE,
		"name": "SL Dispatch Done - Billing",
		"document_type": "Delivery Note",
		"event": "Submit",
		"subject": "Material Dispatched — Raise On Delivery PI",
		"recipients": [_role("SL Billing")],
	},
	{
		**BASE,
		"name": "SL Dispatch Done - Dispatch Reminder",
		"document_type": "Delivery Note",
		"event": "Submit",
		"subject": "Action Required — Collect Signed Challan",
		"recipients": [_role("SL Dispatch")],
	},
	{
		**BASE,
		"name": "SL Handover - Service Manager",
		"document_type": "Sales Order",
		"event": "Value Change",
		"value_changed": "deployment_status",
		"condition": "doc.deployment_status == 'Handed Over'",
		"subject": "New Lift Handed Over — Add to Maintenance Route",
		"recipients": [_role("SL Service Manager")],
	},
	{
		**BASE,
		"name": "SL Handover - Billing",
		"document_type": "Sales Order",
		"event": "Value Change",
		"value_changed": "deployment_status",
		"condition": "doc.deployment_status == 'Handed Over'",
		"subject": "Handover Confirmed — Raise Handover PI",
		"recipients": [_role("SL Billing")],
	},
	{
		**BASE,
		"name": "SL AMC Period Starts",
		"document_type": "Sales Order",
		"event": "Days After",
		"date_changed": "amc_start_date",
		"days_in_advance": 0,
		"subject": "AMC Now Active — {{ doc.name }}",
		"recipients": [_role("SL Billing"), _role("SL Service Manager")],
	},
	{
		**BASE,
		"name": "SL PM Overdue",
		"document_type": "Maintenance Schedule Detail",
		"event": "Days After",
		"date_changed": "scheduled_date",
		"days_in_advance": 25,
		"condition": "doc.completion_status != 'Fully Completed'",
		"subject": "PM OVERDUE — {{ doc.item_name }} ({{ doc.parent }})",
		"recipients": [_role("SL Service Manager"), _role("SL Admin"), _role("SL Management")],
	},
	{
		# Lock-In row 14: set by tasks.flag_overdue_pm_visits after the 25th.
		**BASE,
		"name": "SL PM Overdue - Order",
		"document_type": "Sales Order",
		"event": "Value Change",
		"value_changed": "pm_visit_overdue",
		"condition": "doc.pm_visit_overdue == 1",
		"subject": "PM OVERDUE — {{ doc.name }} — {{ doc.job_name or doc.customer_name }}",
		"recipients": [
			_role("SL Service Manager"), _field("assigned_technician"), _role("SL Admin"), _role("SL Management"),
		],
	},
	{
		# Lock-In row 4: ERPNext's reorder job raised a purchase request because
		# an item fell below its re-order level (Item > Auto re-order).
		**BASE,
		"name": "SL Low Stock - Purchase Request",
		"document_type": "Material Request",
		"event": "Submit",
		"condition": "doc.auto_created_via_reorder == 1",
		"subject": "Low stock — purchase request {{ doc.name }} raised for {{ doc.items|length }} item(s)",
		"message": "<p>These items fell below their minimum stock:</p><ul>{% for d in doc.items %}"
		"<li>{{ d.item_code }} — {{ d.qty }} {{ d.uom }} to {{ d.warehouse }}"
		" (re-order level {{ d.reorder_level }}, projected {{ d.projected_on_hand }})</li>{% endfor %}</ul>",
		"recipients": [_role("SL Stores")],
	},
	# --- Collection workflow, Step 1: PI raised -----------------------------
	{
		**BASE,
		"name": "SL New PI - Collection Lead",
		"document_type": "Sales Invoice",
		"event": "Submit",
		"condition": "doc.pi_type == 'Proforma Invoice'",
		"subject": "New PI Raised — {{ doc.name }} — {{ doc.customer_name }} — ₹{{ doc.grand_total }}",
		"message": (
			"A new Proforma Invoice has been raised for {{ doc.customer_name }}. PI: {{ doc.name }}. "
			"Amount: ₹{{ doc.grand_total }}. Due Date: {{ doc.due_date }}. Please begin follow up and "
			"log all interactions as comments on this PI."
		),
		"recipients": [_field("collection_lead")],
	},
	{
		**BASE,
		"name": "SL New PI - Accounts Caller",
		"document_type": "Sales Invoice",
		"event": "Submit",
		"condition": "doc.pi_type == 'Proforma Invoice'",
		"subject": "New PI — Add to Follow Up List — {{ doc.name }} — {{ doc.customer_name }}",
		"message": (
			"New PI {{ doc.name }} raised for {{ doc.customer_name }}. Amount ₹{{ doc.grand_total }}. "
			"Due: {{ doc.due_date }}. Please add to your calling schedule and log all interactions."
		),
		"recipients": [_field("accounts_caller")],
	},
	{
		**BASE,
		"name": "SL Payment Commitment Due Today",
		"document_type": "Sales Invoice",
		"event": "Days After",
		"date_changed": "payment_committed_date",
		"days_in_advance": 0,
		"condition": "doc.commitment_fulfilled == 0",
		"subject": "Payment Commitment Due Today — {{ doc.customer_name }} — ₹{{ doc.payment_committed_amount }}",
		"message": (
			"{{ doc.customer_name }} had committed payment of ₹{{ doc.payment_committed_amount }} by today. "
			"Please verify if payment received and update the PI."
		),
		"recipients": [_field("collection_lead"), _field("accounts_caller")],
	},
	{
		**BASE,
		"name": "SL Payment Commitment Missed",
		"document_type": "Sales Invoice",
		"event": "Days After",
		"date_changed": "payment_committed_date",
		"days_in_advance": 2,
		"condition": "doc.commitment_fulfilled == 0",
		"subject": "COMMITMENT MISSED — {{ doc.customer_name }} — ₹{{ doc.payment_committed_amount }}",
		"message": (
			"Payment commitment of ₹{{ doc.payment_committed_amount }} from {{ doc.customer_name }} due on "
			"{{ doc.payment_committed_date }} has not been fulfilled. Escalation required."
		),
		"recipients": [_field("collection_lead"), _field("accounts_caller"), _role("SL Admin")],
	},
	{
		**BASE,
		"name": "SL Dismantling Confirmed",
		"document_type": "Sales Order",
		"event": "Value Change",
		"value_changed": "deployment_status",
		"condition": "doc.deployment_status == 'Dismantled'",
		"subject": "Lift Dismantled — Action Required",
		"recipients": [_role("SL Billing"), _role("SL Service Manager")],
	},
	{
		**BASE,
		"name": "SL Contractor Bill Approved",
		"document_type": "Purchase Invoice",
		"event": "Value Change",
		"value_changed": "approved_by_manufacturing",
		"condition": "doc.bill_type == 'Contractor' and doc.approved_by_manufacturing == 1",
		"subject": "Contractor Bill Approved — Process Payment",
		"recipients": [_role("SL Billing")],
	},
	{
		**BASE,
		"name": "SL Outstanding Flag - All Sites",
		"document_type": "Sales Invoice",
		"event": "Days After",
		"date_changed": "due_date",
		"days_in_advance": 1,
		"condition": "doc.status == 'Overdue'",
		"subject": "Outstanding Flag — All Sites of {{ doc.customer_name }} Flagged",
		"recipients": [_role("SL Service Manager"), _role("SL Billing")],
	},
	# --- Outstanding-escalation ladder (Sales Invoice, Days Before/After Due) --
	{
		**BASE,
		"name": "SL Payment Due 7 Days Before",
		"document_type": "Sales Invoice",
		"event": "Days Before",
		"date_changed": "due_date",
		"days_in_advance": 7,
		"condition": "doc.outstanding_amount > 0",
		"subject": "Payment Due in 7 Days — {{ doc.name }} — {{ doc.customer_name }}",
		"recipients": [_field("collection_lead")],
	},
	{
		**BASE,
		"name": "SL Payment Due Today",
		"document_type": "Sales Invoice",
		"event": "Days After",
		"date_changed": "due_date",
		"days_in_advance": 0,
		"condition": "doc.outstanding_amount > 0",
		"subject": "PAYMENT DUE TODAY — {{ doc.name }} — ₹{{ doc.outstanding_amount }}",
		"recipients": [_field("collection_lead"), _role("SL Billing")],
	},
	{
		**BASE,
		"name": "SL Overdue 7 Days",
		"document_type": "Sales Invoice",
		"event": "Days After",
		"date_changed": "due_date",
		"days_in_advance": 7,
		"condition": "doc.outstanding_amount > 0",
		"subject": "OVERDUE 7 Days — {{ doc.name }} — ₹{{ doc.outstanding_amount }}",
		"recipients": [_field("collection_lead"), _role("SL Billing")],
	},
	{
		**BASE,
		"name": "SL Overdue 15 Days",
		"document_type": "Sales Invoice",
		"event": "Days After",
		"date_changed": "due_date",
		"days_in_advance": 15,
		"condition": "doc.outstanding_amount > 0",
		"subject": "OVERDUE 15 Days — Management Alerted — {{ doc.name }}",
		"recipients": [_field("collection_lead"), _role("SL Billing"), _role("SL Management")],
	},
	{
		**BASE,
		"name": "SL Overdue 30 Days",
		"document_type": "Sales Invoice",
		"event": "Days After",
		"date_changed": "due_date",
		"days_in_advance": 30,
		"condition": "doc.outstanding_amount > 0",
		"subject": "OVERDUE 30 Days — Developer Account Flagged — {{ doc.name }}",
		"recipients": [_field("collection_lead"), _role("SL Billing"), _role("SL Management")],
	},
	{
		**BASE,
		"name": "SL Overdue 60 Days",
		"document_type": "Sales Invoice",
		"event": "Days After",
		"date_changed": "due_date",
		"days_in_advance": 60,
		"condition": "doc.outstanding_amount > 0",
		"subject": "URGENT — 60 Days Overdue — Personal Review Required",
		"recipients": [_role("SL Management")],
	},
	{
		**BASE,
		"name": "SL Overdue 90 Plus Days",
		"document_type": "Sales Invoice",
		"event": "Days After",
		"date_changed": "due_date",
		"days_in_advance": 90,
		"condition": "doc.outstanding_amount > 0",
		"subject": "BAD DEBT RISK — 90+ Days — {{ doc.customer_name }}",
		"recipients": [_role("SL Management")],
	},
]


def setup_notifications():
	# Its condition looked up other invoices via frappe.db, which notification
	# conditions can't do on every Frappe version — it broke every Sales Invoice
	# save. Replaced by doc_events.sales_invoice_warn_previous_pi_unpaid.
	frappe.db.delete("Notification", {"name": "SL Previous PI Unpaid Warning"})
	create_notifications(NOTIFICATIONS, update=True)
	# Hand-built copies from the guide (any name) break every save of their
	# doctype: frappe.db lookups, or the removed is_contractor_bill field
	# (now bill_type — see "SL Contractor Bill Approved"). Disable, don't delete.
	frappe.db.sql(
		"""update `tabNotification` set enabled = 0
		where enabled = 1 and (`condition` like '%%frappe.db%%' or `condition` like '%%is_contractor_bill%%')"""
	)
