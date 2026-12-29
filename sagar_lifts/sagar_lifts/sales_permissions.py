"""Sales guide Section 9: Scouters, Callers and Seniors see only their own records.

"SL Scouter and SL Caller must never see each other's leads." Done with
permission_query_conditions (list views, reports, link search) and
has_permission (opening a record) from one set of SQL clauses, instead of a
User Permission per person that someone would have to keep up to date.

A user holding any SEE_ALL role (Supervisor, Sales Admin, Admin, ...) is not
restricted. Otherwise their roles' clauses are OR-ed: a Caller who is also a
Scouter sees the leads assigned to them plus the leads from their own reports.
"""

import frappe

SEE_ALL = {
	"Administrator",
	"System Manager",
	"SL Admin",
	"SL Management",
	"SL Sales Admin",
	"SL Sales Supervisor",
	# legacy flat sales role, from before the five-role split
	"SL Sales",
}

# An assigned Senior/Scouter sees the record only once the meeting is approved.
_APPROVED = "ifnull({t}meeting_approval_status, '') not in ('Pending Approval', 'Rejected')"
LEAD_ASSIGNEE = "(`tabLead`.assigned_senior = {user} and " + _APPROVED.replace("{t}", "`tabLead`.") + ")"
QUOTATION_ASSIGNEE = "(`tabQuotation`.assigned_senior = {user} and " + _APPROVED.replace("{t}", "`tabQuotation`.") + ")"
# same, inside a subquery on the other doctype
SUB_ASSIGNEE = "assigned_senior = {user} and " + _APPROVED.replace("{t}", "")
# Seniors approve Scouter meetings (doc_events.can_approve_meeting_for_user), so they must be able to open them.
_WITH_ROLE = "(select parent from `tabHas Role` where parenttype = 'User' and role = '%s')"
SCOUTER_MEETING = (
	"(`tab{dt}`.assigned_senior in " + _WITH_ROLE % "SL Scouter"
	+ " and `tab{dt}`.assigned_senior not in " + _WITH_ROLE % "SL Sales Senior" + ")"
)

# doctype -> role -> SQL clause; {user} is the escaped session user
OWN_RECORDS = {
	"Lead": {
		"SL Caller": "(`tabLead`.assigned_caller = {user} or `tabLead`.owner = {user})",
		"SL Scouter": "(`tabLead`.owner = {user} or " + LEAD_ASSIGNEE + " or `tabLead`.scout_report_reference in (select name from `tabSL Scout Report`"
		" where scouter_name = {user} or owner = {user}))",
		"SL Sales Senior": "(" + LEAD_ASSIGNEE + " or " + SCOUTER_MEETING.replace("{dt}", "Lead") +
		" or `tabLead`.owner = {user}"
		" or `tabLead`.name in (select party_name from `tabQuotation` where quotation_to = 'Lead' and " + SUB_ASSIGNEE + "))",
	},
	"SL Scout Report": {
		"SL Scouter": "(`tabSL Scout Report`.scouter_name = {user} or `tabSL Scout Report`.owner = {user})",
	},
	"SL Quotation Request": {
		"SL Caller": "(`tabSL Quotation Request`.requested_by = {user} or `tabSL Quotation Request`.owner = {user}"
		" or `tabSL Quotation Request`.lead_reference in (select name from `tabLead` where assigned_caller = {user}))",
		"SL Scouter": "(`tabSL Quotation Request`.requested_by = {user} or `tabSL Quotation Request`.owner = {user}"
		" or `tabSL Quotation Request`.scout_report_reference in (select name from `tabSL Scout Report` where scouter_name = {user} or owner = {user}))",
		"SL Sales Senior": "(`tabSL Quotation Request`.requested_by = {user} or `tabSL Quotation Request`.owner = {user}"
		" or `tabSL Quotation Request`.lead_reference in (select name from `tabLead` where " + SUB_ASSIGNEE + "))",
	},
	"Quotation": {
		"SL Caller": "(`tabQuotation`.assigned_caller = {user}"
		" or (`tabQuotation`.quotation_to = 'Lead' and `tabQuotation`.party_name in (select name from `tabLead` where assigned_caller = {user}))"
		" or `tabQuotation`.quotation_request in (select name from `tabSL Quotation Request` where requested_by = {user} or owner = {user}"
		" or lead_reference in (select name from `tabLead` where assigned_caller = {user}))"
		" or `tabQuotation`.name in (select reference_name from `tabToDo` where reference_type = 'Quotation' and allocated_to = {user} and status != 'Cancelled'))",
		"SL Sales Senior": "(" + QUOTATION_ASSIGNEE + " or " + SCOUTER_MEETING.replace("{dt}", "Quotation") +
		" or (`tabQuotation`.quotation_to = 'Lead' and `tabQuotation`.party_name in (select name from `tabLead` where " + SUB_ASSIGNEE + ")))",
	},
	"SL Incentive Record": {
		role: "{user} in (`tabSL Incentive Record`.scouter_name, `tabSL Incentive Record`.caller_name,"
		" `tabSL Incentive Record`.senior_name, `tabSL Incentive Record`.admin_name,"
		" `tabSL Incentive Record`.additional_member_1)"
		for role in ("SL Scouter", "SL Caller", "SL Sales Senior")
	},
}


def own_records_condition(doctype, user=None):
	"""SQL condition limiting `doctype` to the user's own records, or "" for no limit."""
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if roles & SEE_ALL:
		return ""
	clauses = [sql for role, sql in OWN_RECORDS[doctype].items() if role in roles]
	if not clauses:
		return ""  # not a sales role — the permission grid alone decides
	return "(" + " or ".join(c.format(user=frappe.db.escape(user)) for c in clauses) + ")"


def has_own_record_permission(doc, ptype=None, user=None, debug=False):
	# Frappe 16 treats a None from this hook as a denial, so "no extra limit"
	# must be True; the role grid still decides whether the role may act at all.
	if ptype == "create" or doc.is_new() or not doc.get("name"):
		return True
	condition = own_records_condition(doc.doctype, user)
	if not condition:
		return True
	return bool(frappe.db.sql(f"select 1 from `tab{doc.doctype}` where name = %s and {condition}", doc.name))


def lead_query(user=None, doctype=None):
	return own_records_condition("Lead", user)


def scout_report_query(user=None, doctype=None):
	return own_records_condition("SL Scout Report", user)


def quotation_request_query(user=None, doctype=None):
	return own_records_condition("SL Quotation Request", user)


def quotation_query(user=None, doctype=None):
	return own_records_condition("Quotation", user)


def incentive_record_query(user=None, doctype=None):
	return own_records_condition("SL Incentive Record", user)


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def users_with_role(doctype, txt, searchfield, start, page_len, filters):
	"""Link search for a User field limited to one or more roles, e.g.
	filters = {"role": "SL Caller"} or {"roles": ["SL Sales Senior", "SL Admin"]}."""
	roles = filters.get("roles") or filters.get("role")
	if isinstance(roles, str):
		roles = [r.strip() for r in roles.split(",") if r.strip()]
	roles = tuple(roles or [])
	if not roles:
		return []
	return frappe.db.sql(
		"""select distinct u.name, u.full_name from `tabUser` u
		join `tabHas Role` r on r.parent = u.name and r.parenttype = 'User'
		where r.role in %(roles)s and u.enabled = 1
			and (u.name like %(txt)s or u.full_name like %(txt)s)
		order by u.full_name limit %(start)s, %(page_len)s""",
		{"roles": roles, "txt": f"%{txt}%", "start": start, "page_len": page_len},
	)
