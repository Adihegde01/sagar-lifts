"""Runtime doc_events for Sagar Lifts (wired in hooks.py)."""

import re

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, to_timedelta, today
from frappe.utils.user import get_users_with_role

from sagar_lifts.sagar_lifts.amc_calendar import get_pm_month, get_quarter, get_quarter_end


def _depends_on_holds(doc, expression):
	"""Evaluate a form depends-on expression server-side: a bare fieldname, or
	eval:<JS> limited to the ==, !=, &&, ||, ! forms used in this app's setup."""
	if not expression.startswith("eval:"):
		return bool(doc.get(expression))
	js = expression[len("eval:") :]
	py = re.sub(r"!(?!=)", " not ", js.replace("&&", " and ").replace("||", " or "))
	return bool(frappe.safe_eval(py, None, {"doc": doc}))


def validate_conditional_mandatory(doc, method=None):
	# Frappe enforces mandatory_depends_on only in the desk form; this makes the
	# same rules hold for API/portal saves too. Checks are skipped — Frappe
	# never treats an unticked box as missing.
	missing = [
		df.label
		for df in doc.meta.fields
		if df.mandatory_depends_on
		and not df.reqd
		and df.fieldtype != "Check"
		and doc.get(df.fieldname) in (None, "", [])
		and _depends_on_holds(doc, df.mandatory_depends_on)
	]
	if missing:
		frappe.throw(_("Value missing for: {0}").format(", ".join(_(label) for label in missing)), frappe.MandatoryError)


def sales_order_set_job_number(doc, method=None):
	# Default Job Number to the Sales Order's own name but leave it editable —
	# only fill when blank. autoname has already run by validate. A new order's
	# form already shows the expected next number (next_job_number); if someone
	# else saved an order first, that guess is stale, so a new order always
	# takes its real name unless the number was typed in by hand.
	if not doc.name:
		return
	# An amended order keeps its job's number.
	auto = doc.is_new() and not doc.amended_from and (doc.job_number or "").startswith(_series_prefix(doc.naming_series))
	if not doc.job_number or auto:
		doc.job_number = doc.name


def _series_prefix(series):
	# "SAL-ORD-.YYYY.-" -> "SAL-ORD-"
	return (series or "").split(".")[0] or "\0"


@frappe.whitelist()
def next_job_number(naming_series: str) -> str:
	"""The Job Number the next Sales Order in this series will get, without using it up."""
	from frappe.model.naming import NamingSeries, parse_naming_series

	frappe.has_permission("Sales Order", "create", throw=True)

	def peek(prefix, digits):
		current = frappe.db.sql("select current from tabSeries where name = %s", prefix)
		return str(cint(current[0][0] if current else 0) + 1).zfill(digits)

	return parse_naming_series(NamingSeries(naming_series).series, number_generator=peek)


def _set_rate_gst(doc, rate_field, gst_field, total_field, tax_rate):
	rate = flt(doc.get(rate_field))
	if rate > 0:
		gst = flt(rate * tax_rate / 100.0, 2)
		doc.set(gst_field, gst)
		doc.set(total_field, flt(rate + gst, 2))
	else:
		doc.set(gst_field, 0)
		doc.set(total_field, 0)


def sales_order_validate_contract_value(doc, method=None):
	if (
		method == "before_update_after_submit"
		and doc.has_value_changed("contract_value")
		and not {"SL Admin", "System Manager"} & set(frappe.get_roles())
	):
		frappe.throw(_("Only SL Admin can change Contract Value after submission."))
	tax_rate = sum(flt(t.rate) for t in (doc.get("taxes") or []) if flt(t.rate)) or 18.0
	_set_rate_gst(doc, "jumping_rate", "jumping_rate_gst_amount", "jumping_rate_with_gst", tax_rate)
	_set_rate_gst(doc, "monthly_amc_rate", "monthly_amc_gst_amount", "monthly_amc_with_gst", tax_rate)

	if not flt(doc.get("contract_value")) and flt(doc.get("grand_total")):
		doc.contract_value = doc.grand_total
	if not flt(doc.get("contract_value")):
		doc.contract_gst_amount = 0
		doc.contract_total_with_tax = 0
		doc.contract_value_in_words = ""
		return

	doc.contract_gst_amount = flt(flt(doc.contract_value) * tax_rate / 100.0, 2)
	doc.contract_total_with_tax = flt(
		flt(doc.contract_value)
		+ flt(doc.contract_gst_amount)
		+ flt(doc.get("jumping_rate_with_gst"))
		+ flt(doc.get("monthly_amc_with_gst")),
		2,
	)
	if not doc.get("items"):
		doc.net_total = flt(doc.contract_value)
		doc.total_taxes_and_charges = flt(doc.contract_gst_amount)
		doc.grand_total = flt(doc.contract_total_with_tax)
		doc.rounded_total = round(flt(doc.contract_total_with_tax))
	doc.contract_value_in_words = frappe.utils.money_in_words(doc.contract_total_with_tax, doc.currency or "INR")


@frappe.whitelist()
def get_amount_in_words(amount, currency="INR"):
	return frappe.utils.money_in_words(flt(amount), currency or "INR") if flt(amount) > 0 else ""


def sales_order_set_collection_lead(doc, method=None):
	# fetch_from (customer.collection_lead) handles this in the Desk UI, but
	# that's client-side only — this covers script/API-created orders too.
	if doc.customer and not doc.collection_lead:
		doc.collection_lead = frappe.db.get_value("Customer", doc.customer, "collection_lead")


def sales_order_validate_same_collection_lead(doc, method=None):
	# "All lifts under particular developer should be assigned to same CL"
	# (No-Code Guide 2.1 MUST). Customer.collection_lead is the single source
	# of truth (set once the first order under that developer establishes
	# it) — a later order can't silently assign a different CL.
	if not doc.customer or not doc.collection_lead:
		return
	customer_cl = frappe.db.get_value("Customer", doc.customer, "collection_lead")
	if not customer_cl:
		frappe.db.set_value("Customer", doc.customer, "collection_lead", doc.collection_lead)
	elif customer_cl != doc.collection_lead:
		frappe.throw(
			_(
				"Collection Lead for {0} is already {1} — every order under one developer must share "
				"the same Collection Lead."
			).format(frappe.bold(doc.customer), frappe.bold(customer_cl))
		)


def sales_order_validate_milestone_total(doc, method=None):
	# "Payment milestones must add up to 100%. System validates total before
	# saving." (No-Code Guide 2.1 MUST). Auto-calculates Milestone % Total
	# either way, but only blocks save once the order actually carries a
	# contract value to bill against.
	from sagar_lifts.sagar_lifts.setup.sales_order import MILESTONE_COUNT

	base_total = flt(doc.get("contract_value") or doc.get("contract_total_with_tax") or doc.get("grand_total"))
	total = 0
	for i in range(1, MILESTONE_COUNT + 1):
		percent = flt(doc.get(f"milestone_{i}_percent"))
		doc.set(f"milestone_{i}_amount", base_total * percent / 100)
		total += percent
	doc.milestone_percent_total = total
	if total and abs(total - 100) > 0.01:
		frappe.throw(_("Payment milestones must add up to 100% — currently {0}%").format(total))


def sales_order_set_dispatch_cleared(doc, method=None):
	# Same rule the Deployment workflow's Active -> Dispatched transition uses.
	doc.dispatch_cleared = 1 if (doc.advance_received or doc.dispatch_override_approved) else 0
	if doc.dispatch_override_approved and not doc.dispatch_override_by:
		doc.dispatch_override_by = frappe.session.user
		doc.dispatch_override_date = today()


def sales_order_stamp_deployment_status(doc, method=None):
	if doc.has_value_changed("deployment_status"):
		doc.status_last_updated = today()
		doc.status_updated_by = frappe.session.user


def sales_order_set_total_outstanding(doc, method=None):
	doc.total_outstanding = flt(doc.total_billed_to_date) - flt(doc.total_received_to_date)


def sales_order_propagate_outstanding_flag(doc, method=None):
	# "If a breakdown billing PI for any site is overdue: a flag is raised on
	# that specific site AND on all other active sites of the same developer.
	# This is not just for breakdown billing, it should be done for all
	# outstanding bills." (No-Code Guide 6.4/5.4) — fires whenever
	# Outstanding Flag turns on for this order, whoever/whatever set it
	# (this scheduled job, another job, or a person ticking it by hand).
	before = getattr(doc, "_doc_before_save", None)
	was_flagged = before.get("outstanding_flag") if before else 0
	if doc.outstanding_flag and not was_flagged:
		doc.outstanding_flag_date = doc.outstanding_flag_date or today()
	if doc.outstanding_flag and not was_flagged and doc.customer:
		siblings = frappe.get_all(
			"Sales Order",
			filters={
				"customer": doc.customer,
				"name": ["!=", doc.name],
				"docstatus": 1,
				"deployment_status": ["not in", ("Dismantled", "")],
				"outstanding_flag": 0,
			},
			pluck="name",
		)
		for name in siblings:
			frappe.db.set_value("Sales Order", name, {"outstanding_flag": 1, "outstanding_flag_date": today()})


# One Task per step of the job, in lifecycle order, with the role that does it
# (deployment workflow + Sales Module guide Section 10) and the step it waits
# for. All tasks are created when the order is confirmed, but a task is only
# assigned (and its people notified) once the step before it is completed —
# client 2026-11: notifications by stage, not all at once. A task is assigned
# to every active user holding that role; "collection_lead" means the order's
# own Collection Lead. Design to Ready for Dispatch are the production stages
# (No-Code Guide Section 3.1).
PROJECT_TASKS = [
	("Raise Advance PI", "SL Billing", None),
	("Create Incentive Record", "SL Sales Admin", None),
	("Design & BOM", "SL Manufacturing", None),
	("Procure components (Purchase Orders)", "SL Stores", "Design & BOM"),
	("Frame Fabrication", "SL Manufacturing", "Procure components (Purchase Orders)"),
	("Cage Assembly", "SL Manufacturing", "Frame Fabrication"),
	("Electrical", "SL Manufacturing", "Cage Assembly"),
	("Testing", "SL Manufacturing", "Electrical"),
	("QC Check", "SL Manufacturing", "Testing"),
	("Ready for Dispatch", "SL Manufacturing", "QC Check"),
	("Dispatch: challan, vehicle and E-Way Bill", "SL Dispatch", "Ready for Dispatch"),
	("Raise On Delivery PI", "SL Billing", "Dispatch: challan, vehicle and E-Way Bill"),
	("Collect signed challan from site", "SL Dispatch", "Dispatch: challan, vehicle and E-Way Bill"),
	("Installation and erection", "SL Manufacturing", "Dispatch: challan, vehicle and E-Way Bill"),
	("Handover checklist and handover", "SL Manufacturing", "Installation and erection"),
	("Raise Handover PI", "SL Billing", "Handover checklist and handover"),
	("Create Maintenance Schedule (PM visits)", "SL Service Manager", "Handover checklist and handover"),
	("Payment follow-up with developer", "collection_lead", "Raise Advance PI"),
]
TASK_DONE = ("Completed", "Cancelled")



def task_assignees(order, role):
	if role == "collection_lead":
		return [order.collection_lead] if order.get("collection_lead") else []
	from frappe.utils.user import get_users_with_role

	return sorted(u for u in get_users_with_role(role) if u != "Administrator")


# Production steps — only New Install (Construction) orders are built (Lock-In
# row 2: Re-erection / Permanent get no production order).
PRODUCTION_TASKS = {
	"Design & BOM", "Procure components (Purchase Orders)", "Frame Fabrication", "Cage Assembly",
	"Electrical", "Testing", "QC Check", "Ready for Dispatch",
}


