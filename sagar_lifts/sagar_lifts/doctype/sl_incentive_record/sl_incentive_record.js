// Copyright (c) 2026, Sagar Lifts and contributors
// For license information, please see license.txt

const SL_INCENTIVE_ROLES = ["scouter", "caller", "senior", "admin"];

function recalculate_totals(frm) {
	const total_amount = flt(frm.doc.total_incentive_amount);
	const total_shares =
		SL_INCENTIVE_ROLES.reduce((sum, r) => sum + flt(frm.doc[`${r}_share`]), 0) +
		flt(frm.doc.additional_member_1_share);
	const total_percent = SL_INCENTIVE_ROLES.reduce((sum, r) => sum + flt(frm.doc[`${r}_share_percent`]), 0);

	frm.set_value("total_shares_allocated", flt(total_shares, 2));
	frm.set_value("total_percent_allocated", flt(total_percent, 2));
	frm.set_value("balance_unallocated", flt(total_amount - total_shares, 2));
}

function sync_role_share_from_percent(frm, role) {
	if (frm._sl_syncing_shares) return;
	frm._sl_syncing_shares = true;
	try {
		const involved = Boolean(frm.doc[`${role}_involved`]);
		if (!involved) {
			frm.set_value(`${role}_share`, 0);
			frm.set_value(`${role}_share_percent`, 0);
		} else {
			const total_amount = flt(frm.doc.total_incentive_amount);
			const pct = flt(frm.doc[`${role}_share_percent`]);
			if (total_amount > 0 && pct >= 0) {
				frm.set_value(`${role}_share`, flt((total_amount * pct) / 100, 2));
			}
		}
		recalculate_totals(frm);
	} finally {
		frm._sl_syncing_shares = false;
	}
}

function sync_role_percent_from_share(frm, role) {
	if (frm._sl_syncing_shares) return;
	frm._sl_syncing_shares = true;
	try {
		const involved = Boolean(frm.doc[`${role}_involved`]);
		if (!involved) {
			frm.set_value(`${role}_share`, 0);
			frm.set_value(`${role}_share_percent`, 0);
		} else {
			const total_amount = flt(frm.doc.total_incentive_amount);
			const share = flt(frm.doc[`${role}_share`]);
			if (total_amount > 0) {
				frm.set_value(`${role}_share_percent`, flt((share / total_amount) * 100, 2));
			}
		}
		recalculate_totals(frm);
	} finally {
		frm._sl_syncing_shares = false;
	}
}

const handlers = {
	refresh(frm) {
		const isAccountsOnly =
			(frappe.user.has_role("SL Billing") ||
				frappe.user.has_role("Accounts Manager") ||
				frappe.user.has_role("Accounts User") ||
				frappe.user.has_role("SL Accounts Caller")) &&
			!frappe.user.has_role("SL Admin") &&
			!frappe.user.has_role("SL Sales Admin") &&
			!frappe.user.has_role("System Manager");
		if (frm.doc.docstatus === 1 && isAccountsOnly) {
			const paymentFields = new Set([
				"incentive_paid",
				"payment_date",
				"payment_mode",
				"payment_reference",
				"paid_by",
				"individual_payment_confirmations",
				"notes",
			]);
			for (const df of frm.meta.fields || []) {
				if (
					!["Section Break", "Column Break", "Tab Break", "HTML"].includes(df.fieldtype) &&
					!paymentFields.has(df.fieldname)
				) {
					frm.set_df_property(df.fieldname, "read_only", 1);
				}
			}
		}

		if (frm.doc.docstatus === 1 && !frm.doc.incentive_paid) {
			if (
				frappe.user.has_role("SL Admin") ||
				frappe.user.has_role("SL Sales Admin") ||
				frappe.user.has_role("SL Management")
			) {
				frm.add_custom_button(__("Send to Accounts for Payment"), () => {
					frappe.call({
						method: "sagar_lifts.sagar_lifts.doctype.sl_incentive_record.sl_incentive_record.send_to_accounts_for_payment",
						args: { incentive_record: frm.doc.name },
						freeze: true,
						callback() {
							frappe.show_alert({ message: __("Accounts team notified for payment"), indicator: "green" });
						},
					});
				});
			}

			if (
				(frappe.user.has_role("SL Billing") ||
					frappe.user.has_role("Accounts Manager") ||
					frappe.user.has_role("Accounts User") ||
					frappe.user.has_role("SL Admin")) &&
				frm.perm?.[0]?.write
			) {
				frm.add_custom_button(__("Mark Incentive Paid"), () => {
					const d = new frappe.ui.Dialog({
						title: __("Mark Incentive Paid"),
						fields: [
							{
								fieldname: "payment_date",
								label: __("Payment Date"),
								fieldtype: "Date",
								reqd: 1,
								default: frm.doc.payment_date || frappe.datetime.get_today(),
							},
							{
								fieldname: "payment_mode",
								label: __("Payment Mode"),
								fieldtype: "Select",
								options: "\nCash\nBank Transfer\nAdded to Salary\nCheque",
								default: frm.doc.payment_mode || "Bank Transfer",
							},
							{
								fieldname: "payment_reference",
								label: __("Payment Reference"),
								fieldtype: "Data",
								default: frm.doc.payment_reference || "",
							},
						],
						primary_action_label: __("Confirm Payment"),
						primary_action(values) {
							frm.set_value({
								incentive_paid: 1,
								payment_date: values.payment_date,
								payment_mode: values.payment_mode,
								payment_reference: values.payment_reference,
								paid_by: frappe.session.user,
							}).then(() => {
								d.hide();
								frm.save("Update");
							});
						},
					});
					d.show();
				});
			}
		}
	},
	total_incentive_amount(frm) {
		SL_INCENTIVE_ROLES.forEach((role) => {
			if (!frm.doc[`${role}_involved`]) {
				sync_role_share_from_percent(frm, role);
			} else if (flt(frm.doc[`${role}_share_percent`]) > 0) {
				sync_role_share_from_percent(frm, role);
			} else if (flt(frm.doc[`${role}_share`]) > 0) {
				sync_role_percent_from_share(frm, role);
			}
		});
		recalculate_totals(frm);
	},
	additional_member_1_share(frm) {
		recalculate_totals(frm);
	},
};

SL_INCENTIVE_ROLES.forEach((role) => {
	handlers[`${role}_involved`] = (frm) => sync_role_share_from_percent(frm, role);
	handlers[`${role}_share_percent`] = (frm) => sync_role_share_from_percent(frm, role);
	handlers[`${role}_share`] = (frm) => sync_role_percent_from_share(frm, role);
});

frappe.ui.form.on("SL Incentive Record", handlers);
