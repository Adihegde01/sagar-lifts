"""Process Lock-In automations (rows 3, 7, 9, 11-15, 24, 26).

Each one creates a *draft* for a person to review (PI, Material Request,
Maintenance Schedule, ToDo) and tells them — nothing here submits money
documents on its own.
"""

import frappe
from frappe import _
from frappe.utils import add_days, add_months, flt, getdate, today
from frappe.utils.user import get_users_with_role

from sagar_lifts.sagar_lifts.amc_calendar import get_last_completed_quarter, get_quarter, get_quarter_end, get_quarter_start
from sagar_lifts.sagar_lifts.doc_events import _send_system_and_email_notification


def _users(role):
	return sorted(u for u in get_users_with_role(role) if u != "Administrator")


def _notify(roles, subject, doctype, name, extra_users=()):
	users = [u for r in roles for u in _users(r)] + [u for u in extra_users if u]
	_send_system_and_email_notification(users, subject, subject, doctype, name)


def _comment(doctype, name, text):
	frappe.get_doc(doctype, name).add_comment("Info", text)


# --- Draft Proforma Invoice ------------------------------------------------


def _draft_pi(so, trigger, rows, remarks, **fields):
	"""Draft PI for a job; rows = [(item_code, qty, rate, description)]."""
	inv = frappe.new_doc("Sales Invoice")
	inv.update({
		"customer": so.customer,
		"company": so.company,
		"job_id": so.name,
		"pi_type": "Proforma Invoice",
		"billing_trigger_type": trigger,
		"remarks": remarks,
		**fields,
	})
	for item_code, qty, rate, description in rows:
		inv.append("items", {"item_code": item_code, "qty": qty, "rate": rate, "price_list_rate": rate, "description": description})
	inv.run_method("set_missing_values")
	company = frappe.get_cached_doc("Company", inv.company)
	for item in inv.items:
		item.rate = item.price_list_rate = flt(item.price_list_rate)
		item.income_account = item.income_account or company.default_income_account
		item.cost_center = item.cost_center or company.cost_center
	inv.run_method("calculate_taxes_and_totals")
	inv.flags.ignore_mandatory = True
	inv.insert(ignore_permissions=True)
	_notify(["SL Billing"], f"Draft PI {inv.name} created — {trigger} — {so.name}", "Sales Invoice", inv.name)
	return inv


# --- Row 3: BOM checked against stock -> purchase request -> BOM submitted --


def _bom_shortfall(doc):
	"""Stock items the BOM is short of: {item_code: (short qty, stock uom)}.
	# ponytail: counts all stock on hand, even if another job's BOM needs it too;
	# reserve stock per job if two jobs start competing for the same items.
	"""
	needed, uom = {}, {}
	for row in doc.items:
		if frappe.get_cached_value("Item", row.item_code, "is_stock_item"):
			needed[row.item_code] = needed.get(row.item_code, 0) + (flt(row.stock_qty) or flt(row.qty) * (flt(row.conversion_factor) or 1))
			uom[row.item_code] = row.stock_uom
	stock = _stock_on_hand(list(needed))
	return {
		code: (flt(qty - max(stock[code], 0), 3), uom[code])
		for code, qty in needed.items() if flt(qty - max(stock[code], 0), 3) > 0
	}


def bom_require_stock(doc, method=None):
	"""A job's BOM can't be submitted while any item is short (client 2027-01):
	Manufacturing requests the material first. Model templates have no job."""
	if not doc.get("job_id"):
		return
	short = _bom_shortfall(doc)
	if not short:
		return
	lines = "".join(
		f"<li>{frappe.utils.escape_html(code)} — {qty:g} {uom or ''}</li>" for code, (qty, uom) in list(short.items())[:15]
	)
	more = f"<p>+ {len(short) - 15} more</p>" if len(short) > 15 else ""
	frappe.throw(
		_("{0} item(s) are not in stock, so this BOM can't be submitted yet. Use <b>Request Material</b>, then submit once the material is received.").format(len(short))
		+ f"<ul>{lines}</ul>{more}",
		title=_("Items not in stock"),
	)