# Lift types are the Quotation's names now ("Construction Lift", ...); the older
# order names ("Construction", "Permanent", "Re-erection") stay for old orders.
PRODUCTION_LIFT_TYPES = ("Construction", "Construction Lift")  # built in-house (New Install)
PERMANENT_LIFT_TYPES = (
	"Permanent", "Passenger Lift", "Fire Evacuation Lift", "Home Lift", "Goods Lift", "Car Lift", "Dumb Waiter Lift",
)


def project_task_plan(order):
	"""PROJECT_TASKS for this order; a step whose predecessor is skipped starts at once."""
	if order.lift_type in PRODUCTION_LIFT_TYPES:
		return PROJECT_TASKS
	return [(s, r, None if a in PRODUCTION_TASKS else a) for s, r, a in PROJECT_TASKS if s not in PRODUCTION_TASKS]


def create_project_tasks(order, project):
	for subject, role, after in project_task_plan(order):
		task = frappe.get_doc(
			{"doctype": "Task", "project": project, "subject": subject, "status": "Open",
			 "description": f"{order.job_name or order.name}: {subject}"}
		).insert(ignore_permissions=True)
		if not after:
			assign_task(order, task, role)


def assign_task(order, task, role):
	from frappe.desk.form.assign_to import _add as assign
	from frappe.share import add_docshare

	users = task_assignees(order, role)
	for user in users:
		# Assigning shares the Task with anyone who can't already see it, and
		# Frappe checks the *logged-in* user's share right for that — which
		# Sales Admin/Billing/Manufacturing don't have on Task, so confirming
		# an order failed for everyone but Administrator. Share it here with
		# the share check skipped; write so the assignee can close the task.
		if not frappe.has_permission("Task", doc=task, user=user):
			add_docshare("Task", task.name, user=user, read=1, write=1, flags={"ignore_share_permission": True})
	if users:
		assign(
			{"assign_to": users, "doctype": "Task", "name": task.name,
			 "description": task.description or f"{order.job_name or order.name}: {task.subject}"},
			ignore_permissions=True,
		)


def task_assign_next_steps(doc, method=None):
	# A job step was closed: hand the steps waiting on it to their people.
	if not doc.project or doc.status not in TASK_DONE or not doc.has_value_changed("status"):
		return
	sales_order = frappe.db.get_value("Project", doc.project, "sales_order")
	if not sales_order:
		return
	order = frappe.get_doc("Sales Order", sales_order)
	for subject, role, after in project_task_plan(order):
		if after != doc.subject:
			continue
		for name in frappe.get_all(
			"Task", {"project": doc.project, "subject": subject, "status": ("not in", TASK_DONE)}, pluck="name"
		):
			task = frappe.get_doc("Task", name)
			if not task.get("_assign") or task._assign == "[]":
				assign_task(order, task, role)


def sales_order_create_project(doc, method=None):
	# Auto-create a Project + one Task per production stage (No-Code Guide
	# Section 3.1) when the order is confirmed. Every order gets one — only
	# New Install gets an actual production order in the guide's own text,
	# but a Project to track the deployment end to end is useful regardless
	# of lift type. Only ever creates one, even across amendments.
	if doc.project:
		return

	project = frappe.get_doc(
		{
			"doctype": "Project",
			# Project.project_name has a native unique constraint — job_name
			# alone isn't guaranteed unique (two orders can share a name), so
			# fold in the Sales Order's own name to guarantee it. Confirmed
			# live: without this, a second order with a matching job_name
			# crashes on submit with an uncaught UniqueValidationError.
			"project_name": f"{doc.job_name} ({doc.name})" if doc.job_name else doc.name,
			"customer": doc.customer,
			"sales_order": doc.name,
			"company": doc.company,
			"expected_start_date": frappe.utils.today(),
		}
	)
	project.insert(ignore_permissions=True)

	create_project_tasks(doc, project.name)

	frappe.db.set_value("Sales Order", doc.name, "project", project.name)


BOM_LIFT_TYPES = PRODUCTION_LIFT_TYPES + PERMANENT_LIFT_TYPES


def sales_order_create_bom_skeleton(doc, method=None):
	# Every lift that gets built has its own BOM, linked to its job (client
	# 2026-11) — two orders for the same model can need different parts. It
	# starts as a Draft copy of the model's default BOM when there is one, so
	# Manufacturing edits it for this job and submits it.
	if doc.lift_type not in BOM_LIFT_TYPES or not doc.lift_model:
		return
	if frappe.db.exists("BOM", {"job_id": doc.name, "docstatus": ("<", 2)}):
		return

	template = frappe.db.get_value("BOM", {"item": doc.lift_model, "is_default": 1, "docstatus": 1})
	if template:
		bom = frappe.copy_doc(frappe.get_doc("BOM", template))
		bom.docstatus = 0
	else:
		bom = frappe.get_doc({"doctype": "BOM", "item": doc.lift_model, "quantity": 1, "company": doc.company})
	bom.update({"is_default": 0, "is_active": 1, "job_id": doc.name,
	            "project": frappe.db.get_value("Sales Order", doc.name, "project")})
	if template:
		bom.insert(ignore_permissions=True)
	else:
		# Two independent checks both reject an empty items table: the generic
		# framework mandatory-table check (_validate_mandatory, runs regardless
		# of the controller), and BOM's own controller validate() which
		# hard-throws "Raw Materials cannot be blank." Both need bypassing to
		# save a truly-empty shell; this BOM is not production-usable until
		# someone adds items and submits it themselves.
		bom.flags.ignore_validate = True
		bom.insert(ignore_permissions=True, ignore_mandatory=True)
	frappe.db.set_value("Sales Order", doc.name, "job_bom", bom.name)


@frappe.whitelist()
def create_bom_for_sales_order(sales_order):
	"""Create (or return existing) Draft Job BOM for a Sales Order from SL Manufacturing."""
	frappe.has_permission("BOM", "create", throw=True)
	doc = frappe.get_doc("Sales Order", sales_order)

	existing = frappe.db.get_value("BOM", {"job_id": doc.name, "docstatus": ("<", 2)}, "name")
	if existing:
		if not doc.job_bom:
			frappe.db.set_value("Sales Order", doc.name, "job_bom", existing)
		return existing

	if not doc.lift_model:
		return None

	template = frappe.db.get_value("BOM", {"item": doc.lift_model, "is_default": 1, "docstatus": 1})
	if template:
		bom = frappe.copy_doc(frappe.get_doc("BOM", template))
		bom.docstatus = 0
	else:
		bom = frappe.get_doc({"doctype": "BOM", "item": doc.lift_model, "quantity": 1, "company": doc.company})
	bom.update({
		"is_default": 0,
		"is_active": 1,
		"job_id": doc.name,
		"project": doc.project,
	})
	if template:
		bom.insert(ignore_permissions=True)
	else:
		bom.flags.ignore_validate = True
		bom.insert(ignore_permissions=True, ignore_mandatory=True)
	frappe.db.set_value("Sales Order", doc.name, "job_bom", bom.name)
	return bom.name


def sales_order_set_amc_start_date(doc, method=None):
	# "Free period starts" at handover: AMC Start Date = Handover Date +
	# Free Maintenance Months. Only fill when blank, and only once Handover
	# Date is actually known — stays editable/overridable either way.
	if doc.handover_date and not doc.amc_start_date:
		doc.amc_start_date = frappe.utils.add_months(doc.handover_date, cint(doc.free_maintenance_months))


DEFAULT_SERVICE_PERSON = "Default Technician"  # created by setup_maintenance_visit_customization


def maintenance_visit_add_purpose(doc, method=None):
	# ERPNext refuses a visit with an empty Purposes table, and the Technician
	# Portal (or any API caller) never sends one — derive the row from the
	# visit itself. before_validate, so it lands before ERPNext's own check.
	if doc.get("purposes"):
		return
	doc.append(
		"purposes",
		{
			"item_code": frappe.db.get_value("Sales Order", doc.job_id, "lift_model") if doc.job_id else None,
			"service_person": DEFAULT_SERVICE_PERSON,
			# Work Done Details is itself mandatory; "-" only keeps ERPNext's
			# row check from masking that clearer error.
			"work_done": doc.work_done_details or "-",
		},
	)


def maintenance_visit_set_quarter(doc, method=None):
	# Quarter/PM Month default from the visit date (Indian FY: Apr-Mar) but stay editable.
	if not doc.mntc_date:
		return
	if not doc.quarter:
		doc.quarter = get_quarter(doc.mntc_date)
	if not doc.pm_month:
		doc.pm_month = get_pm_month(doc.mntc_date)


def maintenance_visit_set_total_hours(doc, method=None):
	if not (doc.mntc_time and doc.visit_time_out):
		doc.total_hours_on_site = 0
		return
	seconds = (to_timedelta(doc.visit_time_out) - to_timedelta(doc.mntc_time)).total_seconds()
	if seconds < 0:  # visit ran past midnight
		seconds += 24 * 3600
	doc.total_hours_on_site = round(seconds / 3600, 2)


def maintenance_visit_set_schedule_variance(doc, method=None):
	doc.variance_from_schedule_days = (
		frappe.utils.date_diff(doc.mntc_date, doc.scheduled_visit_date)
		if doc.mntc_date and doc.scheduled_visit_date
		else 0
	)


def maintenance_visit_set_signature_received(doc, method=None):
	doc.customer_signature_received = 1 if doc.customer_signature else 0


def maintenance_visit_set_breakdown_times(doc, method=None):
	def at(date, time):
		return frappe.utils.get_datetime(f"{date} {time}") if date and time else None

	reported = at(doc.breakdown_reported_date, doc.breakdown_reported_time)
	reached = at(doc.technician_reached_date, doc.technician_reached_time)
	resolved = at(doc.breakdown_resolved_date, doc.breakdown_resolved_time)
	hours = lambda end: round((end - reported).total_seconds() / 3600, 2) if reported and end else 0
	doc.response_time_hours = hours(reached)
	doc.resolution_time_hours = hours(resolved)


def maintenance_visit_validate_date(doc, method=None):
	# "Cannot be a future date" (No-Code Guide 9.2).
	if doc.mntc_date and getdate(doc.mntc_date) > getdate():
		frappe.throw(_("Visit Date cannot be in the future"))


def maintenance_visit_validate_technician(doc, method=None):
	# "Must select from registered technician list" (No-Code Guide 9.2) — the
	# Link field alone doesn't restrict to technicians, so enforce it here.
	if doc.senior_technician and "SL Technician" not in frappe.get_roles(doc.senior_technician):
		frappe.throw(
			_("{0} is not a registered technician (missing the SL Technician role)").format(
				frappe.bold(doc.senior_technician)
			)
		)


def purchase_invoice_set_difference_amount(doc, method=None):
	doc.difference_amount = flt(doc.bill_amount_as_per_contractor) - flt(doc.bill_amount_agreed)


def _submitted_labour_bills(job_id, exclude=None):
	filters = {"bill_type": "Contractor", "job_id": job_id, "docstatus": 1}
	if exclude:
		filters["name"] = ["!=", exclude]
	return sum(flt(v) for v in frappe.get_all("Purchase Invoice", filters=filters, pluck="grand_total"))


