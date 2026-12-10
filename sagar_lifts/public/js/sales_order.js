// Billing raises each payment milestone (Advance, On Delivery, Handover...)
// as a Proforma Invoice cut to that milestone's share of the order, instead
// of ERPNext's "bill the whole order" Create -> Sales Invoice.
const SL_CONFIRM_ROLES = ["SL Sales Admin", "SL Billing", "SL Manufacturing", "SL Admin", "System Manager"];

function render_incentive_tab(frm) {
	const $wrap = frm.fields_dict.sl_incentive_html?.$wrapper;
	if (!$wrap) return;
	if (frm.is_new() && !frm.doc.quotation_reference) {
		$wrap.html(`<div class="text-muted">${__("Save the Sales Order to view linked incentive details.")}</div>`);
		return;
	}
	frappe
		.call("sagar_lifts.sagar_lifts.doc_events.get_sales_order_incentive_details", {
			sales_order: frm.is_new() ? "" : frm.doc.name,
			quotation: frm.doc.quotation_reference || "",
		})
		.then(({ message }) => {
			if (!message?.quotation) {
				$wrap.html(`<div class="text-muted">${__("No Quotation is linked to this Sales Order.")}</div>`);
				return;
			}
			if (!message.is_won) {
				$wrap.html(
					`<div class="text-muted">${__("Incentive details will appear once Quotation {0} is marked as Won.", [
						frappe.utils.escape_html(message.quotation),
					])}</div>`
				);
				return;
			}
			const r = message.record;
			if (!r) {
				$wrap.html(
					`<div class="text-muted">${__("Quotation {0} is {1}, but no SL Incentive Record has been created yet.", [
						`<a href="/desk/quotation/${encodeURIComponent(message.quotation)}">${frappe.utils.escape_html(
							message.quotation
						)}</a>`,
						frappe.utils.escape_html(message.quotation_status || "Won"),
					])}</div>`
				);
				return;
			}

			const roles = [
				["Scouter", r.scouter_involved, r.scouter_name, r.scouter_share, r.scouter_share_percent],
				["Caller", r.caller_involved, r.caller_name, r.caller_share, r.caller_share_percent],
				["Senior", r.senior_involved, r.senior_name, r.senior_share, r.senior_share_percent],
				["Admin", r.admin_involved, r.admin_name, r.admin_share, r.admin_share_percent],
			];
			const roleRows = roles
				.filter(([, involved, name, share]) => involved || name || flt(share))
				.map(
					([label, , name, share, pct]) => `
					<tr>
						<td>${__(label)}</td>
						<td>${frappe.utils.escape_html(name || "-")}</td>
						<td class="text-right">${format_currency(share || 0)}</td>
						<td class="text-right">${flt(pct || 0, 2)}%</td>
					</tr>`
				)
				.join("");
			const extraRow = r.additional_member_1
				? `<tr>
					<td>${__("Additional Member")}</td>
					<td>${frappe.utils.escape_html(r.additional_member_1)}</td>
					<td class="text-right">${format_currency(r.additional_member_1_share || 0)}</td>
					<td class="text-right">-</td>
				</tr>`
				: "";

			$wrap.html(`
				<div style="padding: 8px 0;">
					<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
						<div>
							<span class="indicator-pill ${r.incentive_paid ? "green" : "blue"}">
								${r.incentive_paid ? __("Paid") : r.docstatus === 1 ? __("Approved") : __("Draft")}
							</span>
							<strong style="margin-left:8px;">
								<a href="/desk/sl-incentive-record/${encodeURIComponent(r.name)}">${frappe.utils.escape_html(r.name)}</a>
							</strong>
							<span class="text-muted" style="margin-left:8px;">(${__("Quotation")}: ${frappe.utils.escape_html(
				message.quotation
			)})</span>
						</div>
						<div><strong>${__("Total Incentive")}: ${format_currency(r.total_incentive_amount || 0)}</strong></div>
					</div>
					<table class="table table-bordered table-condensed">
						<thead>
							<tr>
								<th>${__("Role")}</th>
								<th>${__("User")}</th>
								<th class="text-right">${__("Share (₹)")}</th>
								<th class="text-right">${__("Share %")}</th>
							</tr>
						</thead>
						<tbody>${roleRows}${extraRow || ""}</tbody>
					</table>
					<div class="text-muted" style="font-size:12px;">
						${__("Allocated")}: ${format_currency(r.total_shares_allocated || 0)} &nbsp;|&nbsp;
						${__("Unallocated")}: ${format_currency(r.balance_unallocated || 0)}
						${r.payment_date ? ` &nbsp;|&nbsp; ${__("Paid On")}: ${frappe.datetime.str_to_user(r.payment_date)}` : ""}
					</div>
				</div>
			`);
		});
}

