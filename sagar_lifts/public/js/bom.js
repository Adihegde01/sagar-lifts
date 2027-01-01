// ERPNext's BOM cost totals write through the global cur_frm; when that isn't
// this BOM (opened from another form/route) it fails with "Field
// raw_material_cost not found". Point those writes at the BOM itself.
if (window.erpnext?.bom && !erpnext.bom.__sl_safe) {
	erpnext.bom.__sl_safe = true;
	for (const fn of ["calculate_rm_cost", "calculate_total"]) {
		const orig = erpnext.bom[fn];
		erpnext.bom[fn] = function (doc) {
			const prev = cur_frm;
			if (prev?.doc === doc) return orig.apply(this, arguments);
			cur_frm = { set_value: (f, v) => frappe.model.set_value(doc.doctype, doc.name, f, v) };
			try {
				return orig.apply(this, arguments);
			} finally {
				cur_frm = prev;
			}
		};
	}
}

// Item to Manufacture is always a lift model, taken from the job's Sales Order.
async function fill_item_from_job(frm) {
	if (!frm.doc.job_id || frm.doc.docstatus !== 0) return;
	const { message } = await frappe.db.get_value("Sales Order", frm.doc.job_id, "lift_model");
	if (message?.lift_model && frm.doc.item !== message.lift_model) {
		await frm.set_value("item", message.lift_model);
	}
}

// Components start as a copy of the lift model's default (template) BOM.
async function fill_components_from_template(frm) {
	if (!frm.doc.item || frm.doc.docstatus !== 0) return;
	if ((frm.doc.items || []).some((r) => r.item_code)) return;
	const { message: item } = await frappe.db.get_value("Item", frm.doc.item, "default_bom");
	if (!item?.default_bom || item.default_bom === frm.doc.name) return;
	const template = await frappe.db.get_doc("BOM", item.default_bom);
	frm.clear_table("items");
	for (const r of template.items) {
		frm.add_child("items", {
			item_code: r.item_code, item_name: r.item_name, description: r.description,
			qty: r.qty, uom: r.uom, stock_uom: r.stock_uom, conversion_factor: r.conversion_factor,
			stock_qty: r.stock_qty, rate: r.rate, amount: r.amount, base_rate: r.base_rate,
			base_amount: r.base_amount, include_item_in_manufacturing: r.include_item_in_manufacturing,
		});
	}
	frm.refresh_field("items");
	load_stock(frm);
	frappe.show_alert({ message: __("{0} components copied from {1}", [template.items.length, item.default_bom]), indicator: "green" });
}

// Stock dots on Components (ERPNext's indicator): green = enough in stock for the
// line's qty, red = short. In-stock qty is kept on the row as __in_stock (not saved).
async function load_stock(frm) {
	const codes = [...new Set((frm.doc.items || []).map((r) => r.item_code).filter(Boolean))];
	if (!codes.length) return;
	const { message } = await frappe.call({
		method: "sagar_lifts.sagar_lifts.automations.bom_stock",
		args: { item_codes: codes },
	});
	(frm.doc.items || []).forEach((r) => (r.__in_stock = (message || {})[r.item_code]));
	frm.fields_dict.items.grid.refresh();
}

function needed(row) {
	return flt(row.stock_qty) || flt(row.qty) * (flt(row.conversion_factor) || 1);
}

async function warn_if_short(frm, cdt, cdn) {
	const row = locals[cdt][cdn];
	if (!row.item_code) return;
	await load_stock(frm);
	if (row.__in_stock !== undefined && row.__in_stock < needed(row)) {
		frappe.show_alert({
			message: __("{0}: only {1} in stock, {2} needed", [row.item_code, row.__in_stock, needed(row)]),
			indicator: "red",
		}, 7);
	}
}

frappe.ui.form.on("BOM Item", {
	item_code: warn_if_short,
	qty: warn_if_short,
});

// A job's BOM can't be submitted while items are short (server: bom_require_stock).
function add_request_button(frm) {
	if (frm.is_new() || frm.doc.docstatus !== 0 || !frm.doc.job_id || !frm.perm[0]?.write) return;
	frm.add_custom_button(__("Request Material"), async () => {
		if (frm.is_dirty()) await frm.save();
		const { message } = await frappe.call({
			method: "sagar_lifts.sagar_lifts.automations.request_bom_material",
			args: { bom: frm.doc.name },
			freeze: true,
		});
		frappe.msgprint(
			message
				? __("Purchase request {0} created for {1} item(s). Submit this BOM once the material is received.", [
						frappe.utils.get_form_link("Material Request", message.name, true), message.items,
				  ])
				: __("Nothing to request: every item is in stock or already requested.")
		);
	});
}

// Not used here: costs update on save, the BOM tree browser isn't needed, and
// production runs on the job's tasks, not ERPNext Work Orders.
function hide_unused_buttons(frm) {
	frm.remove_custom_button(__("Update Cost"), __("Actions"));
	frm.remove_custom_button(__("Browse BOM"), __("Actions"));
	frm.remove_custom_button(__("Work Order"), __("Create"));
}

frappe.ui.form.on("BOM", {
	refresh(frm) {
		// cancelling a job BOM must not offer to cancel its Sales Order
		frm.ignore_doctypes_on_cancel_all = ["Sales Order"];
		hide_unused_buttons(frm);
		// again once ERPNext's own refresh work (some versions add these late) is done
		frappe.after_ajax(() => hide_unused_buttons(frm));
		setTimeout(() => hide_unused_buttons(frm), 300);
		frm.set_indicator_formatter("item_code", (doc) => {
			if (doc.original_item && doc.item_code != doc.original_item) return "orange"; // ERPNext: substituted
			if (doc.__in_stock === undefined) return "";
			return doc.__in_stock >= needed(doc) ? "green" : "red";
		});
		load_stock(frm);
		add_request_button(frm);
	},
	item(frm) {
		fill_components_from_template(frm);
	},
	setup(frm) {
		frm.set_query("item", () => ({
			filters: [["Item", "item_group", "descendants of (inclusive)", "Lift Models"]],
		}));
	},
	onload(frm) {
		if (frm.is_new() && !frm.doc.item) fill_item_from_job(frm);
	},
	job_id(frm) {
		fill_item_from_job(frm);
	},
});
