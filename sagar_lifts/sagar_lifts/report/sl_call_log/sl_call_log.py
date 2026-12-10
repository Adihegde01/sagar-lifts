# Copyright (c) 2026, Sagar Lifts and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import getdate, strip_html


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"fieldname": "creation", "label": _("Date & Time"), "fieldtype": "Datetime", "width": 160},
		{"fieldname": "reference_doctype", "label": _("Type"), "fieldtype": "Data", "width": 100},
		{
			"fieldname": "reference_name",
			"label": _("Lead / Quotation"),
			"fieldtype": "Dynamic Link",
			"options": "reference_doctype",
			"width": 180,
		},
		{"fieldname": "client_name", "label": _("Client / Developer"), "fieldtype": "Data", "width": 180},
		{"fieldname": "caller", "label": _("Caller"), "fieldtype": "Link", "options": "User", "width": 190},
		{"fieldname": "notes", "label": _("Call / Follow-up Notes"), "fieldtype": "Data", "width": 380},
	]

	cond = [
		"c.comment_type = 'Comment'",
		"((c.reference_doctype = 'Lead' and c.content like '<b>Call #%%')"
		" or (c.reference_doctype = 'Quotation' and c.content like '<b>Quotation Follow-up%%'))",
	]
	params = []

	if filters.get("lead"):
		cond.append("c.reference_doctype = 'Lead' and c.reference_name = %s")
		params.append(filters.lead)
	if filters.get("quotation"):
		cond.append("c.reference_doctype = 'Quotation' and c.reference_name = %s")
		params.append(filters.quotation)
	if filters.get("caller"):
		cond.append("c.comment_email = %s")
		params.append(filters.caller)
	if filters.get("from_date") and filters.get("to_date"):
		cond.append("date(c.creation) between %s and %s")
		params.extend([getdate(filters.from_date), getdate(filters.to_date)])

	raw = frappe.db.sql(
		f"""
		select
			c.creation,
			c.reference_doctype,
			c.reference_name,
			coalesce(
				nullif(ld.developer_name, ''),
				nullif(ld.lead_name, ''),
				nullif(qtn.customer_name, ''),
				qtn.party_name,
				c.reference_name
			) as client_name,
			c.comment_email as caller,
			c.content
		from `tabComment` c
		left join `tabLead` ld on c.reference_doctype = 'Lead' and c.reference_name = ld.name
		left join `tabQuotation` qtn on c.reference_doctype = 'Quotation' and c.reference_name = qtn.name
		where {' and '.join(cond)}
		order by c.creation desc
		""",
		tuple(params),
		as_dict=True,
	)

	rows = []
	for r in raw:
		text = " | ".join(line.strip() for line in strip_html(r.content or "").splitlines() if line.strip())
		rows.append({
			"creation": r.creation,
			"reference_doctype": r.reference_doctype,
			"reference_name": r.reference_name,
			"client_name": r.client_name,
			"caller": r.caller,
			"notes": text,
		})

	return columns, rows
