frappe.ui.form.on("Quotation", {
	setup(frm) {
		frm.set_query("assigned_caller", () => ({
			query: "sagar_lifts.sagar_lifts.sales_permissions.users_with_role",
			filters: { role: "SL Caller" },
		}));
	},
	onload(frm) {
		if (frm.is_new() && !frm.doc.taxes_and_charges) {
			frm.set_value("taxes_and_charges", "Output GST In-state - SL");
		}
	},
	party_name(frm) {
		if (frm.is_new() && !frm.doc.taxes_and_charges) {
			setTimeout(() => {
				if (!frm.doc.taxes_and_charges) {
					frm.set_value("taxes_and_charges", "Output GST In-state - SL");
				}
			}, 300);
		}
	},
	refresh(frm) {
		if (frm.is_new()) {
			if (frm.doc.valid_till) {
				setTimeout(() => {
					if (frm.is_new() && frm.doc.valid_till) frm.set_value("valid_till", "");
				}, 50);
			}
			return;
		}

		if (frm.footer?.wrapper && frm.fields_dict.follow_up_updates_html?.$wrapper) {
			const $target = frm.fields_dict.follow_up_updates_html.$wrapper;
			if (!frm.footer.wrapper.parent().is($target)) {
				frm.footer.wrapper.appendTo($target);
			}
		}

		if (frm.doc.docstatus === 1 && frm.perm?.[0]?.write && !["Won", "Ordered"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Set as Won"), () => {
				frappe.call({
					method: "sagar_lifts.sagar_lifts.doc_events.set_quotation_status",
					args: { quotation: frm.doc.name, status: "Won" },
					freeze: true,
					callback() {
						frm.reload_doc();
						frappe.show_alert({ message: __("Quotation marked as Won"), indicator: "green" });
					},
				});
			});
		}

		if (frm.doc.docstatus === 1 && frm.perm?.[0]?.write && !["Lost", "Ordered"].includes(frm.doc.status)) {
			setTimeout(() => {
				frm.remove_custom_button(__("Set as Lost"));
				frm.add_custom_button(__("Set as Lost"), () => {
					const d = new frappe.ui.Dialog({
						title: __("Set as Lost"),
						fields: [
							{
								fieldname: "reason",
								label: __("Reason"),
								fieldtype: "Small Text",
							},
						],
						primary_action_label: __("Set as Lost"),
						primary_action(values) {
							frappe.call({
								method: "sagar_lifts.sagar_lifts.doc_events.set_quotation_status",
								args: {
									quotation: frm.doc.name,
									status: "Lost",
									reason: values.reason || "",
								},
								freeze: true,
								callback() {
									d.hide();
									frm.reload_doc();
									frappe.show_alert({ message: __("Quotation marked as Lost"), indicator: "orange" });
								},
							});
						},
					});
					d.show();
				});
			}, 0);
		}

		const canAssign = ["SL Admin", "SL Management", "SL Sales Admin", "SL Sales Supervisor", "SL Sales Senior", "System Manager"].some(
			(r) => frappe.user.has_role(r)
		);
		if (canAssign && frm.perm?.[0]?.write) {
			frm.add_custom_button(__("Assign to Caller"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Assign Quotation Follow-up to Caller"),
					fields: [
						{
							fieldname: "caller",
							label: __("Caller"),
							fieldtype: "Link",
							options: "User",
							reqd: 1,
							default: frm.doc.assigned_caller || "",
							get_query: () => ({
								query: "sagar_lifts.sagar_lifts.sales_permissions.users_with_role",
								filters: { role: "SL Caller" },
							}),
						},
						{
							fieldname: "next_follow_up_date",
							label: __("Next Follow Up Date"),
							fieldtype: "Date",
							default: frm.doc.next_follow_up_date || frappe.datetime.get_today(),
						},
						{
							fieldname: "instructions",
							label: __("Follow-up Instructions"),
							fieldtype: "Small Text",
							default: frm.doc.follow_up_remarks || "",
						},
					],
					primary_action_label: __("Assign"),
					primary_action(values) {
						frappe.call({
							method: "sagar_lifts.sagar_lifts.doc_events.assign_quotation_caller",
							args: {
								quotation: frm.doc.name,
								caller: values.caller,
								next_follow_up_date: values.next_follow_up_date,
								instructions: values.instructions,
							},
							freeze: true,
							callback() {
								d.hide();
								frm.reload_doc();
								frappe.show_alert({ message: __("Follow-up assigned to caller"), indicator: "green" });
							},
						});
					},
				});
				d.show();
			}, __("Follow Up"));
		}

		if (frm.perm?.[0]?.write) {
			frm.add_custom_button(__("Log Follow-up"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Log Quotation Follow-up"),
					fields: [
						{
							fieldname: "follow_up_status",
							label: __("Follow Up Status"),
							fieldtype: "Select",
							options: "\nPending\nIn Progress\nFollowed Up\nClosed",
							default: frm.doc.follow_up_status || "Followed Up",
						},
						{
							fieldname: "next_follow_up_date",
							label: __("Next Follow Up Date"),
							fieldtype: "Date",
							default: frm.doc.next_follow_up_date || "",
						},
						{
							fieldname: "notes",
							label: __("Follow-up Notes"),
							fieldtype: "Small Text",
							reqd: 1,
						},
					],
					primary_action_label: __("Save Follow-up"),
					primary_action(values) {
						frappe.call({
							method: "sagar_lifts.sagar_lifts.doc_events.log_quotation_followup",
							args: {
								quotation: frm.doc.name,
								notes: values.notes,
								follow_up_status: values.follow_up_status,
								next_follow_up_date: values.next_follow_up_date,
							},
							freeze: true,
							callback() {
								d.hide();
								frm.reload_doc();
								frappe.show_alert({ message: __("Follow-up logged"), indicator: "green" });
							},
						});
					},
				});
				d.show();
			}, __("Follow Up"));
		}
	},
});
