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

const REINSTALL_LIFT_DEFAULTS = {
	rc_scope_of_work:
		"A) Carrying out Re-Erection of construction purpose men & material lift for Existing Height with available Material at subject site like machine, motor, control panel, Guides, Car frame, C'wt frame, cabin, platform, car gate, load etc.\nAlso including supplying and fixing of new material like electric cables, Car & C'Wt brackets, fastener, hardware, new wiring material, limit switches, car gate switch, car shoe, counter shoe, thimble, break liner etc. This also includes alteration in I-Beam, Channels to fix machine and buffer unit from old lift shaft to new lift shaft.",
	rc_price:
		"Re-Erection Work of lift in Single stage would cost Rs.4,90,000/- + 18% GST\nEach extra stage would cost Rs 50,000/- + 18% GST",
	rc_payment_terms:
		"30% Advance with Work Order\n60% After Completion of Erection before Hand Over.\n10% Against Handover\nTerms of Payment is not on Prorata Basis.",
	rc_free_maintenance:
		"06 Months Free Ordinary Maintenance.\nFurther Maintenance Charges per month will be Rs.4000/- + 18% GST.",
	rc_work_not_included:
		"Scaffolding for Erection as per Drawing submitted by SCL.\n3 Phase Power Supply in Machine room with separate MCB, ELCB, Cabling.\nSafety Landing Protection Door on Each Floor.\nEnclosure and Protection of Machine Room from Top.\nProvide Temporary Store Room at site for Material and Tools.\nWarai / Mathadi Charges in Client Scope.\nTransportation Charges under Client Scope.",
	rc_general_terms:
		"3rd Party Inspection to be done only after Clients Scope Safety Points are cleared.\nIf any major parts like Machine, Motor, Wire Ropes, Guides, Cabin etc found missing or not usable, same will be shown to concern Site in Charge and work will be carried out at Extra Cost after Confirmation.",
};

const FIRE_EVAC_LIFT_DEFAULTS = {
	fe_product: "FIRE EVACUATION ELEVATOR",
	fe_capacity: "1000 Kgs, 15 persons",
	fe_speed: "2.0 mps",
	fe_rise: "About 133 mtr, G,1,2,3,….36",
	fe_stops_openings: "37 Stops / 37 Opening - all opening same side",
	fe_controller_type: "Advanced Microprocessor Based",
	fe_power_supply: "400/415 Volts (3 Phase AC), 50 cycle, Alternating current",
	fe_lighting_supply: "230 Volts, Single Phase, 50 cycles.",
	fe_operation: "Full collective operation (Simplex)",
	fe_car_group: "One car (Simplex)",
	fe_machine:
		"Gearless Machine suitable for 180 starts/stops per hour, pedestal all mounted on M.S. Channel base in Machine Room",
	fe_guides: "Machined 'T' section for smooth movement.",
	fe_car_finish: "SS Hairline Finish with False Ceiling, Blower Fan & Light",
	fe_flooring: "20mm Recess in Cabin, Flooring By Client",
	fe_car_door: "Automatic Centre Opening in SS Hairline Finish with Vision Panel",
	fe_landing_doors: "Automatic Centre Opening in SS Hairline Finish with Vision Panel",
	fe_door_opening: "800 mm W x 2000 mm H",
	fe_pit_depth: "2000mm",
	fe_overhead: "4900 mm",
	fe_hoistway_dimensions: "2200 mm W x 2570 mm D",
	fe_car_dimensions: "1500 mm W x 1800 mm D x 2200 mm H",
	fe_standard_features:
		"Up/down arrow and floor position indicator at all landings & inside cabin, Manual Rescue Operation, Automatic Rescue operation in case of power failure, Auto Fan Cut Off, Emergency Light, Fireman Switch, Alarm Bell, Overload Indicator",
	fe_safety_compliance:
		"Safety Limit Switches. ISI Specification Lift Duty Rope. Safety Governor Device, Safety Buffers. Trap Door in Machine Room",
	fe_cfo_compliance:
		"Two Way intercom in Car and at all Landings\nIOT Based Control Panel System\nEmergency Fireman Switch\nAll Electrical Cable of lifts – Fire Retardant with Low Smoke type\nAll Landing Doors are provided with Vision Panel.\nTwo Separate 2 hours fire resistance Test certificate shall be provided for Door Material & Glass.",
	fe_commercial_specs: "Supply & Installation of 1000kgs - 2.0mps - 37 stops",
	fe_qty: 1,
	fe_rate_per_elevator: 8700000,
	fe_gst_amount: 1566000,
	fe_total_price: 10266000,
	fe_terms_of_payment:
		"30% Advance along with Work Order.\n30% against approved Drawing\n30% Against Intimation of Material Readiness before Delivery\n10% Against Completion of Work & Hand Over.",
	fe_delivery_erection:
		"Delivery of material within 16 weeks from Advance Receipt and Approved Drawing.\nErection within 12 Weeks from Lift Shaft ready after Work Order Confirmation",
	fe_free_maintenance:
		"12 months Free Maintenance from Completion of Erection.\nFurther Comprehensive Maintenance charges will be 5% on contract value yearly.",
	fe_client_scope:
		"Scaffolding for Erection as per Drawing submitted by SCL\nMinor Civil Works as required\nLift Shaft White Wash and Light Bulkheads\nProvide Temporary Store Room at site for Material and Tools\nFront wall for the entrance & decorative architrave\nElectrical power supply while working & for operation of the lift\nElectrical cabling along with ELCB & Main Switches near the Control Panel\nWarai / Mathadi Charges",
	fe_general_terms:
		"Order Process will be started only after Advance Received from Client.\nLift Shaft to be CLEAR as per Site Requirement points shared by SCL to Client.\nErection will be started after Material Payment is received from Client.",
};