@frappe.whitelist(methods=["POST"])
def request_bom_material(bom):
	"""Draft purchase request for what a draft job BOM is short of, less what was
	already requested for it and not yet received."""
	doc = frappe.get_doc("BOM", bom)
	doc.check_permission("write")
	if doc.docstatus != 0 or not doc.get("job_id"):
		frappe.throw(_("Material is requested from a job's draft BOM only"))
	pending = dict(frappe.db.sql(
		"""select i.item_code, sum(greatest(i.stock_qty - i.received_qty, 0))
		from `tabMaterial Request Item` i join `tabMaterial Request` m on m.name = i.parent
		where i.bom_no = %s and m.docstatus < 2 and m.status != 'Stopped' group by i.item_code""",
		doc.name,
	))
	rows = []
	for code, (qty, uom) in _bom_shortfall(doc).items():
		qty = flt(qty - flt(pending.get(code)), 3)
		if qty > 0:
			rows.append((code, qty, uom))
	if not rows:
		return None
	# Stock Settings.default_warehouse isn't on every ERPNext version (UAT lacks it):
	# read it softly, then fall back to the company's Stores warehouse.
	default_wh = frappe.get_cached_doc("Stock Settings").get("default_warehouse") or frappe.db.get_value(
		"Warehouse", {"company": doc.company, "is_group": 0, "warehouse_name": "Stores"}
	) or frappe.db.get_value("Warehouse", {"company": doc.company, "is_group": 0})
	mr = frappe.new_doc("Material Request")
	mr.update({
		"job_id": doc.job_id,
		"job_name": frappe.db.get_value("Sales Order", doc.job_id, "job_name"),
		"material_request_type": "Purchase",
		"company": doc.company,
		"schedule_date": add_days(today(), 7),
		"set_warehouse": default_wh,
	})
	for code, qty, uom in rows:
		mr.append("items", {
			"item_code": code,
			"qty": qty,
			"uom": uom,
			"schedule_date": mr.schedule_date,
			"warehouse": default_wh,
			"bom_no": doc.name,
		})
	mr.insert(ignore_permissions=True)
	mr.add_comment("Info", _("Shortfall for BOM {0} ({1})").format(doc.name, doc.job_id))
	_notify(["SL Stores", "SL Admin"], f"Material Request {mr.name} — {doc.job_id} ({mr.job_name or ''}) — stock short for BOM {doc.name}", "Material Request", mr.name)
	return {"name": mr.name, "items": len(rows)}


def material_request_submitted_alert(doc, method=None):
	"""Request approved: Stores raises the PO; whoever asked for it is told too.
	Low-stock reorder requests have their own alert."""
	if doc.material_request_type != "Purchase" or doc.get("auto_created_via_reorder"):
		return
	requester = doc.owner if doc.owner not in ("Administrator", frappe.session.user) else None
	job = f" — {doc.job_id}" if doc.get("job_id") else ""
	_notify(["SL Stores"], f"Material Request {doc.name} approved{job} — raise the Purchase Order ({len(doc.items)} item(s))",
		"Material Request", doc.name, extra_users=[requester])


# --- Row 7: Signed challan returned -> order moves to Installation ---------


def delivery_note_signed_challan(doc, method=None):
	# Installation starts once everything on the BOM is sent and every challan is signed.
	if not (doc.job_id and doc.signed_challan_received and doc.has_value_changed("signed_challan_received")):
		return
	if frappe.db.get_value("Sales Order", doc.job_id, "deployment_status") != "Dispatched":
		return
	if not _job_fully_dispatched_and_signed(doc.job_id):
		return
	frappe.db.set_value("Sales Order", doc.job_id, {
		"deployment_status": "Installation",
		"status_last_updated": today(),
		"status_updated_by": frappe.session.user,
	})
	_comment("Sales Order", doc.job_id, _("Moved to Installation — all material sent and every challan signed (last: {0})").format(doc.name))


# --- Row 9: Handover -> Handover PI + Maintenance Schedule -----------------


def sales_order_on_handover(doc, method=None):
	if doc.deployment_status != "Handed Over" or not doc.has_value_changed("deployment_status"):
		return
	_raise_handover_pi(doc)
	_create_maintenance_schedule(doc)


def _raise_handover_pi(so):
	_raise_milestone_pi(so, "handover")


