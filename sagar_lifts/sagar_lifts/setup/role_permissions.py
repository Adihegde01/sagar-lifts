"""Role Permissions Manager grids — transcribed from the No-Code Guide,
Section 4/5, for the four core doctypes: Sales Order, Delivery Note, Sales
Invoice, Maintenance Visit.

Cells left out of a role's dict are "No" (absent Custom DocPerm = no access,
same as an all-zero row, so a zeroed row is never added just to say "No").

"Own accounts only" (SL Collection Lead) is a per-user User Permission on
Customer, not built here — assigning each Collection Lead's own developer
accounts needs real user/customer data (Phase 1).

"Own only" (SL Technician, Maintenance Visit) IS built here, as if_owner=1 —
a technician's assigned visits are the ones they create from the mobile app,
so doc ownership is the right native restriction.

Sales Order also gets a permlevel=1 row for SL Admin/SL Management — the
override-field permission level (Dispatch Override Approved etc.) needs at
least one role granted that level or the field is uneditable/hidden to
everyone, Admin included.
"""

import frappe
from frappe.permissions import setup_custom_perms

CORE_DOCTYPE_GRID = {
	# Sales Module Guide, Section 9 — adapted from its literal 5-tier grid
	# (SL Scouter/Caller/Supervisor/Senior/Admin) to the flat SL Sales/SL
	# Admin roles this build uses. Without these, SL Sales/SL Admin had zero
	# Custom DocPerm on these three ERPNext-native doctypes and couldn't
	# open the Lead list at all.
	# Sales Module guide Sections 9 and 11, five sales roles. Scouter, Caller
	# and Senior rows are narrowed to their own records by sales_permissions.py.
	"Lead": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1),
		"SL Management": dict(read=1, write=1, create=1, delete=1),
		"SL Sales Admin": dict(read=1, write=1, create=1, delete=1),
		"SL Sales Supervisor": dict(read=1, write=1, create=1),
		"SL Caller": dict(read=1, write=1, create=1),
		"SL Sales Senior": dict(read=1, write=1, create=1),
		"SL Scouter": dict(read=1, write=1, create=1),
		"SL Sales": dict(read=1, write=1, create=1),
	},
	"Opportunity": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1),
		"SL Management": dict(read=1, write=1, create=1),
		"SL Sales Admin": dict(read=1, write=1, create=1, delete=1),
		# STEP 9: Senior reads all, writes meeting notes, can't create
		"SL Sales Senior": dict(read=1, write=1),
		"SL Sales Supervisor": dict(read=1),
		# Guide, Section 9 STEP 9: "They cannot create new Opportunities —
		# Admin does that from Leads." SL Sales gets write (to log meeting
		# notes/outcomes) but not create.
		"SL Sales": dict(read=1, write=1),
	},
	"Quotation": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Management": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		# 2.2 MUST: only Sales Admin (and Management) generates a Quotation
		"SL Sales Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Sales Supervisor": dict(read=1, write=1, submit=1),
		"SL Sales Senior": dict(read=1, write=1, submit=1),
		# notified "Quotation ready — share with developer"; updates follow-up notes
		# (submit=1 lets SL Caller save allow_on_submit fields on submitted Quotations; create=0 keeps generation Admin-only)
		"SL Caller": dict(read=1, write=1, submit=1),
		"SL Manufacturing": dict(read=1),
		"SL Billing": dict(read=1),
		# Guide, Section 2.2 MUST / Section 9 NEVER: "Sales Admin must be the
		# only person who can generate a Quotation." SL Sales gets read-only.
		"SL Sales": dict(read=1),
	},
	# The Purchase Order form needs the company address ("Sagar Lifts-Billing");
	# without read on Address the PO can't be filled in by anyone but Administrator.
	"Address": {
		"SL Admin": dict(read=1),
	},
	# Billing records the money received against each PI (Advance, On Delivery,
	# Handover, AMC) and raises the Tax Invoice after it. No SL role could
	# create one before this.
	"Payment Entry": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Billing": dict(read=1, write=1, create=1, submit=1),
		"SL Management": dict(read=1),
		"SL Collection Lead": dict(read=1),
	},
	"SL Scout Report": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Sales Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Sales": dict(read=1, write=1, create=1, submit=1),
		"SL Sales Supervisor": dict(read=1),
		"SL Scouter": dict(read=1, write=1, create=1, submit=1),
	},
	"SL Quotation Request": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Management": dict(read=1, write=1, create=1, submit=1, cancel=1),
		"SL Sales Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Sales": dict(read=1, write=1, create=1, submit=1),
		"SL Sales Supervisor": dict(read=1, write=1, create=1, submit=1, cancel=1),
		"SL Sales Senior": dict(read=1, write=1, create=1, submit=1),
		"SL Caller": dict(read=1, write=1, create=1, submit=1),
		"SL Scouter": dict(read=1, write=1, create=1, submit=1),
		# Read-only: the Sales Order incentive tab and SL Incentive Record link
		# here, and Frappe checks read on the linked doc when validating the link.
		"SL Billing": dict(read=1),
	},
	"SL Incentive Record": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Sales Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Management": dict(read=1),
		"SL Billing": dict(read=1, write=1, submit=1),
		"SL Accounts Caller": dict(read=1),
		"Accounts Manager": dict(read=1, write=1, submit=1),
		"Accounts User": dict(read=1, write=1, submit=1),
		"SL Sales": dict(read=1),
		# each sees only the records naming them (notified of their share)
		"SL Scouter": dict(read=1),
		"SL Caller": dict(read=1),
		"SL Sales Senior": dict(read=1),
	},
	# Not one of the guide's four core doctypes, but Purchase Order needs at
	# least this to be usable at all — Section 8.2: Stores raises the PO,
	# Stores Manager (also SL Stores) approves it; SL Admin has full access.
	# Manufacturing works its job steps from the Tasks list and closes them
	# (closing one assigns the next — doc_events.task_assign_next_steps).
	"Task": {
		"SL Manufacturing": dict(read=1, write=1),
	},
	"Purchase Order": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Stores": dict(read=1, write=1, create=1, submit=1),
		# raises POs for the job's components; Stores/Admin approve and send them
		"SL Manufacturing": dict(read=1, write=1, create=1),
	},
	# GRN — had zero Custom DocPerm on any SL role before this (no workspace
	# shortcut either, see workspaces.py), so nobody could open it at all.
	"Purchase Receipt": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Stores": dict(read=1, write=1, create=1, submit=1),
		"SL Manufacturing": dict(read=1),
	},
	"Sales Order": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Management": dict(read=1, write=1),
		"SL Sales Supervisor": dict(read=1),
		"SL Collection Lead": dict(read=1),
		"SL Billing": dict(read=1, write=1, create=1, submit=1),
		# Same grant as SL Billing — SL Sales isn't in the guide at all; this
		# is Sagar Lifts' own call (confirmed 2026-09), not a guide transcription.
		"SL Sales": dict(read=1, write=1, create=1, submit=1),
		# Step 9: Sales Admin confirms the order
		"SL Sales Admin": dict(read=1, write=1, create=1, submit=1),
		"SL Manufacturing": dict(read=1, write=1, create=1, submit=1),
		"SL Stores": dict(read=1),
		# write=1 and submit=1 are required here even though the guide's own
		# grid prints Edit=No/Submit=No: SL Dispatch is the sole allowed role
		# on 2 workflow transitions (Mark Dispatched, Signed Challan
		# Received). Completing a transition on an already-submitted order
		# calls doc.save(), which Frappe treats as "update_after_submit" and
		# checks the Submit permission (not just Write) regardless of the
		# workflow's own "allow_edit"/transition "allowed" roles. Without
		# this, SL Dispatch can never move the order out of Active at all —
		# confirmed by live-testing the workflow end to end.
		"SL Dispatch": dict(read=1, write=1, submit=1),
		# Same reason as SL Dispatch: the workflow lets Service Manager edit in
		# the AMC state (guide 7.1), which on a submitted order needs write +
		# submit. The workflow keeps every other state read-only for them.
		"SL Service Manager": dict(read=1, write=1, submit=1),
	},
	# Every job gets its own BOM (doc_events.sales_order_create_job_bom);
	# Manufacturing (Rakesh) fills it in and submits it.
	"BOM": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Manufacturing": dict(read=1, write=1, create=1, submit=1, cancel=1, delete=1),
		"SL Stores": dict(read=1),
		"SL Dispatch": dict(read=1),
		"SL Management": dict(read=1),
	},
	# The challan is made from a Material Request picked by name.
	"Material Request": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Stores": dict(read=1),
		"SL Dispatch": dict(read=1),
		"SL Manufacturing": dict(read=1),
	},
	"Delivery Note": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		# Not in the guide's own grid (Section 5 flags this) — added Read-only
		# to match Management's read-only pattern everywhere else.
		"SL Management": dict(read=1),
		# write: Accounts sets the E-Way Bill Decision / number on challans
		"SL Billing": dict(read=1, write=1),
		"SL Sales": dict(read=1),
		"SL Manufacturing": dict(read=1),
		"SL Stores": dict(read=1, write=1, create=1),
		"SL Dispatch": dict(read=1, write=1, create=1, submit=1),
		"SL Service Manager": dict(read=1),
	},
	# India Compliance's log of every E-Way Bill; generating one from a challan
	# needs submit on the challan, printing one needs print here.
	"e-Waybill Log": {
		"SL Admin": dict(read=1, write=1, create=1),
		"SL Dispatch": dict(read=1, write=1, create=1),
		"SL Stores": dict(read=1),
		"SL Billing": dict(read=1),
	},
	"Sales Invoice": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Management": dict(read=1),
		"SL Billing": dict(read=1, write=1, create=1, submit=1),
		"SL Sales": dict(read=1, write=1, create=1, submit=1),
		"SL Collection Lead": dict(read=1),
		"SL Accounts Caller": dict(read=1),
		"SL Manufacturing": dict(read=1),
	},
	"Maintenance Visit": {
		"SL Admin": dict(read=1, write=1, create=1, delete=1, submit=1, cancel=1),
		"SL Management": dict(read=1),
		"SL Service Manager": dict(read=1, write=1, create=1, submit=1),
		"SL Technician": dict(read=1, write=1, create=1, submit=1, if_owner=1),
		"SL Billing": dict(read=1),
		"SL Sales": dict(read=1),
		"SL Manufacturing": dict(read=1),
		"SL Collection Lead": dict(read=1),
	},
}