const STD_LIFT_COMMON_DEFAULTS = {
	sl_controller_type: "Microprocessor Based -110 Volts",
	sl_power_supply: "400/415 Volts (3 Phase AC), 50 cycle, Alternating current",
	sl_lighting_supply: "230 Volts, Single Phase, 50 cycles.",
	sl_operation: "Full collective operation (Simplex)",
	sl_car_group: "One car (Simplex)",
	sl_car_finish: "MS Powder Coated Finish with False Ceiling, Blower Fan & Light",
	sl_flooring: "Aluminum Chequered plate flooring",
	sl_pit_depth: "1500mm",
	sl_overhead: "4200 mm",
	sl_standard_features:
		"Up/down arrow and floor position indicator at all landings & inside cabin, Manual Rescue Operation, Automatic Rescue operation in case of power failure, Auto Fan Cut Off, Emergency Light, Fireman Switch, Alarm Bell, Overload Indicator",
	sl_qty: 1,
	sl_terms_of_payment:
		"50% Advance along with Work Order.\n40% Against Material Delivery before Starting Erection.\n10% Against Completion of Work & Hand Over.",
	sl_delivery_erection: "60 days for supply of the material after approval of technical drawing & 30 days for Erection",
	sl_free_maintenance:
		"12 months Free Maintenance from Completion of Erection.\nFurther Comprehensive Maintenance charges will be 5% on contract value",
	sl_client_scope:
		"Scaffolding for Erection as per Drawing submitted by SCL\nMinor Civil Works as required\nLift Shaft White Wash and Light Bulkheads\nProvide Temporary Store Room at site for Material and Tools\nFront wall for the entrance & decorative architrave\nElectrical power supply while working & for operation of the lift\nElectrical cabling along with ELCB & Main Switches near the Control Panel",
	sl_general_terms:
		"Order Process will be started only after Advance Received from Client.\nLift Shaft to be CLEAR as per Site Requirement points shared by SCL to Client.\nErection will be started after Material Payment is received from Client.",
};