def _raise_milestone_pi(so, keyword, notify=True):
	"""Draft PI for the order's milestone whose name contains `keyword` — once."""
	from sagar_lifts.sagar_lifts.milestone_billing import MILESTONES, make_milestone_invoice

	for n in MILESTONES:
		if keyword not in (so.get(f"milestone_{n}_name") or "").lower() or not flt(so.get(f"milestone_{n}_percent")):
			continue
		if frappe.db.exists("Sales Invoice", {"job_id": so.name, "docstatus": ["<", 2], "milestone_number": str(n)}):
			return None
		inv = make_milestone_invoice(so.name, n)
		inv.flags.ignore_mandatory = True
		inv.insert(ignore_permissions=True)
		if notify:
			_notify(["SL Billing"], f"Draft {so.get(f'milestone_{n}_name')} PI {inv.name} created — {so.name}", "Sales Invoice", inv.name)
		return inv
	return None


# --- Order confirmed: Advance PI + production order (Lock-In rows 1-2) -----


def sales_order_on_confirm(doc, method=None):
	# Advance billing trigger: Advance % x Contract Value + GST, as a draft PI.
	pi = _raise_milestone_pi(doc, "advance", notify=False)
	# Production order (the job's BOM) for New Install only, copied from the
	# model's template BOM. No template -> no empty shell; Manufacturing uses Create BOM.
	from sagar_lifts.sagar_lifts.doc_events import PRODUCTION_LIFT_TYPES

	if doc.lift_type in PRODUCTION_LIFT_TYPES and doc.lift_model and frappe.db.get_value(
		"BOM", {"item": doc.lift_model, "is_default": 1, "docstatus": 1}
	):
		from sagar_lifts.sagar_lifts.doc_events import sales_order_create_bom_skeleton

		sales_order_create_bom_skeleton(doc)
	# Bell alerts from code, not Notification docs: a Notification sends its email
	# first, and when that fails (no outgoing email account) the bell alert is lost.
	job = doc.job_name or doc.customer_name
	_notify(["SL Billing"], f"New Order Confirmed — {doc.name} ({job}) — "
		+ (f"Advance PI {pi.name} drafted, review and submit" if pi else "raise the Advance PI"), "Sales Order", doc.name)
	bom = frappe.db.get_value("Sales Order", doc.name, "job_bom")
	_notify(["SL Manufacturing"], f"New Order Confirmed — {doc.name} ({job}) — {doc.lift_model or doc.lift_type or ''}"
		+ (f" — Job BOM {bom} drafted, review it" if bom else " — use Create BOM on the order" if doc.lift_type in PRODUCTION_LIFT_TYPES else ""),
		"Sales Order", doc.name)


def _create_maintenance_schedule(so):
	if not so.lift_model or frappe.db.exists("Maintenance Schedule", {"job_id": so.name, "docstatus": ["<", 2]}):
		return
	start = getdate(so.handover_date or today())
	end = add_days(add_months(start, 12), -1)  # a year of monthly PM visits
	ms = frappe.new_doc("Maintenance Schedule")
	ms.update({"customer": so.customer, "company": so.company, "transaction_date": today(), "job_id": so.name})
	ms.append("items", {
		"item_code": so.lift_model,
		"start_date": start,
		"end_date": end,
		"periodicity": "Monthly",
		"no_of_visits": 12,
		"sales_order": so.name,
	})
	ms.flags.ignore_mandatory = True
	ms.insert(ignore_permissions=True)
	# Service Manager assigns the technician (Sales Person) per visit, then submits.
	_notify(["SL Service Manager"], f"PM schedule {ms.name} drafted for {so.name} — assign technician and submit",
		"Maintenance Schedule", ms.name)


# --- Rows 11-13: AMC start and quarterly AMC billing -----------------------


def raise_amc_quarter_pi(so, date):
	"""Draft AMC PI for the FY quarter containing `date` — once per quarter."""
	q_start, q_end = get_quarter_start(date), get_quarter_end(date)
	start = max(q_start, getdate(so.amc_start_date or q_start))
	end = min(q_end, getdate(so.amc_end_date)) if so.amc_end_date else q_end
	if start > end or frappe.db.exists("Sales Invoice", {
		"job_id": so.name, "billing_trigger_type": "AMC Quarterly", "docstatus": ["<", 2],
		"amc_period_from": ["between", [q_start, q_end]],
	}):
		return None
	months = (end.year - start.year) * 12 + end.month - start.month + 1
	rate = flt(so.monthly_amc_rate)
	return _draft_pi(
		so, "AMC Quarterly",
		[("AMC Quarterly Charges", months, rate, f"AMC {get_quarter(start)} {start} to {end} — {so.name}")],
		f"AMC {get_quarter(start)}: {start} to {end}",
		amc_period_from=start, amc_period_to=end, amc_monthly_rate=rate,
	)


