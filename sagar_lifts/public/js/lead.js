// Callers work a lead and ask for a quotation; they never create the
// Customer/Opportunity/Quotation/Prospect that ERPNext's Create menu offers
// (Sales Admin and the Senior team do). Hide those for a caller and give them
// the one action that is theirs: a Quotation Request.
const SL_LEAD_CALLER_HIDE = ["Customer", "Opportunity", "Quotation", "Prospect"];
const SL_LEAD_PRIVILEGED = ["SL Admin", "SL Management", "SL Sales Admin", "SL Sales Senior", "SL Sales Supervisor", "System Manager"];

frappe.ui.form.on("Lead", {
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
	refresh(frm) {
		if (frm.is_new()) return;

		if (frm.perm?.[0]?.write) {
			frm.add_custom_button(__("Log Call"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Log Call"),
					fields: [
						{
							fieldname: "notes",
							label: __("Call Notes / Outcome"),
							fieldtype: "Small Text",
							reqd: 1,
						},
						{
							fieldname: "next_follow_up_date",
							label: __("Next Follow Up Date"),
							fieldtype: "Date",
							default: frm.doc.next_follow_up_date || "",
						},
						{
							fieldname: "lead_quality",
							label: __("Lead Quality"),
							fieldtype: "Select",
							options: "\nA Hot\nB Good\nC Average\nD Weak",
							default: frm.doc.lead_quality || "",
						},
					],
					primary_action_label: __("Save Call Log"),
					primary_action(values) {
						frappe.call({
							method: "sagar_lifts.sagar_lifts.doc_events.log_lead_call",
							args: {
								lead: frm.doc.name,
								notes: values.notes,
								next_follow_up_date: values.next_follow_up_date,
								lead_quality: values.lead_quality,
							},
							freeze: true,
							callback() {
								d.hide();
								frm.reload_doc();
								frappe.show_alert({ message: __("Call logged to comments chain"), indicator: "green" });
							},
						});
					},
				});
				d.show();
			});

			frm.add_custom_button(__("Schedule Meeting"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Schedule Meeting"),
					fields: [
						{
							fieldname: "meeting_date",
							label: __("Meeting Date"),
							fieldtype: "Date",
							reqd: 1,
							default: frm.doc.meeting_date || frappe.datetime.get_today(),
						},
						{
							fieldname: "senior",
							label: __("Assigned Senior"),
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
					primary_action_label: __("Schedule"),
					primary_action(values) {
						frappe.call({
							method: "sagar_lifts.sagar_lifts.doc_events.schedule_lead_meeting",
							args: {
								lead: frm.doc.name,
								meeting_date: values.meeting_date,
								senior: values.senior,
								notes: values.notes,
							},
							freeze: true,
							callback() {
								d.hide();
								frm.reload_doc();
								frappe.show_alert({ message: __("Meeting scheduled"), indicator: "green" });
							},
						});
					},
				});
				d.show();
			});
		}

		const canReassign = ["SL Admin", "SL Management", "SL Sales Admin", "SL Sales Supervisor", "System Manager"].some(
			(r) => frappe.user.has_role(r)
		);
		frm.set_df_property("assigned_caller", "read_only", canReassign ? 0 : 1);
		frm.set_df_property("assigned_senior", "read_only", canReassign || frappe.user.has_role("SL Caller") ? 0 : 1);

		if (frm.perm?.[0]?.write) {
			frm.add_custom_button(__("Request Meeting"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Request Senior Meeting"),
					fields: [
						{
							fieldname: "meeting_date",
							label: __("Requested Meeting Date"),
							fieldtype: "Date",
							reqd: 1,
							default: frm.doc.meeting_date || frappe.datetime.get_today(),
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
							method: "sagar_lifts.sagar_lifts.doc_events.request_lead_meeting",
							args: {
								lead: frm.doc.name,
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
			});
		}

		if (canReassign && frm.doc.assigned_senior && frm.doc.meeting_approval_status === "Pending Approval") {
			frm.add_custom_button(__("Approve Meeting"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Approve Meeting & Assign Senior"),
					fields: [
						{
							fieldname: "meeting_date",
							label: __("Meeting Date"),
							fieldtype: "Date",
							reqd: 1,
							default: frm.doc.meeting_date || frappe.datetime.get_today(),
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
							method: "sagar_lifts.sagar_lifts.doc_events.approve_lead_meeting",
							args: {
								lead: frm.doc.name,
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
			});
		}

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
							args: { doctype: "Lead", name: frm.doc.name, notes: values.notes },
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
			});
		}

		if (canReassign && frm.perm?.[0]?.write) {
			frm.add_custom_button(__("Reassign Caller"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Reassign Lead Caller"),
					fields: [
						{
							fieldname: "caller",
							label: __("New Caller"),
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
							fieldname: "reason",
							label: __("Reason / Handover Note"),
							fieldtype: "Small Text",
						},
					],
					primary_action_label: __("Reassign"),
					primary_action(values) {
						frappe.call({
							method: "sagar_lifts.sagar_lifts.doc_events.reassign_lead_caller",
							args: {
								lead: frm.doc.name,
								caller: values.caller,
								reason: values.reason,
							},
							freeze: true,
							callback() {
								d.hide();
								frm.reload_doc();
								frappe.show_alert({ message: __("Caller reassigned"), indicator: "green" });
							},
						});
					},
				});
				d.show();
			});
		}

		if (frappe.model.can_create("SL Quotation Request")) {
			frm.add_custom_button(
				__("Quotation Request"),
				() => frappe.new_doc("SL Quotation Request", { lead_reference: frm.doc.name }),
				__("Create")
			);
		}

		const isCallerOnly =
			frappe.user.has_role("SL Caller") && !SL_LEAD_PRIVILEGED.some((r) => frappe.user.has_role(r));
		setTimeout(() => {
			frm.remove_custom_button(__("Add to Prospect"), __("Action"));
			if (isCallerOnly) {
				// Frappe's own Lead script adds these on refresh too — remove after it has run.
				SL_LEAD_CALLER_HIDE.forEach((b) => frm.remove_custom_button(__(b), __("Create")));
			}
			const placeCommentBox = () => {
				const $commentBox = frm.footer?.wrapper?.find(".comment-box");
				const $allAct = frm.fields_dict.all_activities_html?.$wrapper;
				if ($commentBox?.length && $allAct?.length) {
					$commentBox.removeClass("hide").show().insertBefore($allAct);
					frm.comment_box?.$wrapper?.show();
				}
			};
			placeCommentBox();
			setTimeout(placeCommentBox, 250);
		}, 0);
	},
});
