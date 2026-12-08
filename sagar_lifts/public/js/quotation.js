const CONSTRUCTION_LIFT_DEFAULTS = {
	cl_capacity: "1000 Kg",
	cl_travel: "60 Mtrs",
	cl_lift_shaft: "As per availability on the Site",
	cl_cage: "MS Powder Coated Finish Cabin\nCabin Size : approx 4' x 5' x 7'6\"",
	cl_cage_door: "MS Manual Collapsible",
	cl_speed: "0.6 Mtrs/Sec.",
	cl_machine_unit:
		"S-4 duty motor suitable for 120 start/stops per hour, coupled with lift duty gearbox, fail safe brake, pulley and pedestal all mounted on M.S. channel base.",
	cl_machine_room: "Temporary Machine Room inside Lift Shaft",
	cl_guides: "Machined 'T' section for smooth movement.",
	cl_control: "Standard Control Panel with UP, DOWN & STOP Arrangements",
	cl_control_room: "Control Panel to be placed in suitable location near Lift Shaft",
	cl_landing_doors: "Safety Landing Protection Door of 5' Height to be fabricated by Client",
	cl_safety_compliance: "Safety Limit Switches. ISI Specification Lift Duty Rope. Safety Buffer. Speed Governor.",
	cl_price_and_taxes:
		"Above Specification Lift with Erection in single Stage would cost Rs 9,50,000/- + 18% GST\nEach Extra stage would cost Rs 50,000/- + 18%",
	cl_terms_of_payment: "30% Advance.\n60% Against Material Delivery.\n10% Against Erection.",
	cl_delivery_and_erection:
		"Delivery of material within 3 - 4 weeks from Advance Receipt and Drawing Approved.\nErection within 3 - 4 weeks from Lift Shaft Ready / Clear.",
	cl_free_maintenance:
		"6 Months Free Ordinary Maintenance from Completion of Erection. Further per month Rs 4000/- + 18% GST",
	cl_customer_scope:
		"Heavy Scaffolding for Erection as per Drawing submitted by SCL\nMinor Civil Works as required\nMachine Room Protection against Water Leakages, Dirt, Willful Damage Etc\nProvide Temporary Store Room at site for Material and Tools\nIII Phase Power Supply in M/C Room – 10 Sq.MM - 4 Core Armor Type Copper Cable\nWarai / Mathadi Charges in Client Scope\nSafety Landing Protection Door of 5' Height on all floors",
	cl_general_terms:
		"Order Process will be started only after Advance Received from Client.\nLift Shaft to be CLEAR as per Site Requirement points shared by SCL to Client.\nErection will be started after Material Payment is Received from Client.\n3rd Party Inspection to be Done only after Client Scopes Safety Points are CLEAR.",
};

function apply_construction_lift_defaults(frm) {
	if (frm.doc.lift_type !== "Construction Lift") return;
	for (const [field, value] of Object.entries(CONSTRUCTION_LIFT_DEFAULTS)) {
		if (!frm.doc[field]) frm.set_value(field, value);
	}
	if (frm.doc.quotation_request || (frm.doc.quotation_to === "Lead" && frm.doc.party_name)) {
		frappe
			.call("sagar_lifts.sagar_lifts.doc_events.get_quotation_request_lift_details", {
				quotation_request: frm.doc.quotation_request || "",
				lead: frm.doc.quotation_to === "Lead" ? frm.doc.party_name : "",
			})
			.then(({ message }) => {
				if (message?.cl_capacity) frm.set_value("cl_capacity", message.cl_capacity);
				if (message?.cl_travel) frm.set_value("cl_travel", message.cl_travel);
			});
	}
}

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
		if (frm.is_new() && frm.doc.quotation_request && !frm.doc.lift_type) {
			frm.trigger("quotation_request");
		}
	},
	quotation_request(frm) {
		if (!frm.doc.quotation_request) return;
		frappe
			.call("sagar_lifts.sagar_lifts.doc_events.get_quotation_request_lift_details", {
				quotation_request: frm.doc.quotation_request,
				lead: frm.doc.quotation_to === "Lead" ? frm.doc.party_name : "",
			})
			.then(({ message }) => {
				if (!message) return;
				if (message.lift_type && !frm.doc.lift_type) {
					frm.set_value("lift_type", message.lift_type);
				}
				if (message.cl_capacity) frm.set_value("cl_capacity", message.cl_capacity);
				if (message.cl_travel) frm.set_value("cl_travel", message.cl_travel);
			});
	},
	lift_type(frm) {
		apply_construction_lift_defaults(frm);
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

		if (frm.doc.docstatus === 1) {
			setTimeout(() => frm.remove_custom_button(__("Update Items")), 0);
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