def purchase_invoice_set_labour_bill_tracking(doc, method=None):
	if doc.bill_type != "Contractor" or not doc.job_id:
		doc.labour_bill_percent = doc.cumulative_labour_bills_percent = 0
		doc.labour_bill_within_limit = 1
		return
	contract_value = flt(frappe.db.get_value("Sales Order", doc.job_id, "grand_total"))
	others = _submitted_labour_bills(doc.job_id, exclude=doc.name)
	percent = lambda amount: round(amount / contract_value * 100, 2) if contract_value else 0
	doc.labour_bill_percent = percent(flt(doc.grand_total))
	doc.cumulative_labour_bills_percent = percent(others + flt(doc.grand_total))
	doc.labour_bill_within_limit = 1 if doc.cumulative_labour_bills_percent <= 100 else 0


def purchase_invoice_update_order_labour_bills(doc, method=None):
	# Keep the Sales Order's running total in step on submit / cancel.
	if doc.bill_type != "Contractor" or not doc.job_id:
		return
	total = _submitted_labour_bills(doc.job_id)
	contract_value = flt(frappe.db.get_value("Sales Order", doc.job_id, "grand_total"))
	frappe.db.set_value(
		"Sales Order",
		doc.job_id,
		{
			"contractor_labour_bills_amount": total,
			"contractor_labour_bills_percent": round(total / contract_value * 100, 2) if contract_value else 0,
		},
	)


def sales_invoice_set_naming_series(doc, method=None):
	# Invoice Type decides the series — a PI can never pick up an SL number.
	if doc.is_return:
		return
	doc.naming_series = "SL/.####./.SL_FY." if doc.pi_type == "Tax Invoice" else "PI/.####./.SL_FY."


def sales_invoice_set_collection_defaults(doc, method=None):
	if not doc.accounts_caller:
		callers = get_users_with_role("SL Accounts Caller")
		if len(callers) == 1:
			doc.accounts_caller = callers[0]
	if doc.escalated_to_management and not doc.escalation_date:
		doc.escalation_date = today()


def sales_invoice_fill_milestone(doc, method=None):
	# Milestone Name / % default from the Sales Order's Payment Milestones tab.
	if doc.billing_trigger_type != "Milestone" or not (doc.job_id and doc.milestone_number):
		return
	n = doc.milestone_number
	name, percent, contract_value = frappe.db.get_value(
		"Sales Order", doc.job_id, [f"milestone_{n}_name", f"milestone_{n}_percent", "contract_value"]
	)
	doc.milestone_name = doc.milestone_name or name
	doc.milestone_percent = doc.milestone_percent or percent
	# Line amount = Contract Value x milestone %; only fills a blank rate, never overrides one typed in.
	amount = flt(contract_value) * flt(doc.milestone_percent) / 100
	if amount and len(doc.items) == 1 and not flt(doc.items[0].rate):
		row = doc.items[0]
		row.qty = row.qty or 1
		row.rate = row.price_list_rate = flt(amount / row.qty, row.precision("rate"))
		doc.run_method("calculate_taxes_and_totals")


def sales_invoice_warn_previous_pi_unpaid(doc, method=None):
	if doc.job_id and frappe.db.exists(
		"Sales Invoice",
		{"job_id": doc.job_id, "status": "Unpaid", "docstatus": 1, "name": ["!=", doc.name]},
	):
		frappe.msgprint(
			_("A previous invoice for {0} is still unpaid.").format(doc.job_id),
			title=_("Previous PI Unpaid"),
			indicator="orange",
		)


def sales_invoice_set_amc_period(doc, method=None):
	if doc.billing_trigger_type != "AMC Quarterly" or not doc.amc_period_from:
		doc.amc_months_billed = 0
		return
	doc.amc_quarter = get_quarter(doc.amc_period_from)
	doc.amc_period_to = doc.amc_period_to or get_quarter_end(doc.amc_period_from)
	start, end = getdate(doc.amc_period_from), getdate(doc.amc_period_to)
	doc.amc_months_billed = max((end.year - start.year) * 12 + end.month - start.month + 1, 0)


def sales_invoice_validate_pi_to_ti(doc, method=None):
	if doc.pi_type != "Tax Invoice":
		return
	if doc.ti_raised_against_full_pi and doc.part_payment_ti:
		frappe.throw(_("A Tax Invoice is either against the full PI or a part payment — not both"))
	if doc.original_pi_number and not doc.pi_date:
		doc.pi_date = frappe.db.get_value(
			"Sales Invoice", {"name": doc.original_pi_number, "pi_type": "Proforma Invoice"}, "posting_date"
		)


def get_outstanding_escalation(due_date, outstanding_amount):
	"""(days past due, escalation level) — mirrors the overdue notification ladder."""
	days = max(frappe.utils.date_diff(today(), due_date), 0) if due_date and flt(outstanding_amount) > 0 else 0
	if days >= 90:
		return days, "Level 4 — Bad Debt"
	if days >= 15:
		return days, "Level 3 — Management"
	if days >= 7:
		return days, "Level 2 — Billing"
	if days >= 1:
		return days, "Level 1 — CL"
	return days, "None"


def sales_invoice_set_outstanding_tracking(doc, method=None):
	if doc.customer:
		amounts = frappe.get_all(
			"Sales Invoice",
			filters={"customer": doc.customer, "docstatus": 1, "outstanding_amount": [">", 0], "name": ["!=", doc.name]},
			pluck="outstanding_amount",
		)
		doc.previous_outstanding_amount = sum(flt(a) for a in amounts)
		doc.previous_pi_outstanding = 1 if amounts else 0
	if doc.outstanding_warning_acknowledged and not doc.outstanding_warning_acknowledged_by:
		doc.outstanding_warning_acknowledged_by = frappe.session.user
	doc.days_outstanding, doc.escalation_level = get_outstanding_escalation(doc.due_date, doc.outstanding_amount)


def sales_invoice_require_outstanding_acknowledgement(doc, method=None):
	if doc.previous_pi_outstanding and not doc.outstanding_warning_acknowledged:
		frappe.throw(
			_("This developer has {0} outstanding on earlier invoices — tick Outstanding Warning Acknowledged to submit").format(
				frappe.format_value(doc.previous_outstanding_amount, {"fieldtype": "Currency"})
			)
		)


def purchase_order_stamp_approval(doc, method=None):
	if doc.po_approval_status == "Approved" and not doc.po_approved_by:
		doc.po_approved_by = frappe.session.user
		doc.po_approval_date = today()


def purchase_order_set_job_id(doc, method=None):
	# PO made from a job's purchase request carries that job.
	if doc.get("job_id"):
		return
	for mr in {row.material_request for row in doc.get("items") or [] if row.get("material_request")}:
		if job_id := frappe.db.get_value("Material Request", mr, "job_id"):
			doc.job_id = job_id
			doc.job_name = frappe.db.get_value("Sales Order", job_id, "job_name")
			return


def purchase_receipt_set_job_id(doc, method=None):
	if doc.job_id:
		return
	for po in {row.purchase_order for row in doc.get("items") or [] if row.purchase_order}:
		if job_id := frappe.db.get_value("Purchase Order", po, "job_id"):
			doc.job_id = job_id
			return


def purchase_invoice_set_manufacturing_approval(doc, method=None):
	# Stamp who/when approved a contractor bill the first time it's ticked.
	is_contractor_bill = doc.bill_type == "Contractor"
	if is_contractor_bill and doc.sent_to_manufacturing and not doc.sent_to_manufacturing_date:
		doc.sent_to_manufacturing_date = today()
	if doc.approved_by_manufacturing and doc.manufacturing_rejected:
		frappe.throw(_("A bill can't be both approved and rejected by Manufacturing"))
	if is_contractor_bill and doc.approved_by_manufacturing and not doc.manufacturing_approval_by:
		doc.manufacturing_approval_by = frappe.session.user
		doc.manufacturing_approval_date = today()


def quotation_mark_request_generated(doc, method=None):
	# Sales guide 7.3 last step: SL Quotation Request -> Quotation Generated = Yes, Quotation Number.
	if not doc.get("quotation_request"):
		return
	frappe.db.set_value("SL Quotation Request", doc.quotation_request, {
		"quotation_generated": 1,
		"quotation_reference": doc.name,
		"quotation_date": doc.transaction_date,
		"quotation_valid_till": doc.valid_till,
	})
	if doc.quotation_to == "Lead" and doc.party_name:
		frappe.db.set_value("Lead", doc.party_name, "quotation_number", doc.name)


def _is_meeting_approver():
	return frappe.session.user == "Administrator" or frappe.utils.has_common(
		frappe.get_roles(),
		["System Manager", "SL Admin", "SL Management", "SL Sales Admin", "SL Sales Supervisor"],
	)


def quotation_ensure_taxes_and_caller(doc, method=None):
	"""Ensure Quotation calculates taxes (defaulting Output GST In-state - SL if unset)
	and inherits assigned_caller from its SL Quotation Request or Lead."""
	if doc.status == "Expired":
		doc.status = "Open"
	if not doc.get("taxes_and_charges") and not doc.get("taxes"):
		default_template = frappe.db.get_value(
			"Sales Taxes and Charges Template",
			{"company": doc.company, "is_default": 1, "disabled": 0},
			"name",
		) or (
			"Output GST In-state - SL"
			if frappe.db.exists("Sales Taxes and Charges Template", "Output GST In-state - SL")
			else None
		)
		if default_template:
			doc.taxes_and_charges = default_template

	if doc.get("taxes_and_charges") and not doc.get("taxes"):
		doc.set_taxes()

	if doc.get("items"):
		doc.run_method("calculate_taxes_and_totals")

	if not doc.get("assigned_caller"):
		caller = None
		if doc.get("quotation_request"):
			qr_lead = frappe.db.get_value("SL Quotation Request", doc.quotation_request, "lead_reference")
			if qr_lead:
				caller = frappe.db.get_value("Lead", qr_lead, "assigned_caller")
		if not caller and doc.quotation_to == "Lead" and doc.party_name:
			caller = frappe.db.get_value("Lead", doc.party_name, "assigned_caller")
		if caller:
			doc.assigned_caller = caller

	if not doc.get("site_name"):
		site_name = None
		if doc.get("quotation_request"):
			site_name = frappe.db.get_value("SL Quotation Request", doc.quotation_request, "site_name")
		if not site_name and doc.quotation_to == "Lead" and doc.party_name:
			site_name = frappe.db.get_value("Lead", doc.party_name, "site_name")
		if site_name:
			doc.site_name = site_name

	if doc.quotation_to == "Lead" and doc.party_name:
		ld = frappe.db.get_value(
			"Lead",
			doc.party_name,
			["follow_up_count", "caller_remarks"],
			as_dict=True,
		)
		if ld:
			if not doc.get("number_of_follow_up_calls_done") and ld.follow_up_count:
				doc.number_of_follow_up_calls_done = ld.follow_up_count
			if not doc.get("previous_interactions_summary") and ld.caller_remarks:
				doc.previous_interactions_summary = ld.caller_remarks


from erpnext.crm.doctype.lead.lead import Lead as ERPNextLead


class SLLead(ERPNextLead):
	def before_insert(self):
		lead_before_validate(self)
		return super().before_insert()


def lead_before_validate(doc, method=None):
	"""Allow saving Lead without first_name or company_name by falling back to SL Lead fields."""
	if not doc.get("lead_name") and not doc.get("first_name") and not doc.get("company_name") and not doc.get("email_id"):
		doc.lead_name = (
			doc.get("customer_name")
			or doc.get("developer_name")
			or doc.get("site_name")
			or "Lead"
		)