frappe.ui.form.on("Sales Order", {
	onload(frm) {
		// show the Job Number this order will get as soon as the form opens
		if (frm.is_new() && !frm.doc.job_number && !frm.doc.amended_from && frm.doc.naming_series) {
			frappe
				.call("sagar_lifts.sagar_lifts.doc_events.next_job_number", { naming_series: frm.doc.naming_series })
				.then(({ message }) => message && !frm.doc.job_number && frm.set_value("job_number", message));
		}
	},
	contract_value(frm) {
		const cv = flt(frm.doc.contract_value);
		if (cv > 0) {
			const gst = flt((cv * 18) / 100, 2);
			const total_with_tax = flt(cv + gst, 2);
			frm.set_value("contract_gst_amount", gst);
			frm.set_value("contract_total_with_tax", total_with_tax);
			frappe
				.call("sagar_lifts.sagar_lifts.doc_events.get_amount_in_words", {
					amount: total_with_tax,
					currency: frm.doc.currency || "INR",
				})
				.then(({ message }) => message && frm.set_value("contract_value_in_words", message));
		} else {
			frm.set_value("contract_gst_amount", 0);
			frm.set_value("contract_total_with_tax", 0);
			frm.set_value("contract_value_in_words", "");
		}
	},
	refresh(frm) {
		render_incentive_tab(frm);
		if (frm.doc.docstatus === 1) {
			frappe
				.call("sagar_lifts.sagar_lifts.milestone_billing.milestone_summary", { sales_order: frm.doc.name })
				.then(({ message }) => message && frm.dashboard.add_section(message, __("Payment Milestones")));
		}

		// A saved draft order has no Submit on screen (workflow quirk), so give
		// the teams that confirm orders one. Once the Draft state is in place
		// the workflow's own "Confirm Order" button takes over and this hides.
		if (
			frm.doc.docstatus === 0 &&
			!frm.is_new() &&
			frm.doc.deployment_status !== "Draft" &&
			SL_CONFIRM_ROLES.some((r) => frappe.user.has_role(r))
		) {
			frm.add_custom_button(__("Confirm Order"), () => {
				if (frm.is_dirty()) return frappe.msgprint(__("Save the order first, then confirm it."));
				frappe.confirm(__("Submit {0} and start the job?", [frm.doc.name]), () =>
					frappe
						.call("sagar_lifts.sagar_lifts.milestone_billing.confirm_order", { sales_order: frm.doc.name })
						.then(() => frm.reload_doc())
				);
			}).addClass("btn-primary");
		}

		if (frm.doc.docstatus !== 1 || !frappe.model.can_create("Sales Invoice")) return;

		for (const i of [1, 2, 3, 4, 5]) {
			const name = frm.doc[`milestone_${i}_name`];
			const pct = frm.doc[`milestone_${i}_percent`];
			if (!name || !pct) continue;
			frm.add_custom_button(
				`${name} — ${pct}%`,
				() =>
					frappe
						.call("sagar_lifts.sagar_lifts.milestone_billing.make_milestone_invoice", {
							sales_order: frm.doc.name,
							milestone: i,
						})
						.then(({ message }) => {
							if (!message) return;
							frappe.model.sync(message);
							frappe.set_route("Form", "Sales Invoice", message.name);
						}),
				__("Proforma Invoice")
			);
		}
	},
});