const STD_LIFT_PRESETS = {
	"Passenger Lift": {
		...STD_LIFT_COMMON_DEFAULTS,
		sl_product: "Passenger Elevator - P1-MRL-Gearless Machine",
		sl_capacity: "816 Kg, 12 persons",
		sl_speed: "1.0 mps",
		sl_rise: "About 19 mtr B,G,1,2,3,4",
		sl_stops_openings: "6 Stops / 6 Opening - all opening same side",
		sl_machine: "Gearless Machine Placed in the Hoistway",
		sl_car_door_finish: "Automatic Centre Opening MS Powder Coated Finish",
		sl_landing_doors_finish: "Automatic Centre Opening MS Powder Coated Finish",
		sl_hoistway_dimensions: "2000 mm W x 1850 mm D",
		sl_car_dimensions: "1550 mm W x 1200 mm D x 2100 mm H",
		sl_door_type: "Automatic Door",
		sl_door_opening: "900 mm W x 2000 mm H",
		sl_commercial_specs: "Supply & Installation of 816kgs - 1mps - 6 stops",
	},
	"Goods Lift": {
		...STD_LIFT_COMMON_DEFAULTS,
		sl_product: "Goods Elevator - PL-MR-Geared Machine",
		sl_capacity: "1500 Kg",
		sl_speed: "0.33 mps",
		sl_rise: "About 19 mtr B,G,1,2,3,4",
		sl_stops_openings: "6 Stops / 6 Opening - (B,1,2,3,4 - Front Opening & G - Adjacent Opening)",
		sl_machine: "Geared Machine Placed Directly above Hoistway in Machine room",
		sl_car_door_finish: "MS Painted Collapsible gate with frame",
		sl_landing_doors_finish: "MS Painted Collapsible gate with frame",
		sl_hoistway_dimensions: "3000 mm W x 2750 mm D",
		sl_car_dimensions: "2000 mm W x 2400 mm D x 2100 mm H",
		sl_door_type: "Manual Door",
		sl_door_opening: "1900 mm W x 2100 mm H",
		sl_commercial_specs: "Supply & Installation of 1500kgs - 0.33mps - 6 stops",
	},
	"Home Lift": {
		...STD_LIFT_COMMON_DEFAULTS,
		sl_product: "Home Elevator - Hydraulic / MRL",
	},
	"Car Lift": {
		...STD_LIFT_COMMON_DEFAULTS,
		sl_product: "Car Elevator - Hydraulic",
	},
	"Dumb Waiter Lift": {
		...STD_LIFT_COMMON_DEFAULTS,
		sl_product: "Dumb Waiter Elevator",
	},
};

function recalc_std_lift_totals(frm) {
	const qty = flt(frm.doc.sl_qty || 1);
	const rate = flt(frm.doc.sl_rate_per_elevator);
	const subtotal = qty * rate;
	const gst = flt(subtotal * 0.18, 2);
	frm.set_value("sl_gst_amount", gst);
	frm.set_value("sl_total_price", flt(subtotal + gst, 2));
}

function recalc_fire_evac_totals(frm) {
	const qty = flt(frm.doc.fe_qty || 1);
	const rate = flt(frm.doc.fe_rate_per_elevator);
	const subtotal = qty * rate;
	const gst = flt(subtotal * 0.18, 2);
	frm.set_value("fe_gst_amount", gst);
	frm.set_value("fe_total_price", flt(subtotal + gst, 2));
}

function apply_lift_type_defaults(frm) {
	if (frm.doc.lift_type === "Construction Lift") {
		apply_construction_lift_defaults(frm);
	} else if (frm.doc.lift_type === "Reinstalling of Construction Lift") {
		for (const [field, value] of Object.entries(REINSTALL_LIFT_DEFAULTS)) {
			if (!frm.doc[field]) frm.set_value(field, value);
		}
	} else if (frm.doc.lift_type === "Fire Evacuation Lift") {
		for (const [field, value] of Object.entries(FIRE_EVAC_LIFT_DEFAULTS)) {
			if (!frm.doc[field]) frm.set_value(field, value);
		}
	} else if (STD_LIFT_PRESETS[frm.doc.lift_type]) {
		for (const [field, value] of Object.entries(STD_LIFT_PRESETS[frm.doc.lift_type])) {
			if (!frm.doc[field]) frm.set_value(field, value);
		}
	}
}