def start_amc_after_free_period():
	"""Daily: free period over -> order to AMC + first quarter's PI."""
	for name in frappe.get_all("Sales Order", filters={
		"docstatus": 1, "deployment_status": "Handed Over", "amc_start_date": ["<=", today()],
	}, pluck="name"):
		frappe.db.set_value("Sales Order", name, {
			"deployment_status": "AMC", "amc_active": 1,
			"status_last_updated": today(), "status_updated_by": "Administrator",
		})
		_comment("Sales Order", name, _("AMC started — free maintenance period ended"))
		raise_amc_quarter_pi(frappe.get_doc("Sales Order", name), today())


def maintenance_visit_last_pm_of_quarter(doc, method=None):
	if doc.visit_type != "Preventive Maintenance" or not doc.job_id or doc.pm_month != "Month 3":
		return
	so = frappe.get_doc("Sales Order", doc.job_id)
	if so.deployment_status == "AMC":
		raise_amc_quarter_pi(so, doc.mntc_date)


def amc_quarter_end():
	"""Daily, acts on the first day of a quarter: bill the quarter just ended
	(if the last PM didn't already) and flag orders whose last PM was missed.

	ponytail: only the first day of the quarter — if the scheduler is down that
	day, run this by hand from the console.
	"""
	if getdate(today()) != get_quarter_start(today()):
		return
	q_end = get_last_completed_quarter(getdate(today()))[1]
	last_month_start = getdate(q_end).replace(day=1)
	for so in frappe.get_all("Sales Order", filters={"docstatus": 1, "deployment_status": "AMC"}, pluck="name"):
		so = frappe.get_doc("Sales Order", so)
		raise_amc_quarter_pi(so, q_end)
		if not frappe.db.exists("Maintenance Visit", {
			"job_id": so.name, "visit_type": "Preventive Maintenance", "docstatus": 1,
			"mntc_date": ["between", [last_month_start, q_end]],
		}):
			frappe.db.set_value("Sales Order", so.name, {"pm_visit_overdue": 1, "pm_compliance_status": "Overdue"})
			_comment("Sales Order", so.name, _("Missed PM — no visit in the last month of {0}").format(get_quarter(q_end)))
			_notify(["SL Service Manager"], f"Missed PM — {so.name} ({get_quarter(q_end)})", "Sales Order", so.name,
				extra_users=[so.assigned_technician])


# --- Row 15: Spares used -> spare parts PI ----------------------------------

SPARE_PARTS_ITEM = "Spare Parts"


def maintenance_visit_bill_spares(doc, method=None):
	if doc.spares_used != "Spares Used" or not doc.job_id:
		return
	rows = []
	for i in (1, 2, 3):
		name, qty, source = doc.get(f"spare_part_{i}_name"), flt(doc.get(f"spare_part_{i}_qty")), doc.get(f"spare_part_{i}_source")
		if name and source != "Warranty Replacement":
			rows.append((SPARE_PARTS_ITEM, qty or 1, 0, name))
	if not rows:
		return
	# Total spares cost goes on the first line; Billing splits/adjusts rates.
	first = rows[0]
	rows[0] = (first[0], first[1], flt(doc.total_spares_cost) / first[1] if doc.total_spares_cost else 0, first[3])
	_draft_pi(frappe.get_doc("Sales Order", doc.job_id), "Spare Parts", rows, f"Spares used on {doc.name}")


def ensure_spare_parts_item():
	if frappe.db.exists("Item", SPARE_PARTS_ITEM):
		return
	# Same group / HSN as the other billing-only item (India Compliance needs HSN).
	like = frappe.db.get_value("Item", "AMC Quarterly Charges", ["item_group", "gst_hsn_code"], as_dict=True) or {}
	frappe.get_doc({
		"doctype": "Item", "item_code": SPARE_PARTS_ITEM, "item_name": SPARE_PARTS_ITEM,
		"item_group": like.get("item_group") or "Services", "gst_hsn_code": like.get("gst_hsn_code"),
		"stock_uom": "Nos", "is_stock_item": 0,
	}).insert(ignore_permissions=True)


# --- Row 24: next PI raised while previous unpaid -> audit log -------------


