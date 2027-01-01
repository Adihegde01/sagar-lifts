// Purchase requests come from the job BOM (Request Material) or low-stock
// reorder; ERPNext's "Get Items From" menu (BOM / Sales Order / Product Bundle)
// isn't used. Removed again after ERPNext's own refresh work, which adds it late.
function hide_get_items_from(frm) {
	const $group = frm.page.get_inner_group_button(__("Get Items From"));
	if ($group?.length) $group.remove();
}

frappe.ui.form.on("Material Request", {
	refresh(frm) {
		hide_get_items_from(frm);
		frappe.after_ajax(() => hide_get_items_from(frm));
		setTimeout(() => hide_get_items_from(frm), 300);
	},
});
