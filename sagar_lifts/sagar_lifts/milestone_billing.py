import frappe
from frappe import _
from frappe.model.mapper import map_child_doc
from frappe.utils import flt

from erpnext.selling.doctype.sales_order.sales_order import make_sales_invoice

from sagar_lifts.sagar_lifts.setup.sales_order import MILESTONE_COUNT

MILESTONES = range(1, MILESTONE_COUNT + 1)


@frappe.whitelist()
def make_milestone_invoice(sales_order: str, milestone: int):
	"""Proforma Invoice for one payment milestone of a submitted Sales Order.

	ERPNext's own Sales Order -> Sales Invoice mapping bills the whole order;
	this scales every line to the milestone's share (Advance 20%, On Delivery
	30%, ...) and returns it unsaved for Billing to review.
	"""
	milestone = int(milestone)
	if milestone not in MILESTONES:
		frappe.throw(_("Unknown milestone {0}").format(milestone))

	so = frappe.get_doc("Sales Order", sales_order)
	so.check_permission("read")
	if so.docstatus != 1:
		frappe.throw(_("Submit the Sales Order before raising its invoices."))

	name = so.get(f"milestone_{milestone}_name")
	pct = flt(so.get(f"milestone_{milestone}_percent"))
	if not pct:
		frappe.throw(_("Milestone {0} has no percentage on this order.").format(milestone))

	existing = frappe.db.get_value(
		"Sales Invoice",
		{"job_id": so.name, "docstatus": ["<", 2], "pi_type": "Proforma Invoice", "milestone_number": str(milestone)},
		"name",
	)
	if existing:
		frappe.throw(
			_("Milestone {0} ({1}) is already invoiced on {2}.").format(milestone, name, existing)
		)

	inv = make_sales_invoice(so.name)
	inv.pi_type = "Proforma Invoice"
	inv.billing_trigger_type = "Milestone"
	inv.job_id = so.name
	# milestone_number/percent drive the invoice print's milestone table (invoice_print.py)
	inv.milestone_number = str(milestone)
	inv.milestone_name = name
	inv.milestone_percent = pct
	inv.remarks = f"Milestone {milestone} — {name} ({pct:g}%) of {so.name}"
	# ERPNext's mapper only carries rows with "qty still to bill" (ordered qty
	# minus qty already billed). We bill a milestone by scaling the rate and
	# keeping the full qty, so after the first milestone is submitted that is 0
	# and later milestones came back with no usable rows at all. Take the header
	# from the mapper but rebuild every row from the Sales Order line itself.
	inv.set("items", [])
	for row in so.items:
		item = map_child_doc(
			row,
			inv,
			{"doctype": "Sales Invoice Item", "field_map": {"name": "so_detail", "parent": "sales_order"}},
			so,
		)
		item.qty = row.qty
		item.rate = item.price_list_rate = flt(row.rate * pct / 100, item.precision("rate"))
		item.discount_percentage = item.discount_amount = 0
	# Orders are normally item-less (value lives in Contract Value): bill one
	# lift-model line at Contract Value x milestone %.
	if not so.items and so.lift_model:
		amount = flt(flt(so.contract_value) * pct / 100, 2)
		inv.append("items", {
			"item_code": so.lift_model, "qty": 1, "rate": amount, "price_list_rate": amount,
			"description": f"{name} ({pct:g}%) — {so.name}",
		})
	# Rows built by hand don't carry the item defaults the mapper's own pass
	# filled in (income/expense account, cost centre, description...). Fill
	# them the way ERPNext does, then fall back to the company defaults.
	inv.run_method("set_missing_values")
	company = frappe.get_cached_doc("Company", inv.company)
	for item in inv.items:
		item.income_account = item.income_account or company.default_income_account
		item.expense_account = item.expense_account or company.default_expense_account
		item.cost_center = item.cost_center or company.cost_center
	inv.run_method("calculate_taxes_and_totals")
	return inv


CONFIRM_ORDER_ROLES = ("SL Sales Admin", "SL Billing", "SL Manufacturing", "SL Admin", "System Manager")


@frappe.whitelist()
def confirm_order(sales_order: str):
	"""Submit a draft Sales Order straight into Active.

	The order workflow has no screen action for submitting a draft (see the
	Draft state in setup/deployment_workflow.py); this is the same step as a
	plain Submit, limited to the teams that confirm orders.
	"""
	frappe.only_for(CONFIRM_ORDER_ROLES)
	so = frappe.get_doc("Sales Order", sales_order)
	so.check_permission("submit")
	if so.docstatus != 0:
		frappe.throw(_("{0} is already submitted.").format(so.name))
	so.deployment_status = "Active"
	so.submit()
	return so.name


