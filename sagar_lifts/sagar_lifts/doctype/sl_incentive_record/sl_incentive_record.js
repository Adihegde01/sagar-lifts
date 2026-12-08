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