def lead_log_call_comment(doc, method=None):
	"""Append a Comment to the Lead timeline when caller_remarks or assigned_caller changes."""
	if (
		doc.get("assigned_senior")
		and (doc.has_value_changed("assigned_senior") or doc.has_value_changed("senior_meeting_required"))
		and not doc.flags.get("sl_approving_meeting")
	):
		user_name = frappe.utils.get_fullname(frappe.session.user)
		senior_name = frappe.utils.get_fullname(doc.assigned_senior)
		m_date = doc.get("senior_meeting_date") or doc.get("meeting_date")
		date_txt = f" for {frappe.utils.formatdate(m_date)}" if m_date else ""
		doc.db_set(
			{"senior_meeting_required": 1, "meeting_approval_status": "Pending Approval", "meeting_scheduled": 0},
			update_modified=False,
		)
		doc.senior_meeting_required = 1
		doc.meeting_approval_status = "Pending Approval"
		doc.meeting_scheduled = 0
		frappe.flags.sl_skip_comment_notify = True
		try:
			doc.add_comment(
				"Comment",
				f"<b>Meeting Requested</b>{date_txt} (Suggested Senior: {frappe.utils.escape_html(senior_name)}) "
				f"by {frappe.utils.escape_html(user_name)}",
			)
		finally:
			frappe.flags.sl_skip_comment_notify = False
		label = doc.get("lead_name") or doc.get("developer_name") or doc.name
		recipients = _meeting_approvers_for_user(doc.assigned_senior)
		_send_system_and_email_notification(
			recipients,
			f"Meeting Approval Requested: Lead {label}",
			f"<p><b>{frappe.utils.escape_html(user_name)}</b> requested a meeting on Lead "
			f"<b>{frappe.utils.escape_html(label)}</b> ({doc.name}) with "
			f"<b>{frappe.utils.escape_html(senior_name)}</b>{date_txt}.</p>",
			"Lead",
			doc.name,
		)
	elif doc.get("meeting_scheduled") and doc.get("assigned_senior") and doc.get("meeting_approval_status") == "Approved" and (
		doc.has_value_changed("assigned_senior")
		or doc.has_value_changed("meeting_scheduled")
		or doc.has_value_changed("meeting_date")
		or doc.has_value_changed("senior_meeting_date")
		or doc.flags.get("sl_approving_meeting")
	):
		_notify_lead_meeting(doc)
	if doc.has_value_changed("assigned_caller") and not doc.flags.get("skip_caller_comment"):
		old_doc = doc.get_doc_before_save()
		old_caller = old_doc.get("assigned_caller") if old_doc else None
		new_caller = doc.get("assigned_caller")
		if new_caller and old_caller and new_caller != old_caller:
			doc.add_comment(
				"Comment",
				f"<b>Assigned Caller changed</b> from {frappe.utils.escape_html(frappe.utils.get_fullname(old_caller))} "
				f"to {frappe.utils.escape_html(frappe.utils.get_fullname(new_caller))}",
			)
		elif new_caller and not old_caller:
			doc.add_comment(
				"Comment",
				f"<b>Assigned Caller set</b> to {frappe.utils.escape_html(frappe.utils.get_fullname(new_caller))}",
			)
		if new_caller and doc.get("scout_report_reference"):
			frappe.db.set_value(
				"SL Scout Report",
				doc.scout_report_reference,
				"assigned_to_caller",
				new_caller,
				update_modified=False,
			)

	if doc.flags.get("skip_call_comment"):
		return
	if doc.has_value_changed("caller_remarks") and (doc.get("caller_remarks") or "").strip():
		call_no = doc.get("follow_up_count") or 1
		user_name = frappe.utils.get_fullname(frappe.session.user)
		next_fu = (
			f"<br><b>Next Follow Up:</b> {frappe.utils.formatdate(doc.next_follow_up_date)}"
			if doc.get("next_follow_up_date")
			else ""
		)
		doc.add_comment(
			"Comment",
			f"<b>Call #{call_no}</b> ({frappe.utils.formatdate(today())}) by {frappe.utils.escape_html(user_name)}:<br>"
			f"{frappe.utils.escape_html(doc.caller_remarks)}{next_fu}",
		)


@frappe.whitelist()
def reassign_lead_caller(lead, caller, reason=None):
	"""Reassign a Lead from one caller to another, sync Scout Report, and log a timeline Comment."""
	frappe.has_permission("Lead", "write", lead, throw=True)
	if not caller:
		frappe.throw(_("Please select a Caller."))

	doc = frappe.get_doc("Lead", lead)
	old_caller = doc.get("assigned_caller")
	if old_caller == caller:
		return {"assigned_caller": caller}

	doc.assigned_caller = caller
	doc.flags.skip_caller_comment = True
	doc.save()

	if doc.get("scout_report_reference"):
		frappe.db.set_value(
			"SL Scout Report",
			doc.scout_report_reference,
			"assigned_to_caller",
			caller,
			update_modified=False,
		)

	old_name = frappe.utils.get_fullname(old_caller) if old_caller else "Unassigned"
	new_name = frappe.utils.get_fullname(caller)
	extra = f"<br>{frappe.utils.escape_html(reason.strip())}" if (reason or "").strip() else ""
	doc.add_comment(
		"Comment",
		f"<b>Caller reassigned</b> from {frappe.utils.escape_html(old_name)} "
		f"to {frappe.utils.escape_html(new_name)}{extra}",
	)
	return {"assigned_caller": caller}


QUOTATION_FOLLOWUP_FIELDS = frozenset({
	"assigned_caller",
	"next_follow_up_date",
	"follow_up_remarks",
	"previous_interactions_summary",
	"number_of_follow_up_calls_done",
	"developer_response_level",
	"meeting_done",
	"meeting_date",
	"meeting_outcome",
	"senior_meeting_required",
	"meeting_approval_status",
	"assigned_senior",
	"senior_meeting_date",
	"senior_meeting_notes",
	"order_lost_reason",
	"status",
})


def quotation_validate_admin_edit_after_submit(doc, method=None):
	"""Allow SL Admin / SL Sales Admin to edit any field after submit; keep other roles to follow-up fields."""
	if (
		frappe.flags.in_patch
		or frappe.flags.in_install
		or frappe.session.user == "Administrator"
		or doc.flags.get("sl_approving_meeting")
	):
		return
	if frappe.utils.has_common(
		frappe.get_roles(),
		["SL Admin", "SL Sales Admin", "SL Sales Senior", "SL Sales Supervisor", "SL Caller", "System Manager"],
	):
		return
	before = doc.get_doc_before_save()
	if not before:
		return
	for df in frappe.get_meta("Quotation").fields:
		if df.fieldtype in ("Section Break", "Column Break", "Tab Break", "HTML", "Fold", "Button"):
			continue
		if df.fieldname in QUOTATION_FOLLOWUP_FIELDS:
			continue
		if df.fieldtype in ("Table", "Table MultiSelect"):
			cur_rows = [(r.get("name"), r.get("idx"), r.get("item_code"), r.get("qty"), r.get("rate")) for r in (doc.get(df.fieldname) or [])]
			old_rows = [(r.get("name"), r.get("idx"), r.get("item_code"), r.get("qty"), r.get("rate")) for r in (before.get(df.fieldname) or [])]
			if cur_rows != old_rows:
				frappe.throw(
					_("Only SL Admin can modify {0} after Quotation submission.").format(df.label or df.fieldname),
					frappe.PermissionError,
				)
			continue
		cur_val = doc.get(df.fieldname)
		old_val = before.get(df.fieldname)
		if df.fieldtype in ("Date", "Datetime"):
			changed = str(cur_val or "") != str(old_val or "")
		elif df.fieldtype in ("Check", "Int"):
			changed = cint(cur_val) != cint(old_val)
		elif df.fieldtype in ("Float", "Currency", "Percent"):
			changed = flt(cur_val) != flt(old_val)
		else:
			changed = (cur_val or "") != (old_val or "")
		if changed:
			frappe.throw(
				_("Only SL Admin can modify {0} after Quotation submission.").format(df.label or df.fieldname),
				frappe.PermissionError,
			)


def quotation_sync_caller_assignment(doc, method=None):
	"""When assigned_caller or senior_meeting_required/assigned_senior is set/changed on Quotation, create ToDo & notify."""
	if (
		doc.get("assigned_senior")
		and (doc.has_value_changed("assigned_senior") or doc.has_value_changed("senior_meeting_required"))
		and not doc.flags.get("sl_approving_meeting")
	):
		user_name = frappe.utils.get_fullname(frappe.session.user)
		senior_name = frappe.utils.get_fullname(doc.assigned_senior)
		date_txt = f" for {frappe.utils.formatdate(doc.senior_meeting_date)}" if doc.get("senior_meeting_date") else ""
		extra = f"<br>{frappe.utils.escape_html(doc.senior_meeting_notes.strip())}" if (doc.get("senior_meeting_notes") or "").strip() else ""
		doc.db_set(
			{"senior_meeting_required": 1, "meeting_approval_status": "Pending Approval"},
			update_modified=False,
		)
		doc.senior_meeting_required = 1
		doc.meeting_approval_status = "Pending Approval"
		frappe.flags.sl_skip_comment_notify = True
		try:
			doc.add_comment(
				"Comment",
				f"<b>Meeting Requested</b>{date_txt} (Suggested Senior: {frappe.utils.escape_html(senior_name)}) "
				f"by {frappe.utils.escape_html(user_name)}{extra}",
			)
		finally:
			frappe.flags.sl_skip_comment_notify = False
		label = doc.customer_name or doc.party_name or doc.name
		recipients = _meeting_approvers_for_user(doc.assigned_senior)
		_send_system_and_email_notification(
			recipients,
			f"Meeting Approval Requested: Quotation {label}",
			f"<p><b>{frappe.utils.escape_html(user_name)}</b> requested a meeting on Quotation "
			f"<b>{frappe.utils.escape_html(doc.name)}</b> ({frappe.utils.escape_html(label)}) with "
			f"<b>{frappe.utils.escape_html(senior_name)}</b>{date_txt}.</p>{extra}",
			"Quotation",
			doc.name,
		)
	elif (
		doc.get("senior_meeting_required")
		and doc.get("assigned_senior")
		and doc.get("meeting_approval_status") == "Approved"
		and (
			doc.has_value_changed("senior_meeting_required")
			or doc.has_value_changed("assigned_senior")
			or doc.has_value_changed("senior_meeting_date")
			or doc.flags.get("sl_approving_meeting")
		)
	):
		_notify_senior_meeting(doc)

	if method != "on_submit":
		_notify_quotation_changed(doc)

	if doc.flags.get("skip_quotation_caller_sync"):
		return
	caller = doc.get("assigned_caller")
	if not caller or not doc.has_value_changed("assigned_caller"):
		return

	if not frappe.db.exists("ToDo", {
		"reference_type": "Quotation",
		"reference_name": doc.name,
		"allocated_to": caller,
		"status": "Open",
	}):
		frappe.get_doc({
			"doctype": "ToDo",
			"allocated_to": caller,
			"reference_type": "Quotation",
			"reference_name": doc.name,
			"date": doc.get("next_follow_up_date") or today(),
			"description": doc.get("follow_up_remarks") or f"Follow up on Quotation {doc.name}",
		}).insert(ignore_permissions=True)

	caller_name = frappe.utils.get_fullname(caller)
	doc.add_comment(
		"Comment",
		f"<b>Follow-up assigned to {frappe.utils.escape_html(caller_name)}</b>"
		+ (f" (Due: {frappe.utils.formatdate(doc.next_follow_up_date)})" if doc.get("next_follow_up_date") else ""),
	)


