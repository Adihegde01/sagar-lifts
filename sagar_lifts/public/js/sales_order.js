// Billing raises each payment milestone (Advance, On Delivery, Handover...)
// as a Proforma Invoice cut to that milestone's share of the order, instead
// of ERPNext's "bill the whole order" Create -> Sales Invoice.
const SL_CONFIRM_ROLES = ["SL Sales Admin", "SL Billing", "SL Manufacturing", "SL Admin", "System Manager"];

const SO_INCENTIVE_ROLES = ["scouter", "caller", "senior", "admin"];

async function recalc_so_incentive_fg(fg) {
	const total_amount = flt(fg.get_value("total_incentive_amount"));
	const total_shares =
		SO_INCENTIVE_ROLES.reduce((s, r) => s + flt(fg.get_value(`${r}_share`)), 0) +
		flt(fg.get_value("additional_member_1_share"));
	const total_pct = SO_INCENTIVE_ROLES.reduce((s, r) => s + flt(fg.get_value(`${r}_share_percent`)), 0);
	const updates = [
		["total_shares_allocated", flt(total_shares, 2)],
		["total_percent_allocated", flt(total_pct, 2)],
		["balance_unallocated", flt(total_amount - total_shares, 2)],
	];
	for (const [f, val] of updates) {
		if (Math.abs(flt(fg.get_value(f)) - val) > 0.001) {
			await fg.set_value(f, val);
		}
	}
}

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
			const r = message.record || {};
			const can_edit = r.name
				? frappe.model.can_write("SL Incentive Record")
				: frappe.model.can_create("SL Incentive Record");

			$wrap.empty();
			const $header = $(`
				<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; padding-bottom:8px; border-bottom:1px solid var(--border-color);">
					<div>
						${
							r.name
								? `<span class="indicator-pill ${r.incentive_paid ? "green" : r.docstatus === 1 ? "blue" : "orange"}">
										${r.incentive_paid ? __("Paid") : r.docstatus === 1 ? __("Approved") : __("Draft")}
									</span>
									<strong style="margin-left:8px;">
										<a href="/desk/sl-incentive-record/${encodeURIComponent(r.name)}">${frappe.utils.escape_html(r.name)}</a>
									</strong>`
								: `<span class="text-muted">${__("New Incentive Record for Quotation")} ${frappe.utils.escape_html(
										message.quotation
								  )}</span>`
						}
					</div>
					<div></div>
				</div>
			`).appendTo($wrap);

			const $fgWrap = $("<div></div>").appendTo($wrap);
			const ro = can_edit ? 0 : 1;
			let syncing = false;
			const setIfChanged = async (field, val) => {
				if (Math.abs(flt(fg.get_value(field)) - flt(val)) > 0.001) {
					await fg.set_value(field, val);
				}
			};
			const syncRoleFromPct = async (role) => {
				if (syncing) return;
				syncing = true;
				try {
					const inv = Boolean(fg.get_value(`${role}_involved`));
					if (!inv) {
						await setIfChanged(`${role}_share`, 0);
						await setIfChanged(`${role}_share_percent`, 0);
					} else {
						const amt = flt(fg.get_value("total_incentive_amount"));
						const pct = flt(fg.get_value(`${role}_share_percent`));
						if (amt > 0 && pct >= 0) await setIfChanged(`${role}_share`, flt((amt * pct) / 100, 2));
					}
					await recalc_so_incentive_fg(fg);
				} finally {
					syncing = false;
				}
			};
			const syncRoleFromShare = async (role) => {
				if (syncing) return;
				syncing = true;
				try {
					const inv = Boolean(fg.get_value(`${role}_involved`));
					if (!inv) {
						await setIfChanged(`${role}_share`, 0);
						await setIfChanged(`${role}_share_percent`, 0);
					} else {
						const amt = flt(fg.get_value("total_incentive_amount"));
						const share = flt(fg.get_value(`${role}_share`));
						if (amt > 0) await setIfChanged(`${role}_share_percent`, flt((share / amt) * 100, 2));
					}
					await recalc_so_incentive_fg(fg);
				} finally {
					syncing = false;
				}
			};

			const fgFields = [
				{ fieldtype: "Section Break", label: __("Order Reference") },
				{ fieldname: "developer_name", label: __("Developer Name"), fieldtype: "Data", read_only: ro, default: r.developer_name || frm.doc.customer_name || "" },
				{ fieldname: "site_name", label: __("Site Name"), fieldtype: "Data", read_only: ro, default: r.site_name || frm.doc.site_name || "" },
				{ fieldname: "order_confirmation_date", label: __("Order Confirmation Date"), fieldtype: "Date", read_only: ro, default: r.order_confirmation_date || frm.doc.transaction_date || frappe.datetime.get_today() },
				{ fieldtype: "Column Break" },
				{ fieldname: "contract_value", label: __("Contract Value (₹)"), fieldtype: "Currency", read_only: ro, default: r.contract_value || frm.doc.contract_total_with_tax || frm.doc.contract_value || 0 },
				{ fieldname: "quotation_request_reference", label: __("Quotation Request Reference"), fieldtype: "Link", options: "SL Quotation Request", read_only: ro, default: r.quotation_request_reference || "" },
				{ fieldname: "quotation_reference", label: __("Quotation Reference"), fieldtype: "Link", options: "Quotation", read_only: 1, default: r.quotation_reference || message.quotation },

				{ fieldtype: "Section Break", label: __("Fixed Incentive Amount") },
				{
					fieldname: "total_incentive_amount",
					label: __("Total Incentive Amount (₹)"),
					fieldtype: "Currency",
					read_only: ro,
					default: r.total_incentive_amount || 0,
					async onchange() {
						for (const role of SO_INCENTIVE_ROLES) {
							if (!fg.get_value(`${role}_involved`) || flt(fg.get_value(`${role}_share_percent`)) > 0) {
								await syncRoleFromPct(role);
							} else if (flt(fg.get_value(`${role}_share`)) > 0) {
								await syncRoleFromShare(role);
							}
						}
						await recalc_so_incentive_fg(fg);
					},
				},
				{ fieldname: "incentive_basis", label: __("Incentive Basis"), fieldtype: "Select", options: "Fixed Standard Amount\nSpecial Incentive Approved by Management", read_only: ro, default: r.incentive_basis || "Fixed Standard Amount" },
				{ fieldtype: "Column Break" },
				{ fieldname: "approved_by", label: __("Approved By"), fieldtype: "Link", options: "User", read_only: ro, default: r.approved_by || frappe.session.user },
				{ fieldname: "approval_date", label: __("Approval Date"), fieldtype: "Date", read_only: ro, default: r.approval_date || "" },

				{ fieldtype: "Section Break", label: __("Team Involvement") },
			];

			SO_INCENTIVE_ROLES.forEach((role, idx) => {
				const cap = role.charAt(0).toUpperCase() + role.slice(1);
				if (idx > 0) fgFields.push({ fieldtype: "Column Break" });
				fgFields.push(
					{ fieldname: `${role}_involved`, label: __(`${cap} Involved`), fieldtype: "Check", read_only: ro, default: r[`${role}_involved`] ? 1 : 0, onchange: () => syncRoleFromPct(role) },
					{ fieldname: `${role}_name`, label: __(`${cap} Name`), fieldtype: "Link", options: "User", read_only: ro, default: r[`${role}_name`] || "" },
					{ fieldname: `${role}_share`, label: __(`${cap} Share (₹)`), fieldtype: "Currency", read_only: ro, default: r[`${role}_share`] || 0, onchange: () => syncRoleFromShare(role) },
					{ fieldname: `${role}_share_percent`, label: __(`${cap} Share %`), fieldtype: "Percent", read_only: ro, default: r[`${role}_share_percent`] || 0, onchange: () => syncRoleFromPct(role) }
				);
			});

			fgFields.push(
				{ fieldtype: "Column Break" },
				{ fieldname: "additional_member_1", label: __("Additional Member 1"), fieldtype: "Link", options: "User", read_only: ro, default: r.additional_member_1 || "" },
				{ fieldname: "additional_member_1_share", label: __("Additional Member 1 Share (₹)"), fieldtype: "Currency", read_only: ro, default: r.additional_member_1_share || 0, onchange: () => recalc_so_incentive_fg(fg) },

				{ fieldtype: "Section Break" },
				{ fieldname: "total_shares_allocated", label: __("Total Shares Allocated (₹)"), fieldtype: "Currency", read_only: 1, default: r.total_shares_allocated || 0 },
				{ fieldname: "total_percent_allocated", label: __("Total % Allocated"), fieldtype: "Percent", read_only: 1, default: r.total_percent_allocated || 0 },
				{ fieldtype: "Column Break" },
				{ fieldname: "balance_unallocated", label: __("Balance Unallocated (₹)"), fieldtype: "Currency", read_only: 1, default: r.balance_unallocated || 0 },

				{ fieldtype: "Section Break", label: __("Payment Tracking") },
				{ fieldname: "incentive_paid", label: __("Incentive Paid"), fieldtype: "Check", read_only: ro, default: r.incentive_paid ? 1 : 0 },
				{ fieldname: "payment_date", label: __("Payment Date"), fieldtype: "Date", read_only: ro, default: r.payment_date || "" },
				{ fieldname: "payment_mode", label: __("Payment Mode"), fieldtype: "Select", options: "\nCash\nBank Transfer\nAdded to Salary\nCheque", read_only: ro, default: r.payment_mode || "" },
				{ fieldtype: "Column Break" },
				{ fieldname: "payment_reference", label: __("Payment Reference"), fieldtype: "Data", read_only: ro, default: r.payment_reference || "" },
				{ fieldname: "paid_by", label: __("Paid By"), fieldtype: "Link", options: "User", read_only: ro, default: r.paid_by || "" },
				{ fieldname: "individual_payment_confirmations", label: __("Individual Payment Confirmations"), fieldtype: "Small Text", read_only: ro, default: r.individual_payment_confirmations || "" },
				{ fieldname: "notes", label: __("Notes"), fieldtype: "Small Text", read_only: ro, default: r.notes || "" }
			);

			const fg = new frappe.ui.FieldGroup({ fields: fgFields, body: $fgWrap });
			fg.make();
			recalc_so_incentive_fg(fg);

			if (can_edit) {
				const $btn = $(`<button class="btn btn-primary btn-sm">${r.name ? __("Save Incentive") : __("Create Incentive Record")}</button>`);
				$btn.on("click", () => {
					const vals = fg.get_values(true);
					frappe.call({
						method: "sagar_lifts.sagar_lifts.doc_events.save_sales_order_incentive",
						args: {
							incentive_name: r.name || "",
							quotation: message.quotation,
							data: vals,
						},
						freeze: true,
						callback() {
							frappe.show_alert({ message: __("Incentive details saved"), indicator: "green" });
							render_incentive_tab(frm);
						},
					});
				});
				$header.children().last().append($btn);
			}
		});
}