def sales_invoice_log_previous_unpaid(doc, method=None):
	unpaid = frappe.get_all("Sales Invoice", filters={
		"job_id": doc.job_id, "docstatus": 1, "outstanding_amount": [">", 0], "name": ["!=", doc.name],
	}, pluck="name") if doc.job_id else []
	if unpaid:
		doc.add_comment("Info", _("Raised by {0} while earlier invoices were unpaid: {1}").format(
			frappe.session.user, ", ".join(unpaid)))


# --- Row 26: contractor bill approved -> payment task for Billing ----------


def purchase_invoice_payment_task(doc, method=None):
	if doc.bill_type != "Contractor" or not doc.approved_by_manufacturing or not doc.has_value_changed("approved_by_manufacturing"):
		return
	from frappe.desk.form.assign_to import _add as assign

	users = _users("SL Billing")
	if users:
		assign({
			"assign_to": users, "doctype": "Purchase Invoice", "name": doc.name,
			"description": f"Pay contractor bill {doc.name} — {doc.supplier_name or doc.supplier} — {doc.get('job_id') or ''}",
		}, ignore_permissions=True)


def bom_before_validate(doc, method=None):
	# Cost Allocation is hidden on the form, so its default reaches the server as
	# the string "100" and ERPNext's cost maths fails on it.
	doc.cost_allocation_per = flt(doc.cost_allocation_per) or 100
	# A job's BOM is never the model's template.
	if doc.get("job_id"):
		doc.is_default = 0


@frappe.whitelist()
def bom_stock(item_codes):
	"""Qty in stock (all warehouses) per item, for the BOM's green/red dots."""
	frappe.has_permission("BOM", "read", throw=True)
	return _stock_on_hand(frappe.parse_json(item_codes) or [])


def _stock_on_hand(item_codes):
	if not item_codes:
		return {}
	rows = frappe.db.sql(
		"select item_code, sum(actual_qty) from tabBin where item_code in %s group by item_code", [tuple(item_codes)]
	)
	return {code: 0 for code in item_codes} | {code: flt(qty) for code, qty in rows}


def ensure_reorder_on():
	"""Lock-In row 4: ERPNext raises a purchase request when stock drops below an
	item's re-order level — keep that switched on (Stock Settings > Auto Indent)."""
	frappe.db.set_single_value("Stock Settings", "auto_indent", 1)


def delivery_note_require_advance(doc, method=None):
	"""Lock-In: no dispatch until the advance is received (or Management's
	dispatch override is approved) — same rule as the order's Mark Dispatched."""
	if doc.is_return or not doc.get("job_id"):
		return
	so = frappe.db.get_value("Sales Order", doc.job_id, ["advance_received", "dispatch_override_approved"], as_dict=True)
	if so and not (so.advance_received or so.dispatch_override_approved):
		frappe.throw(_("Advance payment for {0} is not received yet — material can't be dispatched until it is (or Management approves the dispatch override on the order).").format(doc.job_id),
			title=_("Advance not received"))


def bom_unlink_from_order(doc, method=None):
	"""Deleting a job BOM: clear it from the order's Job BOM first, or the
	order's link blocks the delete (Create BOM on the order makes a new one)."""
	frappe.db.set_value("Sales Order", {"job_bom": doc.name}, "job_bom", None, update_modified=False)


def bom_before_cancel(doc, method=None):
	"""Cancelling a job BOM must never touch its order: skip the Sales Order
	back-link (its Job BOM field) — otherwise Frappe offers "Cancel All",
	which would cancel the order too."""
	doc.ignore_linked_doctypes = (*(doc.get("ignore_linked_doctypes") or ()), "Sales Order")


def bom_set_order_job_bom(doc, method=None):
	"""The order's Job BOM follows the job's current BOM (e.g. after amend)."""
	if doc.get("job_id"):
		frappe.db.set_value("Sales Order", doc.job_id, "job_bom", doc.name, update_modified=False)


# --- Several challans per job BOM (SL Dispatch) ----------------------------