def _quotation_involved_users(doc):
	"""Return all users involved in a Quotation (excluding the current actor and Guest)."""
	users = set()
	for user in (doc.get("assigned_caller"), _visible_meeting_assignee(doc), doc.owner):
		if user:
			users.add(user)
	try:
		users.update(doc.get_assigned_users())
	except Exception:
		pass

	lead_name = doc.party_name if doc.get("quotation_to") == "Lead" else None
	scout_report = None

	qr_name = doc.get("quotation_request")
	if qr_name and frappe.db.exists("SL Quotation Request", qr_name):
		qr = frappe.db.get_value(
			"SL Quotation Request",
			qr_name,
			["requested_by", "owner", "lead_reference", "scout_report_reference"],
			as_dict=True,
		)
		if qr:
			for u in (qr.requested_by, qr.owner):
				if u:
					users.add(u)
			lead_name = lead_name or qr.lead_reference
			scout_report = qr.scout_report_reference

	if lead_name and frappe.db.exists("Lead", lead_name):
		ld = frappe.db.get_value(
			"Lead",
			lead_name,
			["assigned_caller", "assigned_senior", "meeting_approval_status", "owner", "scout_report_reference"],
			as_dict=True,
		)
		if ld:
			for u in (ld.assigned_caller, _visible_meeting_assignee(ld), ld.owner):
				if u:
					users.add(u)
			scout_report = scout_report or ld.scout_report_reference

	if scout_report and frappe.db.exists("SL Scout Report", scout_report):
		sr = frappe.db.get_value("SL Scout Report", scout_report, ["scouter_name", "owner"], as_dict=True)
		if sr:
			for u in (sr.scouter_name, sr.owner):
				if u:
					users.add(u)

	users.discard(frappe.session.user)
	return sorted(u for u in users if u and u != "Guest")


_QUOTATION_SKIP_NOTIFY_FIELDS = {
	"modified",
	"modified_by",
	"creation",
	"owner",
	"idx",
	"docstatus",
	"assigned_senior",
	"senior_meeting_required",
	"assigned_caller",
	"meeting_approval_status",
	"next_follow_up_date",
	"follow_up_remarks",
	"number_of_follow_up_calls_done",
	"previous_interactions_summary",
	"last_call_date",
	"valid_till",
}


def _notify_quotation_changed(doc):
	"""Send system + email notification to users involved in a Quotation when it is modified."""
	if (
		frappe.flags.in_patch
		or frappe.flags.in_install
		or doc.flags.get("sl_approving_meeting")
		or doc.flags.get("sl_skip_quotation_change_notify")
		or doc.is_new()
	):
		return
	before = doc.get_doc_before_save()
	if not before:
		return

	changed_labels = []
	for df in frappe.get_meta("Quotation").fields:
		if df.fieldtype in ("Section Break", "Column Break", "Tab Break", "HTML", "Fold", "Button"):
			continue
		if df.fieldname in _QUOTATION_SKIP_NOTIFY_FIELDS:
			continue
		if df.fieldtype in ("Table", "Table MultiSelect"):
			cur_rows = [(r.get("item_code"), r.get("qty"), r.get("rate"), r.get("description")) for r in (doc.get(df.fieldname) or [])]
			old_rows = [(r.get("item_code"), r.get("qty"), r.get("rate"), r.get("description")) for r in (before.get(df.fieldname) or [])]
			if cur_rows != old_rows:
				changed_labels.append(df.label or df.fieldname)
		elif (doc.get(df.fieldname) or "") != (before.get(df.fieldname) or ""):
			changed_labels.append(df.label or df.fieldname)

	if not changed_labels:
		return

	recipients = _quotation_involved_users(doc)
	if not recipients:
		return

	actor = frappe.utils.get_fullname(frappe.session.user)
	label = doc.get("customer_name") or doc.get("party_name") or doc.name
	summary = ", ".join(changed_labels[:8]) + (f" (+{len(changed_labels) - 8} more)" if len(changed_labels) > 8 else "")
	subject = f"Quotation Updated: {label} ({doc.name})"
	message = (
		f"<p><b>{frappe.utils.escape_html(actor)}</b> updated Quotation "
		f"<b>{frappe.utils.escape_html(doc.name)}</b> ({frappe.utils.escape_html(label)}).</p>"
		f"<p><b>Changed fields:</b> {frappe.utils.escape_html(summary)}</p>"
	)
	_send_system_and_email_notification(recipients, subject, message, "Quotation", doc.name)


def _notify_senior_meeting(doc):
	"""Send system + email notification to the Assigned Senior when Senior Meeting Required is set."""
	from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification

	senior = doc.get("assigned_senior")
	if not senior:
		return

	# Sync Assigned Senior & meeting details to the linked Lead so it shows in Senior's My Meetings
	lead_name = doc.party_name if doc.get("quotation_to") == "Lead" else None
	if not lead_name and doc.get("quotation_request"):
		lead_name = frappe.db.get_value("SL Quotation Request", doc.quotation_request, "lead_reference")
	if lead_name and frappe.db.exists("Lead", lead_name):
		lead_updates = {
			"assigned_senior": senior,
			"senior_meeting_required": 1,
			"meeting_scheduled": 1,
			"meeting_approval_status": "Approved",
		}
		if doc.get("senior_meeting_date"):
			lead_updates["meeting_date"] = doc.senior_meeting_date
			lead_updates["senior_meeting_date"] = doc.senior_meeting_date
		frappe.db.set_value("Lead", lead_name, lead_updates)

	label = doc.get("customer_name") or doc.get("party_name") or doc.name
	meeting_date = (
		frappe.utils.formatdate(doc.senior_meeting_date) if doc.get("senior_meeting_date") else "Not specified"
	)
	notes = (doc.get("senior_meeting_notes") or "").strip()
	subject = f"Senior Meeting Required: {label} ({doc.name})"
	message = (
		f"<p>A senior meeting has been requested for Quotation <b>{frappe.utils.escape_html(doc.name)}</b> "
		f"({frappe.utils.escape_html(label)}).</p>"
		f"<p><b>Meeting Date:</b> {frappe.utils.escape_html(meeting_date)}</p>"
		+ (f"<p><b>Notes:</b> {frappe.utils.escape_html(notes)}</p>" if notes else "")
	)

	enqueue_create_notification(
		[senior],
		{
			"type": "Alert",
			"subject": subject,
			"email_content": message,
			"document_type": "Quotation",
			"document_name": doc.name,
		},
	)
	if frappe.db.exists("Email Account", {"default_outgoing": 1, "enable_outgoing": 1}):
		frappe.sendmail(recipients=[senior], subject=subject, message=message)

	if not frappe.db.exists("ToDo", {
		"reference_type": "Quotation",
		"reference_name": doc.name,
		"allocated_to": senior,
		"status": "Open",
	}):
		frappe.get_doc({
			"doctype": "ToDo",
			"allocated_to": senior,
			"reference_type": "Quotation",
			"reference_name": doc.name,
			"date": doc.get("senior_meeting_date") or today(),
			"description": notes or f"Senior meeting required for {label} ({doc.name})",
		}).insert(ignore_permissions=True)


@frappe.whitelist()
def get_sales_order_incentive_details(sales_order=None, quotation=None):
	"""Return Quotation Won status and linked SL Incentive Record details for a Sales Order."""
	if sales_order and not quotation:
		frappe.has_permission("Sales Order", "read", sales_order, throw=True)
		quotation = frappe.db.get_value("Sales Order", sales_order, "quotation_reference") or frappe.db.get_value(
			"Sales Order Item",
			{"parent": sales_order, "prevdoc_docname": ["is", "set"]},
			"prevdoc_docname",
		)
	if not quotation or not frappe.db.exists("Quotation", quotation):
		return {"quotation": None, "is_won": False, "record": None}

	qtn_status = frappe.db.get_value("Quotation", quotation, "status")
	is_won = qtn_status in ("Won", "Ordered")
	if not is_won:
		return {"quotation": quotation, "quotation_status": qtn_status, "is_won": False, "record": None}

	rec_name = frappe.db.get_value(
		"SL Incentive Record",
		{"quotation_reference": quotation, "docstatus": ["<", 2]},
		"name",
		order_by="creation desc",
	)
	if not rec_name:
		qr_name = frappe.db.get_value("Quotation", quotation, "quotation_request")
		if qr_name:
			rec_name = frappe.db.get_value(
				"SL Incentive Record",
				{"quotation_request_reference": qr_name, "docstatus": ["<", 2]},
				"name",
				order_by="creation desc",
			)

	record = None
	if rec_name:
		record = frappe.get_doc("SL Incentive Record", rec_name).as_dict()

	return {
		"quotation": quotation,
		"quotation_status": qtn_status,
		"is_won": True,
		"record": record,
	}


@frappe.whitelist()
def save_sales_order_incentive(incentive_name=None, quotation=None, data=None):
	"""Create or update an SL Incentive Record directly from the Sales Order Incentive tab."""
	import json

	payload = json.loads(data) if isinstance(data, str) else dict(data or {})
	if incentive_name and frappe.db.exists("SL Incentive Record", incentive_name):
		frappe.has_permission("SL Incentive Record", "write", incentive_name, throw=True)
		doc = frappe.get_doc("SL Incentive Record", incentive_name)
		doc.update(payload)
		if doc.docstatus == 1:
			doc.save(ignore_permissions=True)
		else:
			doc.save()
		return doc.as_dict()

	frappe.has_permission("SL Incentive Record", "create", throw=True)
	if quotation and not payload.get("quotation_reference"):
		payload["quotation_reference"] = quotation
	doc = frappe.get_doc({"doctype": "SL Incentive Record", **payload})
	doc.insert()
	return doc.as_dict()


@frappe.whitelist()
def log_lead_call(lead, notes, next_follow_up_date=None, lead_quality=None):
	"""Record a completed call on a Lead, increment follow_up_count, and append a timeline Comment."""
	frappe.has_permission("Lead", "write", lead, throw=True)
	if not (notes or "").strip():
		frappe.throw(_("Please enter call notes."))

	doc = frappe.get_doc("Lead", lead)
	call_no = (doc.get("follow_up_count") or 0) + 1
	doc.follow_up_count = call_no
	if not doc.get("first_call_date"):
		doc.first_call_date = today()
	doc.last_follow_up_date = today()
	if next_follow_up_date:
		doc.next_follow_up_date = next_follow_up_date
	if lead_quality:
		doc.lead_quality = lead_quality
	doc.caller_remarks = notes.strip()
	doc.flags.skip_call_comment = True
	doc.save()

	user_name = frappe.utils.get_fullname(frappe.session.user)
	next_fu = (
		f"<br><b>Next Follow Up:</b> {frappe.utils.formatdate(next_follow_up_date)}"
		if next_follow_up_date
		else ""
	)
	frappe.flags.sl_skip_comment_notify = True
	try:
		doc.add_comment(
			"Comment",
			f"<b>Call #{call_no}</b> ({frappe.utils.formatdate(today())}) by {frappe.utils.escape_html(user_name)}:<br>"
			f"{frappe.utils.escape_html(notes.strip())}{next_fu}",
		)
	finally:
		frappe.flags.sl_skip_comment_notify = False
	return {"follow_up_count": call_no}


def _visible_meeting_assignee(doc):
	"""The assigned Senior/Scouter, or None while their meeting still awaits approval."""
	if doc.get("meeting_approval_status") in ("Pending Approval", "Rejected"):
		return None
	return doc.get("assigned_senior")