frappe.ui.form.on("Quotation", {
	setup(frm) {
		frm.set_query("assigned_caller", () => ({
			query: "sagar_lifts.sagar_lifts.sales_permissions.users_with_role",
			filters: { role: "SL Caller" },
		}));
		frm.set_query("assigned_senior", () => ({
			query: "sagar_lifts.sagar_lifts.sales_permissions.users_with_role",
			filters: { role: "SL Sales Senior" },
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
				if (message.customer && !frm.doc.party_name) {
					if (frm.doc.quotation_to !== "Customer") {
						frm.set_value("quotation_to", "Customer");
					}
					frm.set_value("party_name", message.customer);
				}
				if (message.lift_type && !frm.doc.lift_type) {
					frm.set_value("lift_type", message.lift_type);
				}
				if (message.cl_capacity) frm.set_value("cl_capacity", message.cl_capacity);
				if (message.cl_travel) frm.set_value("cl_travel", message.cl_travel);
			});
	},
	lift_type(frm) {
		apply_lift_type_defaults(frm);
	},
	fe_qty(frm) {
		recalc_fire_evac_totals(frm);
	},
	fe_rate_per_elevator(frm) {
		recalc_fire_evac_totals(frm);
	},
	sl_qty(frm) {
		recalc_std_lift_totals(frm);
	},
	sl_rate_per_elevator(frm) {
		recalc_std_lift_totals(frm);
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
		if (frm.doc.docstatus === 0) {
			setTimeout(() => frm.remove_custom_button(__("Opportunity"), __("Get Items From")), 0);
		}
		const canApproveMeeting = [
			"SL Admin",
			"SL Management",
			"SL Sales Admin",
			"SL Sales Supervisor",
			"System Manager",
		].some((r) => frappe.user.has_role(r));
		const canEditMeeting = canApproveMeeting || frappe.user.has_role("SL Caller");
		frm.set_df_property("assigned_senior", "read_only", canEditMeeting ? 0 : 1);
		frm.set_df_property("senior_meeting_required", "read_only", canEditMeeting ? 0 : 1);

		if (frm.is_new()) {
			if (frm.doc.valid_till) {
				setTimeout(() => {
					if (frm.is_new() && frm.doc.valid_till) frm.set_value("valid_till", "");
				}, 50);
			}
			return;
		}

		const placeFooter = () => {
			if (frm.footer?.wrapper && frm.fields_dict.follow_up_updates_html?.$wrapper) {
				const $target = frm.fields_dict.follow_up_updates_html.$wrapper;
				if (!frm.footer.wrapper.parent().is($target)) {
					frm.footer.wrapper.appendTo($target);
				}
				frm.footer.wrapper.removeClass("hide").show();
				frm.footer.wrapper.find(".comment-box, .timeline").removeClass("hide").show();
			}
		};
		placeFooter();
		setTimeout(placeFooter, 200);

		if (frappe.user.has_role("SL Sales Senior") && frm.perm?.[0]?.write) {
			frm.add_custom_button(__("Request Remark Update"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Ask Supervisor / Caller to Update Remarks"),
					fields: [
						{ fieldname: "notes", label: __("Message / Remark Details"), fieldtype: "Small Text", reqd: 1 },
					],
					primary_action_label: __("Send Request"),
					primary_action(values) {
						frappe.call({
							method: "sagar_lifts.sagar_lifts.doc_events.request_remark_update",
							args: { doctype: "Quotation", name: frm.doc.name, notes: values.notes },
							freeze: true,
							callback() {
								d.hide();
								frm.reload_doc();
								frappe.show_alert({ message: __("Remark update request sent"), indicator: "green" });
							},
						});
					},
				});
				d.show();
			}, __("Follow Up"));
		}

		if (frm.doc.docstatus === 1) {
			const isAdmin =
				frappe.user.has_role("SL Admin") ||
				frappe.user.has_role("SL Sales Admin") ||
				frappe.user.has_role("System Manager");
			if (!isAdmin) {
				const followupFields = new Set([
					"assigned_caller",
					"next_follow_up_date",
					"follow_up_remarks",
					"previous_interactions_summary",
					"number_of_follow_up_calls_done",
					"developer_response_level",
					"meeting_done",
					"meeting_date",
					"meeting_outcome",
					"senior_meeting_required",
					"assigned_senior",
					"senior_meeting_date",
					"senior_meeting_notes",
					"order_lost_reason",
				]);
				for (const df of frm.meta.fields || []) {
					if (
						!["Section Break", "Column Break", "Tab Break", "HTML", "Fold", "Button"].includes(
							df.fieldtype
						) &&
						!followupFields.has(df.fieldname)
					) {
						frm.set_df_property(df.fieldname, "read_only", 1);
					}
				}
			}
		}

		if (frm.doc.docstatus === 1 && !["Lost", "Ordered", "Cancelled"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Request Revision"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Request Quotation Revision"),
					fields: [
						{
							fieldname: "notes",
							label: __("Revision Details (Client Discussion)"),
							fieldtype: "Small Text",
							reqd: 1,
						},
					],
					primary_action_label: __("Send to Admin"),
					primary_action(values) {
						frappe.call({
							method: "sagar_lifts.sagar_lifts.doc_events.request_quotation_revision",
							args: { quotation: frm.doc.name, notes: values.notes },
							freeze: true,
							callback() {
								d.hide();
								frm.reload_doc();
								frappe.show_alert({ message: __("Revision request sent to Admin"), indicator: "blue" });
							},
						});
					},
				});
				d.show();
			}, __("Follow Up"));
		}

		if (frm.doc.docstatus === 1 && frm.perm?.[0]?.write) {
			frm.add_custom_button(__("Request Meeting"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Request Senior Meeting"),
					fields: [
						{
							fieldname: "meeting_date",
							label: __("Requested Meeting Date"),
							fieldtype: "Date",
							reqd: 1,
							default: frm.doc.senior_meeting_date || frappe.datetime.get_today(),
						},
						{
							fieldname: "senior",
							label: __("Suggested Senior"),
							fieldtype: "Link",
							options: "User",
							default: frm.doc.assigned_senior || "",
							get_query: () => ({
								query: "sagar_lifts.sagar_lifts.sales_permissions.users_with_role",
								filters: { role: "SL Sales Senior" },
							}),
						},
						{
							fieldname: "notes",
							label: __("Meeting Notes"),
							fieldtype: "Small Text",
						},
					],
					primary_action_label: __("Send Request"),
					primary_action(values) {
						frappe.call({
							method: "sagar_lifts.sagar_lifts.doc_events.request_quotation_meeting",
							args: {
								quotation: frm.doc.name,
								meeting_date: values.meeting_date,
								senior: values.senior,
								notes: values.notes,
							},
							freeze: true,
							callback() {
								d.hide();
								frm.reload_doc();
								frappe.show_alert({ message: __("Meeting request sent for approval"), indicator: "green" });
							},
						});
					},
				});
				d.show();
			}, __("Follow Up"));

			if (canApproveMeeting) {
				frm.add_custom_button(__("Approve Meeting"), () => {
					const d = new frappe.ui.Dialog({
						title: __("Approve Meeting & Assign Senior"),
						fields: [
							{
								fieldname: "meeting_date",
								label: __("Senior Meeting Date"),
								fieldtype: "Date",
								reqd: 1,
								default: frm.doc.senior_meeting_date || frappe.datetime.get_today(),
							},
							{
								fieldname: "senior",
								label: __("Assigned Senior"),
								fieldtype: "Link",
								options: "User",
								reqd: 1,
								default: frm.doc.assigned_senior || "",
								get_query: () => ({
									query: "sagar_lifts.sagar_lifts.sales_permissions.users_with_role",
									filters: { role: "SL Sales Senior" },
								}),
							},
							{
								fieldname: "notes",
								label: __("Approval Notes"),
								fieldtype: "Small Text",
							},
						],
						primary_action_label: __("Approve & Notify Senior"),
						primary_action(values) {
							frappe.call({
								method: "sagar_lifts.sagar_lifts.doc_events.approve_quotation_meeting",
								args: {
									quotation: frm.doc.name,
									meeting_date: values.meeting_date,
									senior: values.senior,
									notes: values.notes,
								},
								freeze: true,
								callback() {
									d.hide();
									frm.reload_doc();
									frappe.show_alert({ message: __("Meeting approved and Senior notified"), indicator: "green" });
								},
							});
						},
					});
					d.show();
				}, __("Follow Up"));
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

		if (
			(frappe.user.has_role("SL Admin") || frappe.user.has_role("SL Sales Admin")) &&
			frappe.model.can_create("SL Incentive Record")
		) {
			frm.add_custom_button(__("SL Incentive Record"), () => {
				frappe
					.call("sagar_lifts.sagar_lifts.doc_events.get_incentive_record_values_from_quotation", {
						quotation: frm.doc.name,
					})
					.then(({ message }) => {
						frappe.new_doc("SL Incentive Record", message || {});
					});
			}, __("Create"));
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