def _dispatch_lines(job_id, exclude=None):
	"""Per BOM item (stock UOM): BOM qty, sent on the job's submitted challans
	(returns count back), balance. None when the job has no BOM."""
	bom_name = frappe.db.get_value("Sales Order", job_id, "job_bom")
	if not bom_name:
		return None
	bom = frappe.get_doc("BOM", bom_name)
	sent = dict(frappe.db.sql(
		"""select i.item_code, sum(i.stock_qty) from `tabDelivery Note Item` i
		join `tabDelivery Note` d on d.name = i.parent
		where d.job_id = %s and d.docstatus = 1 and d.name != %s group by i.item_code""",
		(job_id, exclude or ""),
	))
	per_lift = flt(bom.quantity) or 1
	lines = {}
	for r in bom.items:  # the same item may sit on two BOM lines
		line = lines.setdefault(r.item_code, {"item_code": r.item_code, "uom": r.uom,
			"conversion_factor": flt(r.conversion_factor) or 1, "bom_qty": 0})
		line["bom_qty"] += flt(r.stock_qty) / per_lift
	for line in lines.values():
		line["sent"] = flt(sent.get(line["item_code"]))
		line["balance"] = max(line["bom_qty"] - line["sent"], 0)
	return {"bom": bom.name, "lines": list(lines.values())}


@frappe.whitelist()
def bom_balance_for_challan(job_id, exclude=None):
	"""Rows for a new challan: what of the job's BOM is still to be sent."""
	frappe.has_permission("Delivery Note", "create", throw=True)
	d = _dispatch_lines(job_id, exclude)
	if not d:
		return {}
	rows = [{"item_code": l["item_code"], "qty": l["balance"] / l["conversion_factor"],
		"uom": l["uom"], "conversion_factor": l["conversion_factor"]} for l in d["lines"] if l["balance"] > 0]
	return {"bom": d["bom"], "rows": rows}


@frappe.whitelist()
def job_dispatch_status(job_id):
	"""BOM qty / sent / balance per item, shown on the Sales Order."""
	frappe.has_permission("Sales Order", "read", doc=job_id, throw=True)
	return _dispatch_lines(job_id)


def delivery_note_check_bom_qty(doc, method=None):
	"""A challan can't take an item past its BOM quantity (items not on the BOM
	are allowed)."""
	if doc.is_return or not doc.get("job_id"):
		return
	d = _dispatch_lines(doc.job_id, exclude=doc.name)
	if not d:
		return
	on_this = {}
	for row in doc.items:
		on_this[row.item_code] = on_this.get(row.item_code, 0) + flt(row.stock_qty or flt(row.qty) * (flt(row.conversion_factor) or 1))
	over = [
		_("{0}: {1} on this challan, only {2} left of {3} on BOM {4}").format(
			l["item_code"], on_this[l["item_code"]], l["balance"], l["bom_qty"], d["bom"])
		for l in d["lines"] if on_this.get(l["item_code"], 0) > l["balance"] + 1e-6
	]
	if over:
		frappe.throw("<br>".join(over), title=_("More than the BOM quantity"))


def _job_fully_dispatched_and_signed(job_id):
	d = _dispatch_lines(job_id)
	if d and any(l["balance"] > 1e-6 for l in d["lines"]):
		return False
	return not frappe.db.exists("Delivery Note", {"job_id": job_id, "docstatus": 1, "is_return": 0, "signed_challan_received": 0})


def delivery_note_billing_alert_once(doc, method=None):
	"""Billing's "raise On Delivery PI" alert: once per job — on its first challan."""
	if doc.is_return:
		return
	if doc.get("job_id") and frappe.db.count("Delivery Note", {"job_id": doc.job_id, "docstatus": 1, "is_return": 0}) > 1:
		return
	_notify(["SL Billing"], f"Material Dispatched — Raise On Delivery PI — {doc.get('job_id') or doc.name} ({doc.name})", "Delivery Note", doc.name)


# --- E-way bill on challans: Accounts decides (Lock-In) ----------------------

EWAY_BILL_DECIDERS = {"SL Billing", "SL Admin", "System Manager"}


def _eway_threshold():
	return flt(frappe.get_cached_doc("GST Settings").get("e_waybill_threshold")) or 50000


def delivery_note_eway_bill(doc, method=None):
	"""validate: only Accounts sets the decision; the Required tick follows it."""
	if doc.has_value_changed("eway_bill_decision") and (doc.eway_bill_decision or not doc.is_new()):
		if not EWAY_BILL_DECIDERS & set(frappe.get_roles()):
			frappe.throw(_("Only the Accounts team (SL Billing) can decide whether an E-Way Bill is needed."),
				frappe.PermissionError)
	doc.eway_bill_required = 1 if doc.eway_bill_decision == "Required" else 0