PERMLEVEL_1_GRID = {
	"Sales Order": {
		"SL Admin": dict(read=1, write=1),
		"SL Management": dict(read=1, write=1),
	},
	# Admin Processing section (caller assignment, lead link, notes): Sales
	# Admin only — scouters and other roles never see it.
	"SL Scout Report": {
		"SL Admin": dict(read=1, write=1),
		"SL Sales Admin": dict(read=1, write=1),
	},
	# Incentive Eligibility section on Quotation Request: SL Admin only.
	"SL Quotation Request": {
		"SL Admin": dict(read=1, write=1),
	},
}

ALL_SL_ROLES = [
	"SL Admin",
	"SL Management",
	"SL Collection Lead",
	"SL Accounts Caller",
	"SL Billing",
	"SL Sales",
	"SL Scouter",
	"SL Caller",
	"SL Sales Supervisor",
	"SL Sales Senior",
	"SL Sales Admin",
	"SL Manufacturing",
	"SL Stores",
	"SL Dispatch",
	"SL Service Manager",
	"SL Technician",
]

# Baseline Read on Customer/Item for every SL role. Not in the guide's own
# grid, but required infrastructure, not a business-rule choice: ERPNext's
# own controllers (e.g. fetching party details) call
# frappe.has_permission("Customer", ...) while validating a new Sales
# Order/Delivery Note/Sales Invoice/Maintenance Visit — without this every
# non-admin role is blocked from creating any of those at all. Confirmed
# live: SL Stores creating a Delivery Note threw a bare PermissionError from
# erpnext/accounts/party.py, not from anything in this app's own grids.
# SL Collection Lead's "own developer accounts only" narrows this via a
# separate per-user User Permission on Customer (Phase 1) — that restricts
# rows, it doesn't need write here at all.
CUSTOMER_MAKERS = ["SL Sales Admin", "SL Billing", "SL Manufacturing"]

