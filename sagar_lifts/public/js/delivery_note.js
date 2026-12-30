// Challan items fill in from a Material Request (picked by name) or from the
// job's BOM (when the Linked Sales Order is picked). The blank starter row is
// dropped; rows already on the challan stay.
async function add_rows(frm, rows, is_dupe) {
	frm.doc.items = (frm.doc.items || []).filter((row) => row.item_code);
	for (const src of rows) {
		if (frm.doc.items.some((row) => is_dupe(row, src))) continue;
		const row = frm.add_child("items");
		await frappe.model.set_value(row.doctype, row.name, "item_code", src.item_code);
		// Skip blanks so the row keeps its own defaults (e.g. warehouse).
		const values = Object.fromEntries(Object.entries(src.values).filter(([, v]) => v != null));
		await frappe.model.set_value(row.doctype, row.name, values);
	}
	frm.refresh_field("items");
}

// A job can go out on several challans: each new one fills only what of the
// job's BOM is still to be sent (BOM qty minus the job's submitted challans).
async function pull_job_bom(frm) {
	if (!frm.doc.job_id || frm.doc.docstatus !== 0) return;
	const { message } = await frappe.call({
		method: "sagar_lifts.sagar_lifts.automations.bom_balance_for_challan",
		args: { job_id: frm.doc.job_id, exclude: frm.is_new() ? null : frm.doc.name },
	});
	if (!message?.bom) return;
	if (!message.rows.length) {
		frappe.show_alert({ message: __("Everything on BOM {0} is already on earlier challans", [message.bom]), indicator: "orange" });
		return;
	}
	await add_rows(
		frm,
		message.rows.map((src) => ({
			item_code: src.item_code,
			values: { qty: src.qty, uom: src.uom, conversion_factor: src.conversion_factor },
		})),
		(row, src) => row.item_code === src.item_code
	);
	frappe.show_alert({ message: __("Balance of BOM {0} filled — lower quantities or remove rows to send part of it", [message.bom]), indicator: "green" });
}

frappe.ui.form.on("Delivery Note", {
	onload(frm) {
		// Opened with the job already set (e.g. made from the order) and nothing picked yet.
		if (frm.is_new() && !(frm.doc.items || []).some((row) => row.item_code)) pull_job_bom(frm);
	},
	job_id(frm) {
		pull_job_bom(frm);
	},
	async material_request(frm) {
		if (!frm.doc.material_request || frm.doc.docstatus !== 0) return;
		const mr = await frappe.db.get_doc("Material Request", frm.doc.material_request);
		await add_rows(
			frm,
			mr.items.map((src) => ({
				item_code: src.item_code,
				name: src.name,
				values: {
					qty: src.qty,
					uom: src.uom,
					conversion_factor: src.conversion_factor,
					warehouse: src.from_warehouse || src.warehouse || undefined,
					material_request: mr.name,
					material_request_item: src.name,
				},
			})),
			(row, src) => row.material_request_item === src.name
		);
	},
});
