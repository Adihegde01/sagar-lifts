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

async function pull_job_bom(frm) {
	if (!frm.doc.job_id || frm.doc.docstatus !== 0) return;
	const { message: so } = await frappe.db.get_value("Sales Order", frm.doc.job_id, "job_bom");
	if (!so?.job_bom) return;
	const bom = await frappe.db.get_doc("BOM", so.job_bom);
	const per_lift = flt(bom.quantity) || 1;
	await add_rows(
		frm,
		bom.items.map((src) => ({
			item_code: src.item_code,
			values: { qty: flt(src.qty) / per_lift, uom: src.uom, conversion_factor: src.conversion_factor },
		})),
		(row, src) => row.item_code === src.item_code
	);
	frappe.show_alert({ message: __("Items filled from BOM {0}", [bom.name]), indicator: "green" });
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