def delivery_note_eway_bill_before_submit(doc, method=None):
	if doc.is_return or flt(doc.base_grand_total) < _eway_threshold():
		return
	if not doc.eway_bill_decision:
		frappe.throw(_("Challan value {0} is at or above the e-way bill threshold ({1}). The Accounts team must set the E-Way Bill Decision before it is dispatched.").format(
			frappe.format_value(doc.base_grand_total, {"fieldtype": "Currency"}), frappe.format_value(_eway_threshold(), {"fieldtype": "Currency"})),
			title=_("E-Way Bill decision needed"))
	if doc.eway_bill_decision == "Required" and not (doc.eway_bill_number or doc.get("ewaybill")):
		frappe.throw(_("Accounts marked an E-Way Bill as required — enter the E-Way Bill Number before dispatch."),
			title=_("E-Way Bill missing"))


def delivery_note_eway_bill_alert(doc, method=None):
	"""on_update: tell Accounts when a challan needs their e-way bill decision."""
	if doc.docstatus or doc.is_return or doc.eway_bill_decision or flt(doc.base_grand_total) < _eway_threshold():
		return
	if not (doc.flags.in_insert or doc.has_value_changed("base_grand_total")):
		return
	_notify(["SL Billing"], f"E-Way Bill decision needed — challan {doc.name} ({doc.get('job_id') or doc.customer_name}), value {frappe.format_value(doc.base_grand_total, {'fieldtype': 'Currency'})}",
		"Delivery Note", doc.name)


# --- Signed challan return (Lock-In): Dispatch uploads it from site ---------

SIGNED_CHALLAN_ROLES = {"SL Dispatch", "SL Admin", "System Manager"}


def delivery_note_signed_challan_check(doc, method=None):
	"""Signed Challan Received needs the uploaded signed copy, the delivery
	executive and the date, and is ticked by Dispatch. The order moves to
	Installation only when every challan is signed (delivery_note_signed_challan)."""
	if not (doc.signed_challan_received and doc.has_value_changed("signed_challan_received")):
		return
	if not SIGNED_CHALLAN_ROLES & set(frappe.get_roles()):
		frappe.throw(_("Only the Dispatch team can mark a signed challan as received."), frappe.PermissionError)
	missing = [label for field, label in (("signed_challan_copy", _("Signed Challan (Upload)")),
		("delivery_executive", _("Delivery Executive")), ("signed_challan_date", _("Signed Challan Received Date")))
		if not doc.get(field)]
	if missing:
		frappe.throw(_("Before marking the signed challan received, fill in: {0}").format(", ".join(missing)),
			title=_("Signed challan incomplete"))
	doc.signed_challan_scanned = 1


# --- Purchase Order approval + material receipt alerts ---------------------


def purchase_order_approval_alerts(doc, method=None):
	"""PO sent for approval -> SL Admin approves; approved -> Stores sends it."""
	if not doc.has_value_changed("po_approval_status"):
		return
	what = f"{doc.name} — {doc.supplier_name or doc.supplier}, {frappe.format_value(doc.grand_total, {'fieldtype': 'Currency'})}"
	if doc.po_approval_status == "Pending Approval":
		_notify(["SL Admin"], f"Purchase Order waiting for your approval — {what}", "Purchase Order", doc.name)
	elif doc.po_approval_status == "Approved":
		_notify(["SL Stores"], f"Purchase Order approved — send it to the supplier — {what}", "Purchase Order", doc.name)


def purchase_receipt_material_received(doc, method=None):
	"""Material received against a job's purchase request -> tell Manufacturing,
	and whether the job BOM is now fully in stock (it can't be submitted before)."""
	requests = {i.material_request for i in doc.items if i.get("material_request")}
	jobs = {j for j in (frappe.db.get_value("Material Request", r, "job_id") for r in requests) if j}
	if doc.get("job_id"):  # GRN's own Job ID (from its Purchase Order)
		jobs.add(doc.job_id)
	for job in jobs:
		bom = frappe.db.get_value("Sales Order", job, "job_bom")
		state = ""
		if bom and frappe.db.get_value("BOM", bom, "docstatus") == 0:
			short = _bom_shortfall(frappe.get_doc("BOM", bom))
			state = (f" — {len(short)} item(s) on BOM {bom} still short" if short
				else f" — everything on BOM {bom} is in stock, submit the BOM")
		_notify(["SL Manufacturing"], f"Material received — {job} ({frappe.db.get_value('Sales Order', job, 'job_name') or ''}) — GRN {doc.name}{state}",
			"BOM" if bom else "Sales Order", bom or job)
