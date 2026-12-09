# Copyright (c) 2026, Sagar Lifts and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import getdate, today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	from_date = getdate(filters.from_date or today())
	to_date = getdate(filters.to_date or today())
	caller_filter = filters.get("caller")

	columns = [
		{"fieldname": "caller", "label": _("Caller"), "fieldtype": "Link", "options": "User", "width": 220},
		{"fieldname": "clients_contacted", "label": _("Clients Contacted"), "fieldtype": "Int", "width": 150},
		{"fieldname": "calls_logged", "label": _("Calls / Follow-ups Logged"), "fieldtype": "Int", "width": 180},
		{"fieldname": "leads_contacted", "label": _("Leads Contacted"), "fieldtype": "Int", "width": 140},
		{"fieldname": "quotations_followed_up", "label": _("Quotations Followed Up"), "fieldtype": "Int", "width": 170},
		{"fieldname": "last_contacted_on", "label": _("Last Contacted On"), "fieldtype": "Date", "width": 140},
	]

	cond = ["comment_type = 'Comment'", "date(creation) between %s and %s"]
	params = [from_date, to_date]
	if caller_filter:
		cond.append("comment_email = %s")
		params.append(caller_filter)

	rows = frappe.db.sql(
		f"""
		select
			comment_email as caller,
			count(distinct concat(reference_doctype, ':', reference_name)) as clients_contacted,
			count(*) as calls_logged,
			count(distinct case when reference_doctype = 'Lead' then reference_name end) as leads_contacted,
			count(distinct case when reference_doctype = 'Quotation' then reference_name end) as quotations_followed_up,
			max(date(creation)) as last_contacted_on
		from `tabComment`
		where {' and '.join(cond)}
			and (
				(reference_doctype = 'Lead' and content like '<b>Call #%%')
				or (reference_doctype = 'Quotation' and content like '<b>Quotation Follow-up%%')
			)
		group by comment_email
		order by clients_contacted desc, calls_logged desc
		""",
		tuple(params),
		as_dict=True,
	)

	total_clients = sum(r.clients_contacted for r in rows)
	total_calls = sum(r.calls_logged for r in rows)
	report_summary = [
		{"value": total_clients, "label": _("Total Clients Contacted"), "datatype": "Int", "indicator": "Blue"},
		{"value": total_calls, "label": _("Total Calls / Follow-ups"), "datatype": "Int", "indicator": "Green"},
	]

	return columns, rows, None, None, report_summary