def _notify_lead_meeting(doc):
	"""Create ToDo and send system + email notification to Assigned Senior for a Lead meeting."""
	senior = doc.get("assigned_senior")
	if not senior or senior == "Guest":
		return
	m_date = doc.get("senior_meeting_date") or doc.get("meeting_date")
	if not frappe.db.exists("ToDo", {
		"reference_type": "Lead",
		"reference_name": doc.name,
		"allocated_to": senior,
		"status": "Open",
	}):
		frappe.get_doc({
			"doctype": "ToDo",
			"allocated_to": senior,
			"reference_type": "Lead",
			"reference_name": doc.name,
			"date": m_date or today(),
			"description": f"Meeting scheduled for Lead {doc.lead_name or doc.name}",
		}).insert(ignore_permissions=True)

	label = doc.get("lead_name") or doc.get("developer_name") or doc.name
	date_str = frappe.utils.formatdate(m_date) if m_date else "TBD"
	subject = f"Meeting Scheduled: Lead {label} on {date_str}"
	message = (
		f"<p>A meeting has been scheduled for Lead <b>{frappe.utils.escape_html(label)}</b> ({doc.name}).</p>"
		f"<p><b>Date:</b> {date_str}</p>"
	)
	_send_system_and_email_notification([senior], subject, message, "Lead", doc.name)


@frappe.whitelist()
def schedule_lead_meeting(lead, meeting_date, senior=None, notes=None):
	"""Schedule a meeting on a Lead, assign Senior if provided, log comment, and notify."""
	frappe.has_permission("Lead", "write", lead, throw=True)
	if not meeting_date:
		frappe.throw(_("Please select a Meeting Date."))

	doc = frappe.get_doc("Lead", lead)
	doc.meeting_scheduled = 1
	doc.meeting_date = meeting_date
	if senior:
		doc.assigned_senior = senior
	doc.save()

	user_name = frappe.utils.get_fullname(frappe.session.user)
	senior_name = frappe.utils.get_fullname(doc.assigned_senior) if doc.get("assigned_senior") else "Unassigned"
	extra = f"<br>{frappe.utils.escape_html(notes.strip())}" if (notes or "").strip() else ""
	frappe.flags.sl_skip_comment_notify = True
	try:
		doc.add_comment(
			"Comment",
			f"<b>Meeting Scheduled</b> for {frappe.utils.formatdate(meeting_date)} "
			f"(Senior: {frappe.utils.escape_html(senior_name)}) by {frappe.utils.escape_html(user_name)}"
			f"{extra}",
		)
	finally:
		frappe.flags.sl_skip_comment_notify = False
	return {"meeting_date": doc.meeting_date, "assigned_senior": doc.assigned_senior}


MEETING_APPROVER_ROLES = {
	"SL Sales Supervisor",
	"SL Sales Admin",
	"SL Admin",
	"SL Management",
	"System Manager",
}


def _is_meeting_approver(user=None):
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(MEETING_APPROVER_ROLES & set(frappe.get_roles(user)))


def _meeting_approvers():
	return [
		u
		for u in set(get_users_with_role("SL Admin") + get_users_with_role("SL Sales Admin"))
		if u and u != "Guest" and u != frappe.session.user
	]


def _meeting_approvers_for_user(assigned_user=None):
	"""Return approver users for a meeting assignment:
	- SL Sales Senior assigned: SL Admin / SL Sales Admin only.
	- SL Scouter assigned: SL Admin / SL Sales Admin OR SL Sales Senior (supervisor).
	- Any other assigned user: SL Admin / SL Sales Admin.
	"""
	admins = set(get_users_with_role("SL Admin") + get_users_with_role("SL Sales Admin"))
	assigned_roles = set(frappe.get_roles(assigned_user)) if assigned_user else set()
	if "SL Scouter" in assigned_roles and "SL Sales Senior" not in assigned_roles:
		approvers = admins | set(get_users_with_role("SL Sales Senior")) | set(get_users_with_role("SL Sales Supervisor"))
	else:
		approvers = admins
	return [u for u in approvers if u and u != "Guest" and u != frappe.session.user]


@frappe.whitelist()
def can_approve_meeting_for_user(assigned_user=None):
	"""Return True if the current user can approve a meeting assigned to assigned_user."""
	user = frappe.session.user
	if user == "Administrator":
		return True
	user_roles = set(frappe.get_roles(user))
	if user_roles & {"System Manager", "SL Admin", "SL Sales Admin"}:
		return True
	if not assigned_user:
		return False
	assigned_roles = set(frappe.get_roles(assigned_user))
	if "SL Scouter" in assigned_roles and "SL Sales Senior" not in assigned_roles:
		return bool(user_roles & {"SL Sales Senior", "SL Sales Supervisor"})
	return False


@frappe.whitelist()
def request_lead_meeting(lead, meeting_date, senior=None, notes=None):
	"""Allow Caller to request a Senior Meeting on a Lead for Supervisor/Admin approval."""
	frappe.has_permission("Lead", "write", lead, throw=True)
	if not meeting_date:
		frappe.throw(_("Please select a Requested Meeting Date."))

	doc = frappe.get_doc("Lead", lead)
	doc.meeting_date = meeting_date
	doc.save()

	user_name = frappe.utils.get_fullname(frappe.session.user)
	suggested = f" (Suggested Senior: {frappe.utils.escape_html(frappe.utils.get_fullname(senior))})" if senior else ""
	extra = f"<br>{frappe.utils.escape_html(notes.strip())}" if (notes or "").strip() else ""
	frappe.flags.sl_skip_comment_notify = True
	try:
		doc.add_comment(
			"Comment",
			f"<b>Meeting Requested</b> for {frappe.utils.formatdate(meeting_date)}{suggested} "
			f"by {frappe.utils.escape_html(user_name)}{extra}",
		)
	finally:
		frappe.flags.sl_skip_comment_notify = False

	label = doc.get("lead_name") or doc.get("developer_name") or doc.name
	subject = f"Meeting Approval Requested: Lead {label} ({frappe.utils.formatdate(meeting_date)})"
	message = (
		f"<p><b>{frappe.utils.escape_html(user_name)}</b> requested a meeting on Lead "
		f"<b>{frappe.utils.escape_html(label)}</b> ({doc.name}) for <b>{frappe.utils.formatdate(meeting_date)}</b>{suggested}.</p>"
		+ (f"<p>{frappe.utils.escape_html(notes.strip())}</p>" if (notes or "").strip() else "")
	)
	_send_system_and_email_notification(_meeting_approvers_for_user(senior), subject, message, "Lead", doc.name)
	return {"meeting_date": doc.meeting_date}


@frappe.whitelist()
def approve_lead_meeting(lead, meeting_date, senior=None, notes=None):
	"""Approve a Lead meeting request according to assigned user's role:
	- SL Senior assigned: SL Admin / SL Sales Admin approves.
	- SL Scouter assigned: SL Admin / SL Sales Admin OR SL Sales Senior (supervisor) approves.
	"""
	doc = frappe.get_doc("Lead", lead)
	assigned = doc.get("assigned_senior") or senior
	if not can_approve_meeting_for_user(assigned):
		assigned_roles = set(frappe.get_roles(assigned)) if assigned else set()
		if "SL Scouter" in assigned_roles and "SL Sales Senior" not in assigned_roles:
			msg = _("Only SL Admin or SL Sales Senior can approve a Scouter meeting assignment.")
		else:
			msg = _("Only SL Admin can approve this meeting assignment.")
		frappe.throw(msg, frappe.PermissionError)
	if not meeting_date or not assigned:
		frappe.throw(_("Please select both Meeting Date and Assigned Person."))

	doc.flags.sl_approving_meeting = True
	doc.meeting_scheduled = 1
	doc.meeting_approval_status = "Approved"
	doc.meeting_date = meeting_date
	doc.senior_meeting_date = meeting_date  # the approver may have changed the requested date
	doc.assigned_senior = assigned
	doc.save()

	user_name = frappe.utils.get_fullname(frappe.session.user)
	senior_name = frappe.utils.get_fullname(assigned)
	extra = f"<br>{frappe.utils.escape_html(notes.strip())}" if (notes or "").strip() else ""
	frappe.flags.sl_skip_comment_notify = True
	try:
		doc.add_comment(
			"Comment",
			f"<b>Meeting Approved</b> for {frappe.utils.formatdate(meeting_date)} "
			f"(Assigned Senior: {frappe.utils.escape_html(senior_name)}) by {frappe.utils.escape_html(user_name)}{extra}",
		)
	finally:
		frappe.flags.sl_skip_comment_notify = False

	if doc.get("assigned_caller") and doc.assigned_caller != frappe.session.user:
		label = doc.get("lead_name") or doc.get("developer_name") or doc.name
		_send_system_and_email_notification(
			[doc.assigned_caller],
			f"Meeting Approved: Lead {label} ({frappe.utils.formatdate(meeting_date)})",
			f"<p>Meeting on Lead <b>{frappe.utils.escape_html(label)}</b> was approved for "
			f"<b>{frappe.utils.formatdate(meeting_date)}</b> with Senior <b>{frappe.utils.escape_html(senior_name)}</b>.</p>",
			"Lead",
			doc.name,
		)
	return {"meeting_date": doc.meeting_date, "assigned_senior": doc.assigned_senior}


@frappe.whitelist()
def request_quotation_meeting(quotation, meeting_date, senior=None, notes=None):
	"""Allow Caller to request a Senior Meeting on a Quotation for Supervisor/Admin approval."""
	frappe.has_permission("Quotation", "write", quotation, throw=True)
	if not meeting_date:
		frappe.throw(_("Please select a Requested Meeting Date."))

	doc = frappe.get_doc("Quotation", quotation)
	frappe.db.set_value("Quotation", quotation, "senior_meeting_date", meeting_date)

	user_name = frappe.utils.get_fullname(frappe.session.user)
	suggested = f" (Suggested Senior: {frappe.utils.escape_html(frappe.utils.get_fullname(senior))})" if senior else ""
	extra = f"<br>{frappe.utils.escape_html(notes.strip())}" if (notes or "").strip() else ""
	frappe.flags.sl_skip_comment_notify = True
	try:
		doc.add_comment(
			"Comment",
			f"<b>Meeting Requested</b> for {frappe.utils.formatdate(meeting_date)}{suggested} "
			f"by {frappe.utils.escape_html(user_name)}{extra}",
		)
	finally:
		frappe.flags.sl_skip_comment_notify = False

	label = doc.customer_name or doc.party_name or doc.name
	subject = f"Meeting Approval Requested: Quotation {label} ({frappe.utils.formatdate(meeting_date)})"
	message = (
		f"<p><b>{frappe.utils.escape_html(user_name)}</b> requested a meeting on Quotation "
		f"<b>{frappe.utils.escape_html(doc.name)}</b> ({frappe.utils.escape_html(label)}) for "
		f"<b>{frappe.utils.formatdate(meeting_date)}</b>{suggested}.</p>"
		+ (f"<p>{frappe.utils.escape_html(notes.strip())}</p>" if (notes or "").strip() else "")
	)
	_send_system_and_email_notification(_meeting_approvers_for_user(senior), subject, message, "Quotation", doc.name)
	return {"senior_meeting_date": meeting_date}