BASELINE_MASTER_GRID = {
	# Sales Admin turns the Lead into a Customer when making the Sales Order
	# Client 2026-11: Rakesh (Manufacturing) and Accounts/Vaishali (Billing) also
	# open new Customers when they book a Sales Order.
	"Customer": {role: dict(read=1) for role in ALL_SL_ROLES} | {role: dict(read=1, write=1, create=1) for role in CUSTOMER_MAKERS},
	# ...and ERPNext writes the Lead's contact and address onto that Customer
	"Contact": {role: dict(read=1, write=1, create=1) for role in CUSTOMER_MAKERS},
	"Address": {role: dict(read=1, write=1, create=1) for role in CUSTOMER_MAKERS},
	"Item": {role: dict(read=1) for role in ALL_SL_ROLES},
	# Also needed to create/save any selling document at all — ERPNext
	# resolves the customer's receivable account (party_account_currency)
	# during validate and throws PermissionError without Account read.
	"Account": {role: dict(read=1) for role in ALL_SL_ROLES},
	# Same class of gap on the buying side — Purchase Order/Purchase Invoice
	# resolve the supplier's payable account the same way.
	"Supplier": {role: dict(read=1) for role in ALL_SL_ROLES},
	# picked / fetched on Suppliers and Purchase Orders
	"Supplier Group": {role: dict(read=1) for role in ALL_SL_ROLES},
	# Needed by Sales Admin (and other SL roles) when making Quotations /
	# Sales Orders / Invoices: company defaults, price lists, tax templates,
	# cost centers, warehouses, and T&Cs.
	"Company": {role: dict(read=1) for role in ALL_SL_ROLES},
	"Currency": {role: dict(read=1) for role in ALL_SL_ROLES},
	"Cost Center": {role: dict(read=1) for role in ALL_SL_ROLES},
	"Price List": {role: dict(read=1) for role in ALL_SL_ROLES},
	"Item Price": {role: dict(read=1) for role in ALL_SL_ROLES},
	"Sales Taxes and Charges Template": {role: dict(read=1) for role in ALL_SL_ROLES},
	"Tax Category": {role: dict(read=1) for role in ALL_SL_ROLES},
	"Terms and Conditions": {role: dict(read=1) for role in ALL_SL_ROLES},
	"Warehouse": {role: dict(read=1) for role in ALL_SL_ROLES},
}