MILESTONE_TABLE = """
<table class="table table-bordered table-condensed" style="margin:0">
<thead><tr><th>#</th><th>{{ _("Milestone") }}</th><th class="text-right">%</th>
<th class="text-right">{{ _("Amount") }}</th><th>{{ _("Trigger") }}</th><th>{{ _("Status") }}</th><th>{{ _("Invoices") }}</th></tr></thead>
<tbody>{% for m in rows %}<tr{% if m.n == current %} style="font-weight:600;background:var(--yellow-highlight-bg, #fff8dd)"{% endif %}>
<td>{{ m.n }}</td><td>{{ m.name }}</td><td class="text-right">{{ "%g"|format(m.percent) }}</td>
<td class="text-right">{{ frappe.format(m.amount, {"fieldtype": "Currency"}) }}</td><td>{{ m.trigger or "" }}</td><td>{{ m.status or "Pending" }}</td>
<td>{% for i in m.invoices %}<a href="/app/sales-invoice/{{ i.name }}">{{ i.name }}</a> ({{ i.status }}){% if not loop.last %}<br>{% endif %}{% else %}—{% endfor %}</td>
</tr>{% endfor %}</tbody></table>"""


@frappe.whitelist()
def milestone_summary(sales_order: str, current: int | None = None) -> str:
	"""The order's payment milestones with what is already invoiced against each,
	shown to whoever raises an invoice (on the Sales Order and the Sales Invoice)."""
	so = frappe.get_doc("Sales Order", sales_order)
	so.check_permission("read")
	invoices = frappe.get_all(
		"Sales Invoice",
		filters={"job_id": so.name, "docstatus": ("<", 2), "milestone_number": ("is", "set")},
		fields=["name", "status", "milestone_number"],
		order_by="creation",
	)
	rows = []
	for n in MILESTONES:
		pct = flt(so.get(f"milestone_{n}_percent"))
		if not (so.get(f"milestone_{n}_name") or pct):
			continue
		rows.append(frappe._dict(
			n=n,
			name=so.get(f"milestone_{n}_name"),
			percent=pct,
			amount=flt(so.grand_total or so.get("contract_total_with_tax") or so.get("contract_value")) * pct / 100,
			trigger=so.get(f"milestone_{n}_trigger_event"),
			status=so.get(f"milestone_{n}_status"),
			invoices=[i for i in invoices if i.milestone_number == str(n)],
		))
	if not rows:
		return ""
	return frappe.render_template(MILESTONE_TABLE, {"rows": rows, "current": frappe.utils.cint(current)})


def milestone_status_updates(so) -> dict:
	"""Milestone N Status / PI Number derived from the order's submitted invoices.

	PI Raised -> TI Issued (a TI on the milestone, or raised against its PI) ->
	Paid (any of them fully paid). "Bill Requested" has no invoice behind it, so
	it is only kept while the milestone has none.
	"""
	invoices = frappe.get_all(
		"Sales Invoice",
		filters={"job_id": so.name, "docstatus": 1},
		fields=["name", "pi_type", "milestone_number", "original_pi_number", "outstanding_amount"],
		order_by="creation",
	)
	updates = {}
	for n in MILESTONES:
		if not (so.get(f"milestone_{n}_name") or flt(so.get(f"milestone_{n}_percent"))):
			continue
		pis = [i for i in invoices if i.pi_type == "Proforma Invoice" and i.milestone_number == str(n)]
		pi_names = {i.name for i in pis}
		tis = [
			i for i in invoices
			if i.pi_type == "Tax Invoice" and (i.milestone_number == str(n) or i.original_pi_number in pi_names)
		]
		current = so.get(f"milestone_{n}_status")
		if any(flt(i.outstanding_amount) <= 0 for i in pis + tis):
			status = "Paid"
		elif tis:
			status = "TI Issued"
		elif pis:
			status = "PI Raised"
		else:
			status = "Bill Requested" if current == "Bill Requested" else "Pending"
		updates[f"milestone_{n}_status"] = status
		updates[f"milestone_{n}_pi_number"] = pis[0].name if pis else ""
	return updates


def sales_order_sync_milestone_status(doc, method=None):
	doc.update(milestone_status_updates(doc))


def _sync_order(sales_order):
	if sales_order and frappe.db.exists("Sales Order", sales_order):
		so = frappe.get_doc("Sales Order", sales_order)
		frappe.db.set_value("Sales Order", so.name, milestone_status_updates(so), update_modified=False)


def sales_invoice_sync_milestone_status(doc, method=None):
	_sync_order(doc.job_id)


def payment_entry_sync_milestone_status(doc, method=None):
	# A payment changes the invoice's outstanding without saving the invoice.
	for ref in doc.references:
		if ref.reference_doctype == "Sales Invoice":
			_sync_order(frappe.db.get_value("Sales Invoice", ref.reference_name, "job_id"))