function update_rate_gst(frm, rateField, gstField, totalField) {
	const rate = flt(frm.doc[rateField]);
	if (rate > 0) {
		const gst = flt((rate * 18) / 100, 2);
		frm.set_value(gstField, gst);
		frm.set_value(totalField, flt(rate + gst, 2));
	} else {
		frm.set_value(gstField, 0);
		frm.set_value(totalField, 0);
	}
}

function recalc_contract_totals(frm) {
	const cv = flt(frm.doc.contract_value);
	const jr = flt(frm.doc.jumping_rate);
	const amc = flt(frm.doc.monthly_amc_rate);
	const extras_with_gst =
		(jr > 0 ? flt(jr + flt((jr * 18) / 100, 2), 2) : 0) +
		(amc > 0 ? flt(amc + flt((amc * 18) / 100, 2), 2) : 0);

	if (cv > 0) {
		const gst = flt((cv * 18) / 100, 2);
		const total_with_tax = flt(cv + gst + extras_with_gst, 2);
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
		frm.set_value("contract_total_with_tax", extras_with_gst);
		if (extras_with_gst > 0) {
			frappe
				.call("sagar_lifts.sagar_lifts.doc_events.get_amount_in_words", {
					amount: extras_with_gst,
					currency: frm.doc.currency || "INR",
				})
				.then(({ message }) => message && frm.set_value("contract_value_in_words", message));
		} else {
			frm.set_value("contract_value_in_words", "");
		}
	}
}

