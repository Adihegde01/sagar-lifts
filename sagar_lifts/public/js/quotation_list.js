const orig_get_indicator = frappe.listview_settings["Quotation"]?.get_indicator;

frappe.listview_settings["Quotation"] = {
	...(frappe.listview_settings["Quotation"] || {}),
	get_indicator(doc) {
		if (doc.status === "Won") {
			return [__("Won"), "green", "status,=,Won"];
		}
		return orig_get_indicator ? orig_get_indicator(doc) : undefined;
	},
};