@frappe.whitelist()
def approve_quotation_meeting(quotation, meeting_date, senior=None, notes=None):
	"""Approve a Quotation meeting request according to assigned user's role:
	- SL Senior assigned: SL Admin / SL Sales Admin approves.
	- SL Scouter assigned: SL Admin / SL Sales Admin OR SL Sales Senior (supervisor) approves.
	"""
	doc = frappe.get_doc("Quotation", quotation)
	assigned = doc.get("assigned_senior") or senior
	if not can_approve_meeting_for_user(assigned):
		assigned_roles = set(frappe.get_roles(assigned)) if assigned else set()
		if "SL Scouter" in assigned_roles and "SL Sales Senior" not in assigned_roles:
			msg = _("Only SL Admin or SL Sales Senior can approve a Scouter meeting assignment.")
		else:
			msg = _("Only SL Admin can approve this meeting assignment.")
		frappe.throw(msg, frappe.PermissionError)
	if not meeting_date or not assigned:
		frappe.throw(_("Please select both Meeting Date and Assigned Person."))

	doc.flags.sl_approving_meeting = True
	doc.senior_meeting_required = 1
	doc.meeting_approval_status = "Approved"
	doc.senior_meeting_date = meeting_date
	doc.assigned_senior = assigned
	if (notes or "").strip():
		doc.senior_meeting_notes = notes.strip()
	doc.save()

	user_name = frappe.utils.get_fullname(frappe.session.user)
	senior_name = frappe.utils.get_fullname(assigned)
	extra = f"<br>{frappe.utils.escape_html(notes.strip())}" if (notes or "").strip() else ""
	frappe.flags.sl_skip_comment_notify = True
	try:
		doc.add_comment(
			"Comment",
			f"<b>Meeting Approved</b> for {frappe.utils.formatdate(meeting_date)} "
			f"(Assigned Senior: {frappe.utils.escape_html(senior_name)}) by {frappe.utils.escape_html(user_name)}{extra}",
		)
	finally:
		frappe.flags.sl_skip_comment_notify = False

	if doc.get("assigned_caller") and doc.assigned_caller != frappe.session.user:
		label = doc.customer_name or doc.party_name or doc.name
		_send_system_and_email_notification(
			[doc.assigned_caller],
			f"Meeting Approved: Quotation {label} ({frappe.utils.formatdate(meeting_date)})",
			f"<p>Meeting on Quotation <b>{frappe.utils.escape_html(doc.name)}</b> was approved for "
			f"<b>{frappe.utils.formatdate(meeting_date)}</b> with Senior <b>{frappe.utils.escape_html(senior_name)}</b>.</p>",
			"Quotation",
			doc.name,
		)
	return {"senior_meeting_date": doc.senior_meeting_date, "assigned_senior": doc.assigned_senior}


@frappe.whitelist()
def assign_quotation_caller(quotation, caller, next_follow_up_date=None, instructions=None):
	"""Assign a Quotation to an SL Caller for follow-up, create a ToDo, and add a Comment."""
	frappe.has_permission("Quotation", "write", quotation, throw=True)
	if not caller:
		frappe.throw(_("Please select a Caller."))

	updates = {
		"assigned_caller": caller,
	}
	if next_follow_up_date:
		updates["next_follow_up_date"] = next_follow_up_date
	if instructions:
		updates["follow_up_remarks"] = instructions.strip()
	frappe.db.set_value("Quotation", quotation, updates)

	# Create ToDo for the caller if not already open for this Quotation
	if not frappe.db.exists("ToDo", {
		"reference_type": "Quotation",
		"reference_name": quotation,
		"allocated_to": caller,
		"status": "Open",
	}):
		frappe.get_doc({
			"doctype": "ToDo",
			"allocated_to": caller,
			"reference_type": "Quotation",
			"reference_name": quotation,
			"date": next_follow_up_date or today(),
			"description": instructions or f"Follow up on Quotation {quotation}",
		}).insert(ignore_permissions=True)

	caller_name = frappe.utils.get_fullname(caller)
	doc = frappe.get_doc("Quotation", quotation)
	extra = f"<br>{frappe.utils.escape_html(instructions.strip())}" if instructions else ""
	doc.add_comment(
		"Comment",
		f"<b>Follow-up assigned to {frappe.utils.escape_html(caller_name)}</b>"
		+ (f" (Due: {frappe.utils.formatdate(next_follow_up_date)})" if next_follow_up_date else "")
		+ extra,
	)


@frappe.whitelist()
def log_quotation_followup(quotation, notes, next_follow_up_date=None):
	"""Log a caller follow-up note on a Quotation and append it to the Quotation's comments chain."""
	frappe.has_permission("Quotation", "write", quotation, throw=True)
	if not (notes or "").strip():
		frappe.throw(_("Please enter follow-up notes."))

	doc = frappe.get_doc("Quotation", quotation)
	updates = {"follow_up_remarks": notes.strip()}
	if next_follow_up_date:
		updates["next_follow_up_date"] = next_follow_up_date
	if not doc.get("assigned_caller") and frappe.session.user not in ("Administrator", "Guest"):
		updates["assigned_caller"] = frappe.session.user
	frappe.db.set_value("Quotation", quotation, updates)
	doc.reload()
	user_name = frappe.utils.get_fullname(frappe.session.user)
	next_fu = (
		f"<br><b>Next Follow Up:</b> {frappe.utils.formatdate(next_follow_up_date)}"
		if next_follow_up_date
		else ""
	)
	frappe.flags.sl_skip_comment_notify = True
	try:
		doc.add_comment(
			"Comment",
			f"<b>Quotation Follow-up</b> ({frappe.utils.formatdate(today())}) by {frappe.utils.escape_html(user_name)}:<br>"
			f"{frappe.utils.escape_html(notes.strip())}{next_fu}",
		)
	finally:
		frappe.flags.sl_skip_comment_notify = False


@frappe.whitelist()
def request_remark_update(doctype, name, notes):
	"""Allow Sales Senior to ask Supervisor / Caller to update remarks on Lead or Quotation."""
	if doctype not in ("Lead", "Quotation"):
		frappe.throw(_("Unsupported DocType: {0}").format(doctype))
	frappe.has_permission(doctype, "read", name, throw=True)
	if not (notes or "").strip():
		frappe.throw(_("Please enter a message."))

	doc = frappe.get_doc(doctype, name)
	user_name = frappe.utils.get_fullname(frappe.session.user)
	clean_notes = notes.strip()
	frappe.flags.sl_skip_comment_notify = True
	try:
		doc.add_comment(
			"Comment",
			f"<b>Remark Update Requested by {frappe.utils.escape_html(user_name)}</b>:<br>"
			f"{frappe.utils.escape_html(clean_notes)}",
		)
	finally:
		frappe.flags.sl_skip_comment_notify = False

	recipients = set(get_users_with_role("SL Sales Supervisor"))
	if doc.get("assigned_caller"):
		recipients.add(doc.get("assigned_caller"))
	if doctype == "Quotation" and doc.get("quotation_to") == "Lead" and doc.get("party_name"):
		lead_caller = frappe.db.get_value("Lead", doc.get("party_name"), "assigned_caller")
		if lead_caller:
			recipients.add(lead_caller)
	recipients.update(doc.get_assigned_users())
	if doc.get("owner"):
		recipients.add(doc.get("owner"))
	recipients.discard(frappe.session.user)
	recipients = [u for u in recipients if u and u != "Guest"]
	if not recipients:
		recipients = [
			u for u in get_users_with_role("SL Sales Admin")
			if u and u != "Guest" and u != frappe.session.user
		]
	if recipients:
		label = doc.get("lead_name") or doc.get("customer_name") or doc.name
		subject = f"Remark Update Requested: {doctype} {label} ({doc.name})"
		message = (
			f"<p><b>{frappe.utils.escape_html(user_name)}</b> requested a remark update on "
			f"{doctype} <b>{frappe.utils.escape_html(doc.name)}</b>:</p>"
			f"<p>{frappe.utils.escape_html(clean_notes)}</p>"
		)
		_send_system_and_email_notification(recipients, subject, message, doctype, doc.name)


@frappe.whitelist()
def request_quotation_revision(quotation, notes):
	"""Log a client-requested Quotation revision and notify SL Admin / SL Sales Admin."""
	frappe.has_permission("Quotation", "read", quotation, throw=True)
	if not (notes or "").strip():
		frappe.throw(_("Please enter revision details."))

	doc = frappe.get_doc("Quotation", quotation)
	user_name = frappe.utils.get_fullname(frappe.session.user)
	clean_notes = notes.strip()
	frappe.flags.sl_skip_comment_notify = True
	try:
		doc.add_comment(
			"Comment",
			f"<b>Revision Requested</b> ({frappe.utils.formatdate(today())}) by {frappe.utils.escape_html(user_name)}:<br>"
			f"{frappe.utils.escape_html(clean_notes)}",
		)
	finally:
		frappe.flags.sl_skip_comment_notify = False

	admins = list(set(get_users_with_role("SL Sales Admin") + get_users_with_role("SL Admin")) - {frappe.session.user})
	admins = [u for u in admins if u and u != "Guest"]
	label = doc.customer_name or doc.party_name or doc.name
	subject = f"Quotation Revision Requested: {label} ({doc.name})"
	message = (
		f"<p><b>{frappe.utils.escape_html(user_name)}</b> requested a revision on Quotation "
		f"<b>{frappe.utils.escape_html(doc.name)}</b> ({frappe.utils.escape_html(label)}):</p>"
		f"<p>{frappe.utils.escape_html(clean_notes)}</p>"
	)
	if admins:
		_send_system_and_email_notification(admins, subject, message, "Quotation", doc.name)
		for admin in admins:
			if not frappe.db.exists("ToDo", {"reference_type": "Quotation", "reference_name": doc.name, "allocated_to": admin, "status": "Open"}):
				frappe.get_doc({
					"doctype": "ToDo",
					"allocated_to": admin,
					"reference_type": "Quotation",
					"reference_name": doc.name,
					"date": today(),
					"description": f"Quotation Revision Requested: {clean_notes}",
				}).insert(ignore_permissions=True)


def _check_can_set_won_lost():
	if frappe.session.user != "Administrator" and not frappe.utils.has_common(
		frappe.get_roles(), ["SL Admin", "SL Sales Admin", "System Manager"]
	):
		frappe.throw(_("Only Admin can set a Quotation as Won or Lost."), frappe.PermissionError)


def quotation_guard_won_lost(doc, method=None):
	"""Only Admin may move a Quotation to Won/Lost, whichever path is used (db_set, ERPNext's
	declare_enquiry_lost, or a plain save). Won -> Ordered etc. by a Sales Order is not affected."""
	if doc.status in ("Won", "Lost") and doc.status != frappe.db.get_value("Quotation", doc.name, "status"):
		_check_can_set_won_lost()


@frappe.whitelist()
def set_quotation_status(quotation, status, reason=None):
	"""Let Admin mark a submitted Quotation as Won or Lost (or reopen it to Open)."""
	_check_can_set_won_lost()
	frappe.has_permission("Quotation", "write", quotation, throw=True)
	if status not in ("Won", "Lost", "Open"):
		frappe.throw(_("Invalid Quotation status: {0}").format(status))

	doc = frappe.get_doc("Quotation", quotation)
	if doc.docstatus != 1:
		frappe.throw(_("Only submitted Quotations can be marked as {0}.").format(status))

	doc.db_set("status", status)
	if status == "Lost" and (reason or "").strip():
		doc.db_set("order_lost_reason", reason.strip())
	if doc.quotation_to == "Lead" and doc.party_name:
		frappe.get_doc("Lead", doc.party_name).set_status(update=True)
	msg = _("Marked Quotation as {0}").format(status)
	if (reason or "").strip():
		msg += f": {frappe.utils.escape_html(reason.strip())}"
	doc.add_comment("Info", msg)