_PERM_FIELDS = ("read", "write", "create", "delete", "submit", "cancel", "if_owner")
# Anyone who can read a document can print, email and report on it; anyone who
# can cancel can amend.
_FOLLOWS = {"print": "read", "email": "read", "report": "read", "amend": "cancel"}


def _upsert(doctype, role, permlevel, values):
	setup_custom_perms(doctype)
	name = frappe.db.get_value(
		"Custom DocPerm", {"parent": doctype, "role": role, "permlevel": permlevel}
	)
	doc = frappe.get_doc("Custom DocPerm", name) if name else frappe.new_doc("Custom DocPerm")
	doc.parent = doctype
	doc.parenttype = "DocType"
	doc.parentfield = "permissions"
	doc.role = role
	doc.permlevel = permlevel
	for field in _PERM_FIELDS:
		doc.set(field, values.get(field, 0))
	for field, source in _FOLLOWS.items():
		doc.set(field, values.get(field, values.get(source, 0)))
	doc.save(ignore_permissions=True)


def setup_role_permissions():
	for doctype, roles in CORE_DOCTYPE_GRID.items():
		for role, values in roles.items():
			_upsert(doctype, role, 0, values)

	for doctype, roles in PERMLEVEL_1_GRID.items():
		for role, values in roles.items():
			_upsert(doctype, role, 1, values)

	for doctype, roles in BASELINE_MASTER_GRID.items():
		for role, values in roles.items():
			_upsert(doctype, role, 0, values)
