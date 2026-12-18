"""Sales Module reports (Sales Module Guide, Section 8.2).

The guide describes these as saved list-view filters ("CRM -> Lead ->
Filter by Assigned Caller"), fitting its own "no-code" framing. Built here
as Query Reports instead — same information, but shareable, independently
filterable, and verifiable by actually running the SQL rather than by
screenshotting a filtered list view.

"Used By" maps to the flat SL Sales/SL Admin/SL Management roles (Supervisor
duties fold into SL Admin — see sales_module_notifications.py docstring for
the same reasoning).
"""

import frappe

REPORTS = [
	{
		"report_name": "SL Scouter Performance - Leads Generated",
		"ref_doctype": "SL Scout Report",
		"roles": ["SL Admin", "SL Management", "SL Sales Admin"],
		"query": """
			select scouter_name,
				count(*) as reports_submitted,
				sum(case when lead_created = 1 then 1 else 0 end) as leads_generated
			from `tabSL Scout Report`
			group by scouter_name
			order by leads_generated desc
		""",
	},
]


REMOVED_REPORTS = (
	"SL Quotations Expiring This Week",
	"SL Opportunity Conversion Rate",
	"SL Monthly Incentives Paid",
	"SL Pipeline Value - Open Opportunities",
	"SL Clients Contacted",
	"SL Leads with No Activity 7+ Days",
	"SL Caller Performance - Conversions",
	"SL All Active Leads by Caller",
)


def setup_sales_module_reports():
	for report_name in REMOVED_REPORTS:
		if frappe.db.exists("Report", report_name):
			frappe.delete_doc("Report", report_name, ignore_permissions=True, force=True)

	for spec in REPORTS:
		if frappe.db.exists("Report", spec["report_name"]):
			doc = frappe.get_doc("Report", spec["report_name"])
		else:
			doc = frappe.new_doc("Report")
			doc.report_name = spec["report_name"]

		doc.ref_doctype = spec["ref_doctype"]
		doc.report_type = "Query Report"
		doc.module = "sagar-lifts"
		doc.is_standard = "No"
		doc.query = spec["query"].strip()
		doc.set("roles", [])
		for role in spec["roles"]:
			doc.append("roles", {"role": role})
		doc.save(ignore_permissions=True)