@frappe.whitelist()
def get_quotation_request_lift_details(quotation_request=None, lead=None):
	"""Return lift_type, capacity, travel, and Customer auto-picked from SL Quotation Request / Lead."""
	out = {}
	if quotation_request and frappe.db.exists("SL Quotation Request", quotation_request):
		qr = frappe.db.get_value(
			"SL Quotation Request",
			quotation_request,
			["lift_type_required", "required_capacity", "required_height", "developer_name", "developer_gstin", "site_name"],
			as_dict=True,
		)
		if qr:
			lift_map = {
				"Construction": "Construction Lift",
				"Permanent": "Passenger Lift",
				"Re-erection": "Reinstalling of Construction Lift",
			}
			if qr.lift_type_required:
				out["lift_type"] = lift_map.get(qr.lift_type_required, qr.lift_type_required)
			if qr.required_capacity:
				out["cl_capacity"] = qr.required_capacity
			if qr.required_height:
				out["cl_travel"] = f"{qr.required_height:g} Mtrs"
			if qr.site_name:
				out["site_name"] = qr.site_name
			if qr.developer_name:
				customer = frappe.db.get_value("Customer", {"name": qr.developer_name}) or frappe.db.get_value(
					"Customer", {"customer_name": qr.developer_name}
				)
				if not customer:
					cust_doc = frappe.get_doc({
						"doctype": "Customer",
						"customer_name": qr.developer_name,
						"customer_type": "Company",
						"gstin": qr.developer_gstin or "",
						"gst_category": "Registered Regular" if qr.developer_gstin else "Unregistered",
					}).insert(ignore_permissions=True)
					customer = cust_doc.name
				out["customer"] = customer
	if not out.get("cl_travel") and lead and frappe.db.exists("Lead", lead):
		h = frappe.db.get_value("Lead", lead, "estimated_height_m")
		if h:
			out["cl_travel"] = f"{h:g} Mtrs"
	return out


@frappe.whitelist()
def get_incentive_record_values_from_quotation(quotation):
	"""Return SL Incentive Record defaults pre-filled from a Quotation and its linked records."""
	frappe.has_permission("Quotation", "read", quotation, throw=True)
	qtn = frappe.get_doc("Quotation", quotation)
	values = {
		"quotation_reference": qtn.name,
		"quotation_request_reference": qtn.get("quotation_request"),
		"developer_name": qtn.customer_name or qtn.party_name,
	}

	if qtn.get("assigned_caller"):
		values["caller_involved"] = 1
		values["caller_name"] = qtn.assigned_caller
	if qtn.get("assigned_senior"):
		values["senior_involved"] = 1
		values["senior_name"] = qtn.assigned_senior

	qr_name = qtn.get("quotation_request")
	lead_name = qtn.party_name if qtn.quotation_to == "Lead" else None
	scout_report = None

	if qr_name and frappe.db.exists("SL Quotation Request", qr_name):
		qr = frappe.db.get_value(
			"SL Quotation Request",
			qr_name,
			["developer_name", "site_name", "lead_reference", "scout_report_reference"],
			as_dict=True,
		)
		if qr:
			values["developer_name"] = qr.developer_name or values.get("developer_name")
			values["site_name"] = qr.site_name
			lead_name = lead_name or qr.lead_reference
			scout_report = qr.scout_report_reference

	if lead_name and frappe.db.exists("Lead", lead_name):
		ld = frappe.db.get_value(
			"Lead",
			lead_name,
			["site_name", "assigned_caller", "assigned_senior", "scout_report_reference"],
			as_dict=True,
		)
		if ld:
			values["site_name"] = values.get("site_name") or ld.site_name
			if not values.get("caller_name") and ld.assigned_caller:
				values["caller_involved"] = 1
				values["caller_name"] = ld.assigned_caller
			if not values.get("senior_name") and ld.assigned_senior:
				values["senior_involved"] = 1
				values["senior_name"] = ld.assigned_senior
			scout_report = scout_report or ld.scout_report_reference

	if scout_report and frappe.db.exists("SL Scout Report", scout_report):
		scouter = frappe.db.get_value("SL Scout Report", scout_report, "scouter_name")
		if scouter:
			values["scouter_involved"] = 1
			values["scouter_name"] = scouter

	return {k: v for k, v in values.items() if v}


def _send_system_and_email_notification(recipients, subject, message, doctype, docname):
	"""Send both in-app system notification and email notification to valid recipients."""
	from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification

	valid = [u for u in dict.fromkeys(recipients or []) if u and u != "Guest"]
	if not valid:
		return

	enqueue_create_notification(
		valid,
		{
			"type": "Alert",
			"subject": subject,
			"email_content": message,
			"document_type": doctype,
			"document_name": docname,
		},
	)
	if frappe.db.exists("Email Account", {"default_outgoing": 1, "enable_outgoing": 1}):
		try:
			frappe.sendmail(recipients=valid, subject=subject, message=message)
		except Exception:
			frappe.log_error(frappe.get_traceback(), f"Failed to send email notification for {doctype} {docname}")


def _notify_followup_activity(doc, subject, details=""):
	"""Send both in-app system and email notifications for follow-up activity on Lead or Quotation."""
	recipients = set()
	recipients.update((doc.get("assigned_caller"), _visible_meeting_assignee(doc), doc.owner))
	recipients.update(doc.get_assigned_users())
	for role in ("SL Sales Supervisor", "SL Sales Admin"):
		recipients.update(get_users_with_role(role))
	recipients.discard(frappe.session.user)
	recipients = [u for u in recipients if u and u != "Guest"]
	if not recipients:
		return

	html_message = frappe.utils.escape_html(details or subject)
	_send_system_and_email_notification(recipients, subject, html_message, doc.doctype, doc.name)


def comment_notify_followup(doc, method=None):
	"""Trigger a follow-up notification when a user posts a Comment on Lead or Quotation."""
	if frappe.flags.get("sl_skip_comment_notify"):
		return
	if doc.comment_type != "Comment" or doc.reference_doctype not in ("Lead", "Quotation"):
		return
	if not doc.reference_name or not frappe.db.exists(doc.reference_doctype, doc.reference_name):
		return
	target = frappe.get_doc(doc.reference_doctype, doc.reference_name)
	user_name = frappe.utils.get_fullname(frappe.session.user)
	label = target.get("lead_name") or target.get("customer_name") or target.name
	_notify_followup_activity(
		target,
		f"New follow-up comment by {user_name} on {doc.reference_doctype} {label}",
		frappe.utils.strip_html(doc.content or ""),
	)


from frappe.email.doctype.notification.notification import Notification
from erpnext.selling.doctype.sales_order.sales_order import SalesOrder


class SLNotification(Notification):
	"""Ensure in-app System Notifications always fire even if no outgoing Email Account is configured."""

	def send_notification_by_channel(self, doc, context):
		try:
			template_content = self.get_email_template_content(doc)

			if self.channel == "System Notification" or self.send_system_notification:
				try:
					self.create_system_notification(doc, context, template_content)
				except Exception:
					self.log_error("Failed to create System Notification")

			if self.channel == "Email":
				if frappe.db.exists("Email Account", {"enable_outgoing": 1, "default_outgoing": 1}):
					self.send_an_email(doc, context, template_content)
			elif self.channel == "Slack":
				self.send_a_slack_msg(doc, context)
			elif self.channel == "SMS":
				self.send_sms(doc, context)
		except Exception:
			self.log_error("Failed to send Notification")


class SLSalesOrder(SalesOrder):
	"""Custom Sales Order overrides:
	- Avoid ERPNext's empty `NOT IN ()` SQL error when submitting with no items.
	- Allow saving/submitting without a Delivery Date.
	"""

	def validate_delivery_date(self):
		if self.order_type == "Sales" and not self.skip_delivery_note:
			delivery_date_list = [d.delivery_date for d in self.get("items") if d.delivery_date]
			max_delivery_date = max(delivery_date_list) if delivery_date_list else None
			if (max_delivery_date and not self.delivery_date) or (
				max_delivery_date and frappe.utils.getdate(self.delivery_date) != frappe.utils.getdate(max_delivery_date)
			):
				self.delivery_date = max_delivery_date
			if self.delivery_date:
				for d in self.get("items"):
					if not d.delivery_date:
						d.delivery_date = self.delivery_date
					if frappe.utils.getdate(self.transaction_date) > frappe.utils.getdate(d.delivery_date):
						frappe.msgprint(
							_("Expected Delivery Date should be after Sales Order Date"),
							indicator="orange",
							title=_("Invalid Delivery Date"),
							raise_exception=True,
						)
		self.validate_sales_mntc_quotation()

	def delete_removed_delivery_schedule_items(self):
		if not self.get("items"):
			frappe.db.delete("Delivery Schedule Item", {"sales_order": self.name})
			return
		super().delete_removed_delivery_schedule_items()


def changed_field_labels(doc, fieldnames):
	"""Labels of `fieldnames` whose value differs from the last saved version ([] on insert)."""
	before = doc.get_doc_before_save()
	if not before:
		return []

	def differs(df):
		old, new = before.get(df.fieldname), doc.get(df.fieldname)
		if df.fieldtype in ("Currency", "Float", "Percent", "Int", "Check"):
			return flt(old) != flt(new)  # 60000 vs 60000.0 is no change
		return (old or "") != (new or "")

	return [df.label or df.fieldname for f in fieldnames if (df := doc.meta.get_field(f)) and differs(df)]


# Caller follow-up and meeting fields change on every call and have their own
# notifications (quotation_sync_caller_assignment, comment_notify_followup).
QUOTATION_UNWATCHED = {
	"assigned_caller", "change_caller_btn", "next_follow_up_date", "follow_up_remarks",
	"previous_interactions_summary", "number_of_follow_up_calls_done", "developer_response_level",
	"meeting_done", "meeting_date", "meeting_outcome", "senior_meeting_required", "assigned_senior",
	"senior_meeting_date", "senior_meeting_notes", "meeting_approval_status", "crm_deal",
}


def quotation_notify_involved_on_change(doc, method=None):
	"""Tell the people on the deal (caller, senior, creator, assignees) what changed on the quotation."""
	from frappe.model import no_value_fields, table_fields

	watched = [
		df.fieldname for df in doc.meta.fields
		if df.fieldtype not in no_value_fields and df.fieldtype not in table_fields
		and not df.read_only and not df.hidden and df.fieldname not in QUOTATION_UNWATCHED
	]
	changed = changed_field_labels(doc, watched)
	before = doc.get_doc_before_save()
	line = lambda r: (r.item_code, flt(r.qty), flt(r.rate))
	if before and [line(r) for r in before.get("items") or []] != [line(r) for r in doc.get("items") or []]:
		changed.append(_("Items"))
	if not changed:
		return
	label = doc.customer_name or doc.party_name or doc.name
	_notify_followup_activity(
		doc,
		f"Quotation {label} changed by {frappe.utils.get_fullname(frappe.session.user)}",
		f"Quotation {doc.name} was updated. Changed: {', '.join(changed)}.",
	)


BOM_EDIT_AFTER_SUBMIT_ROLES = {"SL Manufacturing", "SL Admin", "System Manager"}


def bom_update_components_after_submit(doc, method=None):
	"""Manufacturing edits a submitted BOM's components in place (no cancel/amend).

	Re-runs ERPNext's own BOM validation so costs, exploded items and stock qty
	follow the new components; those derived fields are locked after submit, so
	the locked-field check is skipped for these roles only. Others keep Frappe's
	normal "cannot update after submit" block.
	"""
	if not BOM_EDIT_AFTER_SUBMIT_ROLES & set(frappe.get_roles()):
		return
	doc.validate()
	doc.flags.ignore_validate_update_after_submit = True


def sales_order_copy_contact(doc, method=None):
	"""Address & Contact tab shows the contact's number and email (read-only copies)."""
	doc.sl_ac_contact_number = doc.contact_mobile or doc.contact_phone
	doc.sl_ac_contact_email = doc.contact_email