function recalc_milestones(frm) {
	const base = flt(frm.doc.contract_value) || flt(frm.doc.contract_total_with_tax);
	let total_pct = 0;
	for (let i = 1; i <= 5; i++) {
		const pct = flt(frm.doc[`milestone_${i}_percent`]);
		frm.set_value(`milestone_${i}_amount`, flt((base * pct) / 100, 2));
		total_pct += pct;
	}
	frm.set_value("milestone_percent_total", flt(total_pct, 2));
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
	jumping_rate(frm) {
		update_rate_gst(frm, "jumping_rate", "jumping_rate_gst_amount", "jumping_rate_with_gst");
		recalc_contract_totals(frm);
	},
	monthly_amc_rate(frm) {
		update_rate_gst(frm, "monthly_amc_rate", "monthly_amc_gst_amount", "monthly_amc_with_gst");
		recalc_contract_totals(frm);
	},
	contract_value(frm) {
		recalc_contract_totals(frm);
		recalc_milestones(frm);
	},
	milestone_1_percent(frm) { recalc_milestones(frm); },
	milestone_2_percent(frm) { recalc_milestones(frm); },
	milestone_3_percent(frm) { recalc_milestones(frm); },
	milestone_4_percent(frm) { recalc_milestones(frm); },
	milestone_5_percent(frm) { recalc_milestones(frm); },
	refresh(frm) {
		show_dispatch_status(frm);
		const clearDeliveryDateReqd = () => {
			frm.set_df_property("delivery_date", "reqd", 0);
			frm.fields_dict.items?.grid?.toggle_reqd("delivery_date", false);
		};
		clearDeliveryDateReqd();
		const hideGetItemsFrom = () => {
			clearDeliveryDateReqd();
			frm.remove_custom_button(__("Update Items"));
			frm.remove_custom_button(__("Quotation"), __("Get Items From"));
			$(frm.page.wrapper)
				.find(".inner-group-button")
				.filter((_, el) => $(el).attr("data-label") === "Get Items From" || $(el).text().includes("Get Items From"))
				.remove();
		};
		[0, 150, 500].forEach((ms) => setTimeout(hideGetItemsFrom, ms));
		frm.set_df_property("more_info", "hidden", 1);
		const more_info_tab = frm.layout?.tabs?.find((t) => t.df?.fieldname === "more_info");
		if (more_info_tab) {
			more_info_tab.toggle(false);
		}
		render_incentive_tab(frm);

		// Manufacturing and Accounts fill the order from the final quotation: open
		// its print in a new tab, to keep beside this form.
		const quotation = frm.doc.quotation_reference || frm.doc.items?.find((d) => d.prevdoc_docname)?.prevdoc_docname;
		if (quotation && frappe.model.can_read("Quotation")) {
			frm.add_custom_button(__("View Quotation"), () => {
				const params = new URLSearchParams({
					doctype: "Quotation",
					name: quotation,
					format: "Sagar Lifts Quotation",
				});
				window.open(`/printview?${params}`, "_blank");
			});
		}

		const isMfgUser = ["SL Manufacturing", "SL Admin", "System Manager"].some((r) => frappe.user.has_role(r));
		if (!frm.is_new() && isMfgUser && frappe.model.can_create("BOM")) {
			if (frm.doc.job_bom) {
				frm.add_custom_button(__("View BOM"), () => {
					frappe.set_route("Form", "BOM", frm.doc.job_bom);
				});
			} else {
				frm.add_custom_button(__("Create BOM"), () => {
					frappe.call({
						method: "sagar_lifts.sagar_lifts.doc_events.create_bom_for_sales_order",
						args: { sales_order: frm.doc.name },
						freeze: true,
						callback({ message }) {
							if (message) {
								frm.reload_doc();
								frappe.set_route("Form", "BOM", message);
							} else {
								frappe.new_doc("BOM", {
									job_id: frm.doc.name,
									company: frm.doc.company,
									project: frm.doc.project || "",
									item: frm.doc.lift_model || "",
								});
							}
						},
					});
				});
			}
		}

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


// Dispatch progress of the job's BOM: BOM qty, sent on submitted challans, balance.
async function show_dispatch_status(frm) {
	if (frm.doc.docstatus !== 1 || !frm.doc.job_bom) return;
	const { message: d } = await frappe.call({
		method: "sagar_lifts.sagar_lifts.automations.job_dispatch_status",
		args: { job_id: frm.doc.name },
	});
	if (!d?.lines?.length) return;
	const left = d.lines.filter((l) => l.balance > 0).length;
	const rows = d.lines
		.map((l) => `<tr><td>${frappe.utils.escape_html(l.item_code)}</td>
			<td class="text-right">${format_number(l.bom_qty)}</td>
			<td class="text-right">${format_number(l.sent)}</td>
			<td class="text-right ${l.balance > 0 ? "text-danger" : "text-success"}">${format_number(l.balance)}</td></tr>`)
		.join("");
	frm.dashboard.add_section(
		`<p class="text-muted">${left ? __("{0} of {1} items still to send", [left, d.lines.length]) : __("Everything sent")}
			— ${__("BOM")} ${frappe.utils.escape_html(d.bom)} (${__("stock units")})</p>
		<div style="max-height: 300px; overflow-y: auto"><table class="table table-sm table-bordered">
		<thead><tr><th>${__("Item")}</th><th class="text-right">${__("BOM Qty")}</th>
		<th class="text-right">${__("Sent")}</th><th class="text-right">${__("Balance")}</th></tr></thead>
		<tbody>${rows}</tbody></table></div>`,
		__("Dispatch")
	);
}


// Address & Contact tab copies of the contact's number and email (saved copies
// are set server-side; this keeps them in step while editing).
frappe.ui.form.on("Sales Order", {
	contact_mobile: copy_contact,
	contact_phone: copy_contact,
	contact_email: copy_contact,
});
function copy_contact(frm) {
	if (frm.doc.docstatus !== 0) return;
	frm.set_value("sl_ac_contact_number", frm.doc.contact_mobile || frm.doc.contact_phone || "");
	frm.set_value("sl_ac_contact_email", frm.doc.contact_email || "");
}
