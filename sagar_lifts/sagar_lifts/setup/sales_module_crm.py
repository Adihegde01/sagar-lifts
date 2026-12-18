"""Sagar Lifts Sales Module — CRM Lead/Opportunity customisation.

Adds a "Sagar Lifts Sales" tab to the standard (classic ERPNext) Lead and
Opportunity doctypes, per the Sales Module Guide Section 4.3/4.4. Fields are
inserted after "notes" so the new tab lands right before the native
Dashboard tab. Role structure here follows the flat SL Sales/SL Admin roles
already in use (roles.py), not the guide's literal 5-tier SL
Scouter/Caller/Supervisor/Senior/Admin breakdown.
"""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

CUSTOM_FIELDS = {
	"Lead": [
		{
			"fieldname": "sl_sales_tab",
			"label": "Sagar Lifts Sales",
			"fieldtype": "Tab Break",
			"insert_after": "",
		},
		# --- Lead Tracking ------------------------------------------------
		{
			"fieldname": "sl_lead_tracking_section",
			"label": "Lead Tracking",
			"fieldtype": "Section Break",
			"insert_after": "sl_sales_tab",
		},
		{
			"fieldname": "customer_name",
			"label": "Customer Name",
			"fieldtype": "Data",
			"insert_after": "sl_lead_tracking_section",
		},
		{
			"fieldname": "scout_report_reference",
			"label": "Scout Report Reference",
			"fieldtype": "Link",
			"options": "SL Scout Report",
			"insert_after": "customer_name",
		},
		{
			"fieldname": "assigned_caller",
			"label": "Assigned Caller",
			"fieldtype": "Link",
			"options": "User",
			"insert_after": "scout_report_reference",
		},
		{
			"fieldname": "change_caller_btn",
			"label": "Change Caller",
			"fieldtype": "Button",
			"insert_after": "assigned_caller",
		},
		{
			"fieldname": "sl_lead_tracking_col",
			"fieldtype": "Column Break",
			"insert_after": "change_caller_btn",
		},
		{
			"fieldname": "lead_quality",
			"label": "Lead Quality",
			"fieldtype": "Select",
			"options": "\nA Hot\nB Good\nC Average\nD Weak",
			"insert_after": "sl_lead_tracking_col",
		},
		# --- Developer and Site (mirrors SL Quotation Request) ---------------
		{
			"fieldname": "sl_developer_site_section",
			"label": "Developer and Site",
			"fieldtype": "Section Break",
			"insert_after": "lead_quality",
		},
		{
			"fieldname": "developer_name",
			"label": "Developer Name",
			"fieldtype": "Data",
			"insert_after": "sl_developer_site_section",
		},
		{
			"fieldname": "developer_company",
			"label": "Developer Company",
			"fieldtype": "Data",
			"insert_after": "developer_name",
		},
		{
			"fieldname": "developer_contact_name",
			"label": "Developer Contact Name",
			"fieldtype": "Data",
			"insert_after": "developer_company",
		},
		{
			"fieldname": "developer_contact_number",
			"label": "Developer Contact Number",
			"fieldtype": "Data",
			"insert_after": "developer_contact_name",
		},
		{
			"fieldname": "developer_email",
			"label": "Developer Email",
			"fieldtype": "Data",
			"insert_after": "developer_contact_number",
		},
		{
			"fieldname": "sl_developer_site_col",
			"fieldtype": "Column Break",
			"insert_after": "developer_email",
		},
		{
			"fieldname": "developer_gstin",
			"label": "Developer GSTIN",
			"fieldtype": "Data",
			"insert_after": "sl_developer_site_col",
		},
		{
			"fieldname": "developer_office_address",
			"label": "Developer Office Address",
			"fieldtype": "Small Text",
			"insert_after": "developer_gstin",
		},
		{
			"fieldname": "site_name",
			"label": "Site Name",
			"fieldtype": "Data",
			"insert_after": "developer_office_address",
		},
		{
			"fieldname": "site_address",
			"label": "Site Address",
			"fieldtype": "Small Text",
			"insert_after": "site_name",
		},
		{
			"fieldname": "site_city",
			"label": "Site City",
			"fieldtype": "Data",
			"insert_after": "site_address",
		},
		# --- Requirement ----------------------------------------------------
		{
			"fieldname": "sl_site_requirement_section",
			"label": "Requirement",
			"fieldtype": "Section Break",
			"insert_after": "site_city",
		},
		{
			"fieldname": "proposed_building_height_floors",
			"label": "Proposed Building Height (floors)",
			"fieldtype": "Int",
			"insert_after": "sl_site_requirement_section",
		},
		{
			"fieldname": "estimated_lifts_required",
			"label": "Estimated Lifts Required",
			"fieldtype": "Int",
			"insert_after": "proposed_building_height_floors",
		},
		{
			"fieldname": "estimated_height_m",
			"label": "Estimated Height (m)",
			"fieldtype": "Float",
			"insert_after": "estimated_lifts_required",
		},
		{
			"fieldname": "sl_site_requirement_col",
			"fieldtype": "Column Break",
			"insert_after": "estimated_height_m",
		},
		{
			"fieldname": "estimated_contract_value",
			"label": "Estimated Contract Value (₹)",
			"fieldtype": "Currency",
			"insert_after": "sl_site_requirement_col",
		},
		{
			"fieldname": "competitor_at_site",
			"label": "Competitor at Site",
			"fieldtype": "Check",
			"insert_after": "estimated_contract_value",
		},
		{
			"fieldname": "competitor_name",
			"label": "Competitor Name",
			"fieldtype": "Data",
			"depends_on": "competitor_at_site",
			"insert_after": "competitor_at_site",
		},
		# --- Follow Up --------------------------------------------------------
		{
			"fieldname": "sl_follow_up_section",
			"label": "Follow Up",
			"fieldtype": "Section Break",
			"insert_after": "competitor_name",
		},
		{
			"fieldname": "first_call_date",
			"label": "First Call Date",
			"fieldtype": "Date",
			"insert_after": "sl_follow_up_section",
		},
		{
			"fieldname": "last_follow_up_date",
			"label": "Last Follow Up Date",
			"fieldtype": "Date",
			"insert_after": "first_call_date",
		},
		{
			"fieldname": "next_follow_up_date",
			"label": "Next Follow Up Date",
			"fieldtype": "Date",
			"insert_after": "last_follow_up_date",
		},
		{
			"fieldname": "follow_up_count",
			"label": "Follow Up Count",
			"fieldtype": "Int",
			"insert_after": "next_follow_up_date",
		},
		{
			"fieldname": "sl_follow_up_col",
			"fieldtype": "Column Break",
			"insert_after": "follow_up_count",
		},
		{
			"fieldname": "meeting_scheduled",
			"label": "Meeting Scheduled",
			"fieldtype": "Check",
			"hidden": 1,
			"insert_after": "sl_follow_up_col",
		},
		{
			"fieldname": "meeting_date",
			"label": "Meeting Date",
			"fieldtype": "Date",
			"hidden": 1,
			"depends_on": "meeting_scheduled",
			"insert_after": "meeting_scheduled",
		},
		{
			"fieldname": "meeting_outcome",
			"label": "Meeting Outcome",
			"fieldtype": "Select",
			"options": "\nVery Positive\nPositive\nNeutral\nNeeds Follow Up\nNot Interested\nLost",
			"insert_after": "meeting_date",
		},
		{
			"fieldname": "second_meeting_required",
			"label": "Second Meeting Required",
			"fieldtype": "Check",
			"insert_after": "meeting_outcome",
		},
		{
			"fieldname": "senior_meeting_required",
			"label": "Meeting Required",
			"fieldtype": "Check",
			"insert_after": "second_meeting_required",
		},
		{
			"fieldname": "meeting_approval_status",
			"label": "Meeting Approval Status",
			"fieldtype": "Select",
			"options": "\nPending Approval\nApproved\nRejected",
			"read_only": 1,
			"depends_on": "eval:doc.meeting_scheduled || doc.senior_meeting_required || doc.assigned_senior",
			"insert_after": "senior_meeting_required",
		},
		{
			"fieldname": "assigned_senior",
			"label": "Assigned Person",
			"fieldtype": "Link",
			"options": "User",
			"depends_on": "senior_meeting_required",
			"insert_after": "meeting_approval_status",
		},
		{
			"fieldname": "senior_meeting_date",
			"label": "Meeting Date",
			"fieldtype": "Date",
			"depends_on": "senior_meeting_required",
			"insert_after": "assigned_senior",
		},
		{
			"fieldname": "senior_meeting_notes",
			"label": "Meeting Notes",
			"fieldtype": "Small Text",
			"depends_on": "senior_meeting_required",
			"insert_after": "senior_meeting_date",
		},
		# --- Admin Processing ---------------------------------------------------
		{
			"fieldname": "sl_lead_admin_section",
			"label": "Admin Processing",
			"fieldtype": "Section Break",
			"insert_after": "senior_meeting_notes",
		},
		{
			"fieldname": "admin_to_attend_closure",
			"label": "Admin to Attend Closure",
			"fieldtype": "Check",
			"insert_after": "sl_lead_admin_section",
		},
		{
			"fieldname": "quotation_request_submitted",
			"label": "Quotation Request Submitted",
			"fieldtype": "Check",
			"insert_after": "admin_to_attend_closure",
		},
		{
			"fieldname": "quotation_number",
			"label": "Quotation Number",
			"fieldtype": "Data",
			"insert_after": "quotation_request_submitted",
		},
		{
			"fieldname": "sl_lead_admin_col",
			"fieldtype": "Column Break",
			"insert_after": "quotation_number",
		},
		{
			"fieldname": "caller_remarks",
			"label": "Caller Remarks",
			"fieldtype": "Small Text",
			"insert_after": "sl_lead_admin_col",
		},
		{
			"fieldname": "senior_remarks",
			"label": "Senior Remarks",
			"fieldtype": "Small Text",
			"insert_after": "caller_remarks",
		},
		{
			"fieldname": "sl_details_tab",
			"label": "Details",
			"fieldtype": "Tab Break",
			"hidden": 1,
			"insert_after": "senior_remarks",
		},
	],
	"Opportunity": [
		{
			"fieldname": "sl_sales_tab",
			"label": "Sagar Lifts Sales",
			"fieldtype": "Tab Break",
			"insert_after": "",
		},
		# --- Quotation & Site -----------------------------------------------
		{
			"fieldname": "sl_quotation_site_section",
			"label": "Quotation and Site",
			"fieldtype": "Section Break",
			"insert_after": "sl_sales_tab",
		},
		{
			"fieldname": "quotation_request_reference",
			"label": "Quotation Request Reference",
			"fieldtype": "Link",
			"options": "SL Quotation Request",
			"insert_after": "sl_quotation_site_section",
		},
		{
			"fieldname": "quotation_reference",
			"label": "Quotation Reference",
			"fieldtype": "Link",
			"options": "Quotation",
			"insert_after": "quotation_request_reference",
		},
		{
			"fieldname": "site_name",
			"label": "Site Name",
			"fieldtype": "Data",
			"insert_after": "quotation_reference",
		},
		{
			"fieldname": "lift_type",
			"label": "Lift Type",
			"fieldtype": "Select",
			"options": "\nConstruction\nPermanent\nRe-erection\nAMC Only",
			"insert_after": "site_name",
		},
		{
			"fieldname": "sl_quotation_site_col",
			"fieldtype": "Column Break",
			"insert_after": "lift_type",
		},
		{
			"fieldname": "number_of_lifts",
			"label": "Number of Lifts",
			"fieldtype": "Int",
			"insert_after": "sl_quotation_site_col",
		},
		{
			"fieldname": "estimated_height_m",
			"label": "Estimated Height (m)",
			"fieldtype": "Float",
			"insert_after": "number_of_lifts",
		},
		{
			"fieldname": "estimated_contract_value",
			"label": "Estimated Contract Value (₹)",
			"fieldtype": "Currency",
			"insert_after": "estimated_height_m",
		},
		# --- Closure ------------------------------------------------------------
		{
			"fieldname": "sl_closure_section",
			"label": "Closure",
			"fieldtype": "Section Break",
			"insert_after": "estimated_contract_value",
		},
		{
			"fieldname": "closure_meeting_done",
			"label": "Closure Meeting Done",
			"fieldtype": "Check",
			"insert_after": "sl_closure_section",
		},
		{
			"fieldname": "closure_meeting_date",
			"label": "Closure Meeting Date",
			"fieldtype": "Date",
			"depends_on": "closure_meeting_done",
			"insert_after": "closure_meeting_done",
		},
		{
			"fieldname": "closure_meeting_attendees",
			"label": "Closure Meeting Attendees",
			"fieldtype": "Small Text",
			"insert_after": "closure_meeting_date",
		},
		{
			"fieldname": "admin_attended_closure",
			"label": "Admin Attended Closure",
			"fieldtype": "Check",
			"insert_after": "closure_meeting_attendees",
		},
		{
			"fieldname": "sl_closure_col",
			"fieldtype": "Column Break",
			"insert_after": "admin_attended_closure",
		},
		{
			"fieldname": "order_confirmed",
			"label": "Order Confirmed",
			"fieldtype": "Check",
			"insert_after": "sl_closure_col",
		},
		{
			"fieldname": "sales_order_number",
			"label": "Sales Order Number",
			"fieldtype": "Link",
			"options": "Sales Order",
			"insert_after": "order_confirmed",
		},
		{
			"fieldname": "order_confirmed_date",
			"label": "Order Confirmed Date",
			"fieldtype": "Date",
			"depends_on": "order_confirmed",
			"insert_after": "sales_order_number",
		},
		# --- Team Involvement -----------------------------------------------
		{
			"fieldname": "sl_team_involvement_section",
			"label": "Team Involvement",
			"fieldtype": "Section Break",
			"insert_after": "order_confirmed_date",
		},
		{
			"fieldname": "scouter_involved",
			"label": "Scouter Involved",
			"fieldtype": "Check",
			"insert_after": "sl_team_involvement_section",
		},
		{
			"fieldname": "scouter_name",
			"label": "Scouter Name",
			"fieldtype": "Link",
			"options": "User",
			"depends_on": "scouter_involved",
			"insert_after": "scouter_involved",
		},
		{
			"fieldname": "caller_involved",
			"label": "Caller Involved",
			"fieldtype": "Check",
			"insert_after": "scouter_name",
		},
		{
			"fieldname": "caller_name",
			"label": "Caller Name",
			"fieldtype": "Link",
			"options": "User",
			"depends_on": "caller_involved",
			"insert_after": "caller_involved",
		},
		{
			"fieldname": "sl_team_involvement_col",
			"fieldtype": "Column Break",
			"insert_after": "caller_name",
		},
		{
			"fieldname": "senior_involved",
			"label": "Senior Involved",
			"fieldtype": "Check",
			"insert_after": "sl_team_involvement_col",
		},
		{
			"fieldname": "senior_name",
			"label": "Senior Name",
			"fieldtype": "Link",
			"options": "User",
			"depends_on": "senior_involved",
			"insert_after": "senior_involved",
		},
		{
			"fieldname": "admin_involved",
			"label": "Admin Involved",
			"fieldtype": "Check",
			"insert_after": "senior_name",
		},
		# --- Incentive & Lost Tracking -----------------------------------------
		{
			"fieldname": "sl_incentive_lost_section",
			"label": "Incentive and Lost Tracking",
			"fieldtype": "Section Break",
			"insert_after": "admin_involved",
		},
		{
			"fieldname": "incentive_record_created",
			"label": "Incentive Record Created",
			"fieldtype": "Check",
			"insert_after": "sl_incentive_lost_section",
		},
		{
			"fieldname": "incentive_record_number",
			"label": "Incentive Record Number",
			"fieldtype": "Data",
			"insert_after": "incentive_record_created",
		},
		{
			"fieldname": "sl_incentive_lost_col",
			"fieldtype": "Column Break",
			"insert_after": "incentive_record_number",
		},
		{
			"fieldname": "lost_reason",
			"label": "Lost Reason",
			"fieldtype": "Select",
			"options": "\nPrice Too High\nCompetitor Preferred\nProject Delayed\nProject Cancelled\nNo Response\nBudget Cut",
			"insert_after": "sl_incentive_lost_col",
		},
		{
			"fieldname": "lost_to_competitor",
			"label": "Lost to Competitor",
			"fieldtype": "Data",
			"depends_on": "eval:doc.lost_reason==\"Competitor Preferred\"",
			"insert_after": "lost_reason",
		},
	],
	# Sales guide 7.3: the Quotation links back to the request it answers;
	# submitting it marks the request Quotation Generated (doc_events).
	"Quotation": [
		{
			"fieldname": "quotation_request",
			"label": "Quotation Request",
			"fieldtype": "Link",
			"options": "SL Quotation Request",
			"insert_after": "party_name",
		},
		{
			"fieldname": "site_name",
			"label": "Site Name",
			"fieldtype": "Data",
			"fetch_from": "quotation_request.site_name",
			"fetch_if_empty": 1,
			"insert_after": "quotation_request",
		},
		{
			"fieldname": "lift_type",
			"label": "Lift Type",
			"fieldtype": "Select",
			"options": "\nConstruction Lift\nReinstalling of Construction Lift\nFire Evacuation Lift\nHome Lift\nPassenger Lift\nGoods Lift\nCar Lift\nDumb Waiter Lift\nAMC Only",
			"insert_after": "site_name",
		},
		{
			"fieldname": "sl_construction_lift_section",
			"label": "Construction Lift Technical Specification & Offer",
			"fieldtype": "Section Break",
			"depends_on": "eval:doc.lift_type == 'Construction Lift'",
			"insert_after": "amended_from",
		},
		{
			"fieldname": "cl_capacity",
			"label": "Capacity",
			"fieldtype": "Data",
			"default": "1000 Kg",
			"insert_after": "sl_construction_lift_section",
		},
		{
			"fieldname": "cl_travel",
			"label": "Travel",
			"fieldtype": "Data",
			"default": "60 Mtrs",
			"insert_after": "cl_capacity",
		},
		{
			"fieldname": "cl_lift_shaft",
			"label": "Lift Shaft",
			"fieldtype": "Data",
			"default": "As per availability on the Site",
			"insert_after": "cl_travel",
		},
		{
			"fieldname": "cl_cage",
			"label": "Cage",
			"fieldtype": "Small Text",
			"default": "MS Powder Coated Finish Cabin\nCabin Size : approx 4' x 5' x 7'6\"",
			"insert_after": "cl_lift_shaft",
		},
		{
			"fieldname": "cl_cage_door",
			"label": "Cage Door",
			"fieldtype": "Data",
			"default": "MS Manual Collapsible",
			"insert_after": "cl_cage",
		},
		{
			"fieldname": "cl_speed",
			"label": "Speed",
			"fieldtype": "Data",
			"default": "0.6 Mtrs/Sec.",
			"insert_after": "cl_cage_door",
		},
		{
			"fieldname": "cl_machine_unit",
			"label": "Machine Unit",
			"fieldtype": "Small Text",
			"default": "S-4 duty motor suitable for 120 start/stops per hour, coupled with lift duty gearbox, fail safe brake, pulley and pedestal all mounted on M.S. channel base.",
			"insert_after": "cl_speed",
		},
		{
			"fieldname": "cl_machine_room",
			"label": "Machine Room",
			"fieldtype": "Data",
			"default": "Temporary Machine Room inside Lift Shaft",
			"insert_after": "cl_machine_unit",
		},
		{
			"fieldname": "cl_guides",
			"label": "Guides",
			"fieldtype": "Data",
			"default": "Machined 'T' section for smooth movement.",
			"insert_after": "cl_machine_room",
		},
		{
			"fieldname": "cl_control",
			"label": "Control",
			"fieldtype": "Data",
			"default": "Standard Control Panel with UP, DOWN & STOP Arrangements",
			"insert_after": "cl_guides",
		},
		{
			"fieldname": "sl_construction_lift_col",
			"fieldtype": "Column Break",
			"insert_after": "cl_control",
		},
		{
			"fieldname": "cl_control_room",
			"label": "Control Room",
			"fieldtype": "Data",
			"default": "Control Panel to be placed in suitable location near Lift Shaft",
			"insert_after": "sl_construction_lift_col",
		},
		{
			"fieldname": "cl_landing_doors",
			"label": "Landing Doors",
			"fieldtype": "Data",
			"default": "Safety Landing Protection Door of 5' Height to be fabricated by Client",
			"insert_after": "cl_control_room",
		},
		{
			"fieldname": "cl_safety_compliance",
			"label": "Safety & Compliance",
			"fieldtype": "Small Text",
			"default": "Safety Limit Switches. ISI Specification Lift Duty Rope. Safety Buffer. Speed Governor.",
			"insert_after": "cl_landing_doors",
		},
		{
			"fieldname": "cl_price_and_taxes",
			"label": "Price & Taxes",
			"fieldtype": "Small Text",
			"default": "Above Specification Lift with Erection in single Stage would cost Rs 9,50,000/- + 18% GST\nEach Extra stage would cost Rs 50,000/- + 18%",
			"insert_after": "cl_safety_compliance",
		},
		{
			"fieldname": "cl_terms_of_payment",
			"label": "Terms of Payment",
			"fieldtype": "Small Text",
			"default": "30% Advance.\n60% Against Material Delivery.\n10% Against Erection.",
			"insert_after": "cl_price_and_taxes",
		},
		{
			"fieldname": "cl_delivery_and_erection",
			"label": "Delivery & Erection",
			"fieldtype": "Small Text",
			"default": "Delivery of material within 3 - 4 weeks from Advance Receipt and Drawing Approved.\nErection within 3 - 4 weeks from Lift Shaft Ready / Clear.",
			"insert_after": "cl_terms_of_payment",
		},
		{
			"fieldname": "cl_free_maintenance",
			"label": "Free Maintenance",
			"fieldtype": "Small Text",
			"default": "6 Months Free Ordinary Maintenance from Completion of Erection. Further per month Rs 4000/- + 18% GST",
			"insert_after": "cl_delivery_and_erection",
		},
		{
			"fieldname": "cl_customer_scope",
			"label": "Customer Scope",
			"fieldtype": "Small Text",
			"default": "Heavy Scaffolding for Erection as per Drawing submitted by SCL\nMinor Civil Works as required\nMachine Room Protection against Water Leakages, Dirt, Willful Damage Etc\nProvide Temporary Store Room at site for Material and Tools\nIII Phase Power Supply in M/C Room – 10 Sq.MM - 4 Core Armor Type Copper Cable\nWarai / Mathadi Charges in Client Scope\nSafety Landing Protection Door of 5' Height on all floors",
			"insert_after": "cl_free_maintenance",
		},
		{
			"fieldname": "cl_general_terms",
			"label": "General Terms",
			"fieldtype": "Small Text",
			"default": "Order Process will be started only after Advance Received from Client.\nLift Shaft to be CLEAR as per Site Requirement points shared by SCL to Client.\nErection will be started after Material Payment is Received from Client.\n3rd Party Inspection to be Done only after Client Scopes Safety Points are CLEAR.",
			"insert_after": "cl_customer_scope",
		},
		{
			"fieldname": "sl_reinstall_lift_section",
			"label": "Reinstalling of Construction Lift Offer",
			"fieldtype": "Section Break",
			"depends_on": "eval:doc.lift_type == 'Reinstalling of Construction Lift'",
			"insert_after": "cl_general_terms",
		},
		{
			"fieldname": "rc_scope_of_work",
			"label": "Scope of Work",
			"fieldtype": "Small Text",
			"default": "A) Carrying out Re-Erection of construction purpose men & material lift for Existing Height with available Material at subject site like machine, motor, control panel, Guides, Car frame, C'wt frame, cabin, platform, car gate, load etc.\nAlso including supplying and fixing of new material like electric cables, Car & C'Wt brackets, fastener, hardware, new wiring material, limit switches, car gate switch, car shoe, counter shoe, thimble, break liner etc. This also includes alteration in I-Beam, Channels to fix machine and buffer unit from old lift shaft to new lift shaft.",
			"insert_after": "sl_reinstall_lift_section",
		},
		{
			"fieldname": "rc_price",
			"label": "Price",
			"fieldtype": "Small Text",
			"default": "Re-Erection Work of lift in Single stage would cost Rs.4,90,000/- + 18% GST\nEach extra stage would cost Rs 50,000/- + 18% GST",
			"insert_after": "rc_scope_of_work",
		},
		{
			"fieldname": "rc_payment_terms",
			"label": "Payment Terms",
			"fieldtype": "Small Text",
			"default": "30% Advance with Work Order\n60% After Completion of Erection before Hand Over.\n10% Against Handover\nTerms of Payment is not on Prorata Basis.",
			"insert_after": "rc_price",
		},
		{
			"fieldname": "sl_reinstall_lift_col",
			"fieldtype": "Column Break",
			"insert_after": "rc_payment_terms",
		},
		{
			"fieldname": "rc_free_maintenance",
			"label": "Free Maintenance",
			"fieldtype": "Small Text",
			"default": "06 Months Free Ordinary Maintenance.\nFurther Maintenance Charges per month will be Rs.4000/- + 18% GST.",
			"insert_after": "sl_reinstall_lift_col",
		},
		{
			"fieldname": "rc_work_not_included",
			"label": "Work Not Included",
			"fieldtype": "Small Text",
			"default": "Scaffolding for Erection as per Drawing submitted by SCL.\n3 Phase Power Supply in Machine room with separate MCB, ELCB, Cabling.\nSafety Landing Protection Door on Each Floor.\nEnclosure and Protection of Machine Room from Top.\nProvide Temporary Store Room at site for Material and Tools.\nWarai / Mathadi Charges in Client Scope.\nTransportation Charges under Client Scope.",
			"insert_after": "rc_free_maintenance",
		},
		{
			"fieldname": "rc_general_terms",
			"label": "General Terms",
			"fieldtype": "Small Text",
			"default": "3rd Party Inspection to be done only after Clients Scope Safety Points are cleared.\nIf any major parts like Machine, Motor, Wire Ropes, Guides, Cabin etc found missing or not usable, same will be shown to concern Site in Charge and work will be carried out at Extra Cost after Confirmation.",
			"insert_after": "rc_work_not_included",
		},
		{
			"fieldname": "sl_fire_evac_section",
			"label": "Fire Evacuation Lift Specification & Commercial Bid",
			"fieldtype": "Section Break",
			"depends_on": "eval:doc.lift_type == 'Fire Evacuation Lift'",
			"insert_after": "rc_general_terms",
		},
		{
			"fieldname": "fe_product",
			"label": "Product",
			"fieldtype": "Data",
			"default": "FIRE EVACUATION ELEVATOR",
			"insert_after": "sl_fire_evac_section",
		},
		{
			"fieldname": "fe_capacity",
			"label": "Capacity (kgs)",
			"fieldtype": "Data",
			"default": "1000 Kgs, 15 persons",
			"insert_after": "fe_product",
		},
		{
			"fieldname": "fe_speed",
			"label": "Speed (mps)",
			"fieldtype": "Data",
			"default": "2.0 mps",
			"insert_after": "fe_capacity",
		},
		{
			"fieldname": "fe_rise",
			"label": "Rise (m)",
			"fieldtype": "Data",
			"default": "About 133 mtr, G,1,2,3,….36",
			"insert_after": "fe_speed",
		},
		{
			"fieldname": "fe_stops_openings",
			"label": "Stops / Openings",
			"fieldtype": "Data",
			"default": "37 Stops / 37 Opening - all opening same side",
			"insert_after": "fe_rise",
		},
		{
			"fieldname": "fe_controller_type",
			"label": "Controller Type",
			"fieldtype": "Data",
			"default": "Advanced Microprocessor Based",
			"insert_after": "fe_stops_openings",
		},
		{
			"fieldname": "fe_power_supply",
			"label": "Power Supply",
			"fieldtype": "Data",
			"default": "400/415 Volts (3 Phase AC), 50 cycle, Alternating current",
			"insert_after": "fe_controller_type",
		},
		{
			"fieldname": "fe_lighting_supply",
			"label": "Lighting Supply",
			"fieldtype": "Data",
			"default": "230 Volts, Single Phase, 50 cycles.",
			"insert_after": "fe_power_supply",
		},
		{
			"fieldname": "fe_operation",
			"label": "Operation",
			"fieldtype": "Data",
			"default": "Full collective operation (Simplex)",
			"insert_after": "fe_lighting_supply",
		},
		{
			"fieldname": "fe_car_group",
			"label": "Car Group",
			"fieldtype": "Data",
			"default": "One car (Simplex)",
			"insert_after": "fe_operation",
		},
		{
			"fieldname": "fe_machine",
			"label": "Machine",
			"fieldtype": "Small Text",
			"default": "Gearless Machine suitable for 180 starts/stops per hour, pedestal all mounted on M.S. Channel base in Machine Room",
			"insert_after": "fe_car_group",
		},
		{
			"fieldname": "fe_guides",
			"label": "Guides",
			"fieldtype": "Data",
			"default": "Machined 'T' section for smooth movement.",
			"insert_after": "fe_machine",
		},
		{
			"fieldname": "fe_car_finish",
			"label": "Car Finish",
			"fieldtype": "Data",
			"default": "SS Hairline Finish with False Ceiling, Blower Fan & Light",
			"insert_after": "fe_guides",
		},
		{
			"fieldname": "fe_flooring",
			"label": "Flooring",
			"fieldtype": "Data",
			"default": "20mm Recess in Cabin, Flooring By Client",
			"insert_after": "fe_car_finish",
		},
		{
			"fieldname": "fe_car_door",
			"label": "Car Door Type & Finish",
			"fieldtype": "Data",
			"default": "Automatic Centre Opening in SS Hairline Finish with Vision Panel",
			"insert_after": "fe_flooring",
		},
		{
			"fieldname": "fe_landing_doors",
			"label": "Landing Doors Type & Finish",
			"fieldtype": "Data",
			"default": "Automatic Centre Opening in SS Hairline Finish with Vision Panel",
			"insert_after": "fe_car_door",
		},
		{
			"fieldname": "fe_door_opening",
			"label": "Door Opening (W x H - mm)",
			"fieldtype": "Data",
			"default": "800 mm W x 2000 mm H",
			"insert_after": "fe_landing_doors",
		},
		{
			"fieldname": "sl_fire_evac_col",
			"fieldtype": "Column Break",
			"insert_after": "fe_door_opening",
		},
		{
			"fieldname": "fe_pit_depth",
			"label": "Pit Depth",
			"fieldtype": "Data",
			"default": "2000mm",
			"insert_after": "sl_fire_evac_col",
		},
		{
			"fieldname": "fe_overhead",
			"label": "Overhead",
			"fieldtype": "Data",
			"default": "4900 mm",
			"insert_after": "fe_pit_depth",
		},
		{
			"fieldname": "fe_hoistway_dimensions",
			"label": "Hoistway Dimensions (W x D - mm)",
			"fieldtype": "Data",
			"default": "2200 mm W x 2570 mm D",
			"insert_after": "fe_overhead",
		},
		{
			"fieldname": "fe_car_dimensions",
			"label": "Car Dimensions (W x D x H - mm)",
			"fieldtype": "Data",
			"default": "1500 mm W x 1800 mm D x 2200 mm H",
			"insert_after": "fe_hoistway_dimensions",
		},
		{
			"fieldname": "fe_standard_features",
			"label": "Standard Features",
			"fieldtype": "Small Text",
			"default": "Up/down arrow and floor position indicator at all landings & inside cabin, Manual Rescue Operation, Automatic Rescue operation in case of power failure, Auto Fan Cut Off, Emergency Light, Fireman Switch, Alarm Bell, Overload Indicator",
			"insert_after": "fe_car_dimensions",
		},
		{
			"fieldname": "fe_safety_compliance",
			"label": "Safety & Compliance",
			"fieldtype": "Small Text",
			"default": "Safety Limit Switches. ISI Specification Lift Duty Rope. Safety Governor Device, Safety Buffers. Trap Door in Machine Room",
			"insert_after": "fe_standard_features",
		},
		{
			"fieldname": "fe_cfo_compliance",
			"label": "Compliance to CFO Notification",
			"fieldtype": "Small Text",
			"default": "Two Way intercom in Car and at all Landings\nIOT Based Control Panel System\nEmergency Fireman Switch\nAll Electrical Cable of lifts – Fire Retardant with Low Smoke type\nAll Landing Doors are provided with Vision Panel.\nTwo Separate 2 hours fire resistance Test certificate shall be provided for Door Material & Glass.",
			"insert_after": "fe_safety_compliance",
		},
		{
			"fieldname": "fe_commercial_specs",
			"label": "Commercial Brief Specs",
			"fieldtype": "Data",
			"default": "Supply & Installation of 1000kgs - 2.0mps - 37 stops",
			"insert_after": "fe_cfo_compliance",
		},
		{
			"fieldname": "fe_qty",
			"label": "Qty",
			"fieldtype": "Int",
			"default": "1",
			"insert_after": "fe_commercial_specs",
		},
		{
			"fieldname": "fe_rate_per_elevator",
			"label": "Rate Per Elevator (Basic)",
			"fieldtype": "Currency",
			"default": "8700000",
			"insert_after": "fe_qty",
		},
		{
			"fieldname": "fe_gst_amount",
			"label": "GST @ 18%",
			"fieldtype": "Currency",
			"default": "1566000",
			"insert_after": "fe_rate_per_elevator",
		},
		{
			"fieldname": "fe_total_price",
			"label": "Total Price with GST",
			"fieldtype": "Currency",
			"default": "10266000",
			"insert_after": "fe_gst_amount",
		},
		{
			"fieldname": "fe_terms_of_payment",
			"label": "Terms of Payment",
			"fieldtype": "Small Text",
			"default": "30% Advance along with Work Order.\n30% against approved Drawing\n30% Against Intimation of Material Readiness before Delivery\n10% Against Completion of Work & Hand Over.",
			"insert_after": "fe_total_price",
		},
		{
			"fieldname": "fe_delivery_erection",
			"label": "Delivery & Erection",
			"fieldtype": "Small Text",
			"default": "Delivery of material within 16 weeks from Advance Receipt and Approved Drawing.\nErection within 12 Weeks from Lift Shaft ready after Work Order Confirmation",
			"insert_after": "fe_terms_of_payment",
		},
		{
			"fieldname": "fe_free_maintenance",
			"label": "Free Maintenance",
			"fieldtype": "Small Text",
			"default": "12 months Free Maintenance from Completion of Erection.\nFurther Comprehensive Maintenance charges will be 5% on contract value yearly.",
			"insert_after": "fe_delivery_erection",
		},
		{
			"fieldname": "fe_client_scope",
			"label": "Work Not Included / Client Scope",
			"fieldtype": "Small Text",
			"default": "Scaffolding for Erection as per Drawing submitted by SCL\nMinor Civil Works as required\nLift Shaft White Wash and Light Bulkheads\nProvide Temporary Store Room at site for Material and Tools\nFront wall for the entrance & decorative architrave\nElectrical power supply while working & for operation of the lift\nElectrical cabling along with ELCB & Main Switches near the Control Panel\nWarai / Mathadi Charges",
			"insert_after": "fe_free_maintenance",
		},
		{
			"fieldname": "fe_general_terms",
			"label": "General Terms",
			"fieldtype": "Small Text",
			"default": "Order Process will be started only after Advance Received from Client.\nLift Shaft to be CLEAR as per Site Requirement points shared by SCL to Client.\nErection will be started after Material Payment is received from Client.",
			"insert_after": "fe_client_scope",
		},
		{
			"fieldname": "sl_std_lift_section",
			"label": "Elevator Specification & Commercial Bid",
			"fieldtype": "Section Break",
			"depends_on": "eval:['Home Lift', 'Passenger Lift', 'Goods Lift', 'Car Lift', 'Dumb Waiter Lift'].includes(doc.lift_type)",
			"insert_after": "fe_general_terms",
		},
		{
			"fieldname": "sl_product",
			"label": "Product",
			"fieldtype": "Data",
			"insert_after": "sl_std_lift_section",
		},
		{
			"fieldname": "sl_capacity",
			"label": "Capacity (kgs)",
			"fieldtype": "Data",
			"insert_after": "sl_product",
		},
		{
			"fieldname": "sl_speed",
			"label": "Speed (mps)",
			"fieldtype": "Data",
			"insert_after": "sl_capacity",
		},
		{
			"fieldname": "sl_rise",
			"label": "Rise (m)",
			"fieldtype": "Data",
			"insert_after": "sl_speed",
		},
		{
			"fieldname": "sl_stops_openings",
			"label": "Stops / Openings",
			"fieldtype": "Data",
			"insert_after": "sl_rise",
		},
		{
			"fieldname": "sl_controller_type",
			"label": "Controller Type",
			"fieldtype": "Data",
			"insert_after": "sl_stops_openings",
		},
		{
			"fieldname": "sl_power_supply",
			"label": "Power Supply",
			"fieldtype": "Data",
			"insert_after": "sl_controller_type",
		},
		{
			"fieldname": "sl_lighting_supply",
			"label": "Lighting Supply",
			"fieldtype": "Data",
			"insert_after": "sl_power_supply",
		},
		{
			"fieldname": "sl_operation",
			"label": "Operation",
			"fieldtype": "Data",
			"insert_after": "sl_lighting_supply",
		},
		{
			"fieldname": "sl_car_group",
			"label": "Car Group",
			"fieldtype": "Data",
			"insert_after": "sl_operation",
		},
		{
			"fieldname": "sl_machine",
			"label": "Machine",
			"fieldtype": "Small Text",
			"insert_after": "sl_car_group",
		},
		{
			"fieldname": "sl_car_finish",
			"label": "Car Finish",
			"fieldtype": "Data",
			"insert_after": "sl_machine",
		},
		{
			"fieldname": "sl_flooring",
			"label": "Flooring",
			"fieldtype": "Data",
			"insert_after": "sl_car_finish",
		},
		{
			"fieldname": "sl_car_door_finish",
			"label": "Car Door Finish",
			"fieldtype": "Data",
			"insert_after": "sl_flooring",
		},
		{
			"fieldname": "sl_landing_doors_finish",
			"label": "Landing Doors Finish",
			"fieldtype": "Data",
			"insert_after": "sl_car_door_finish",
		},
		{
			"fieldname": "sl_std_lift_col",
			"fieldtype": "Column Break",
			"insert_after": "sl_landing_doors_finish",
		},
		{
			"fieldname": "sl_pit_depth",
			"label": "Pit Depth",
			"fieldtype": "Data",
			"insert_after": "sl_std_lift_col",
		},
		{
			"fieldname": "sl_overhead",
			"label": "Overhead",
			"fieldtype": "Data",
			"insert_after": "sl_pit_depth",
		},
		{
			"fieldname": "sl_hoistway_dimensions",
			"label": "Hoistway Dimensions (W x D - mm)",
			"fieldtype": "Data",
			"insert_after": "sl_overhead",
		},
		{
			"fieldname": "sl_car_dimensions",
			"label": "Car Dimensions (W x D x H - mm)",
			"fieldtype": "Data",
			"insert_after": "sl_hoistway_dimensions",
		},
		{
			"fieldname": "sl_door_type",
			"label": "Car & Hoistway Door Type",
			"fieldtype": "Data",
			"insert_after": "sl_car_dimensions",
		},
		{
			"fieldname": "sl_door_opening",
			"label": "Door Opening (W x H - mm)",
			"fieldtype": "Data",
			"insert_after": "sl_door_type",
		},
		{
			"fieldname": "sl_standard_features",
			"label": "Standard Features",
			"fieldtype": "Small Text",
			"insert_after": "sl_door_opening",
		},
		{
			"fieldname": "sl_commercial_specs",
			"label": "Commercial Brief Specs",
			"fieldtype": "Data",
			"insert_after": "sl_standard_features",
		},
		{
			"fieldname": "sl_qty",
			"label": "Qty",
			"fieldtype": "Int",
			"default": "1",
			"insert_after": "sl_commercial_specs",
		},
		{
			"fieldname": "sl_rate_per_elevator",
			"label": "Rate Per Elevator (Basic)",
			"fieldtype": "Currency",
			"insert_after": "sl_qty",
		},
		{
			"fieldname": "sl_gst_amount",
			"label": "GST @ 18%",
			"fieldtype": "Currency",
			"insert_after": "sl_rate_per_elevator",
		},
		{
			"fieldname": "sl_total_price",
			"label": "Total Price with GST",
			"fieldtype": "Currency",
			"insert_after": "sl_gst_amount",
		},
		{
			"fieldname": "sl_terms_of_payment",
			"label": "Terms of Payment",
			"fieldtype": "Small Text",
			"insert_after": "sl_total_price",
		},
		{
			"fieldname": "sl_delivery_erection",
			"label": "Delivery & Erection",
			"fieldtype": "Small Text",
			"insert_after": "sl_terms_of_payment",
		},
		{
			"fieldname": "sl_free_maintenance",
			"label": "Free Maintenance",
			"fieldtype": "Small Text",
			"insert_after": "sl_delivery_erection",
		},
		{
			"fieldname": "sl_client_scope",
			"label": "Work Not Included / Client Scope",
			"fieldtype": "Small Text",
			"insert_after": "sl_free_maintenance",
		},
		{
			"fieldname": "sl_general_terms",
			"label": "General Terms",
			"fieldtype": "Small Text",
			"insert_after": "sl_client_scope",
		},
		{
			"fieldname": "sl_quotation_follow_up_section",
			"label": "Caller Follow Up",
			"fieldtype": "Section Break",
			"insert_after": "sl_general_terms",
		},
		{
			"fieldname": "assigned_caller",
			"label": "Assigned Caller",
			"fieldtype": "Link",
			"options": "User",
			"allow_on_submit": 1,
			"insert_after": "sl_quotation_follow_up_section",
		},
		{
			"fieldname": "change_caller_btn",
			"label": "Change Caller",
			"fieldtype": "Button",
			"insert_after": "assigned_caller",
		},
		{
			"fieldname": "sl_quotation_follow_up_col",
			"fieldtype": "Column Break",
			"insert_after": "change_caller_btn",
		},
		{
			"fieldname": "next_follow_up_date",
			"label": "Next Follow Up Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "sl_quotation_follow_up_col",
		},
		{
			"fieldname": "follow_up_remarks",
			"label": "Follow Up Remarks",
			"fieldtype": "Small Text",
			"allow_on_submit": 1,
			"insert_after": "next_follow_up_date",
		},
		{
			"fieldname": "sl_meeting_history_section",
			"label": "Meeting and Follow Up History",
			"fieldtype": "Section Break",
			"insert_after": "follow_up_remarks",
		},
		{
			"fieldname": "previous_interactions_summary",
			"label": "Previous Interactions Summary",
			"fieldtype": "Small Text",
			"allow_on_submit": 1,
			"insert_after": "sl_meeting_history_section",
		},
		{
			"fieldname": "number_of_follow_up_calls_done",
			"label": "Number of Follow Up Calls Done",
			"fieldtype": "Int",
			"allow_on_submit": 1,
			"insert_after": "previous_interactions_summary",
		},
		{
			"fieldname": "developer_response_level",
			"label": "Developer Response Level",
			"fieldtype": "Select",
			"options": "\nVery Interested\nInterested\nNeutral\nHesitant\nNot Interested",
			"allow_on_submit": 1,
			"insert_after": "number_of_follow_up_calls_done",
		},
		{
			"fieldname": "sl_meeting_history_col",
			"fieldtype": "Column Break",
			"insert_after": "developer_response_level",
		},
		{
			"fieldname": "meeting_done",
			"label": "Meeting Done",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"insert_after": "sl_meeting_history_col",
		},
		{
			"fieldname": "meeting_date",
			"label": "Meeting Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"insert_after": "meeting_done",
		},
		{
			"fieldname": "meeting_outcome",
			"label": "Meeting Outcome",
			"fieldtype": "Small Text",
			"allow_on_submit": 1,
			"insert_after": "meeting_date",
		},
		{
			"fieldname": "senior_meeting_required",
			"label": "Meeting Required",
			"fieldtype": "Check",
			"allow_on_submit": 1,
			"insert_after": "meeting_outcome",
		},
		{
			"fieldname": "meeting_approval_status",
			"label": "Meeting Approval Status",
			"fieldtype": "Select",
			"options": "\nPending Approval\nApproved\nRejected",
			"read_only": 1,
			"allow_on_submit": 1,
			"depends_on": "senior_meeting_required",
			"insert_after": "senior_meeting_required",
		},
		{
			"fieldname": "assigned_senior",
			"label": "Assigned Person",
			"fieldtype": "Link",
			"options": "User",
			"allow_on_submit": 1,
			"depends_on": "senior_meeting_required",
			"insert_after": "meeting_approval_status",
		},
		{
			"fieldname": "senior_meeting_date",
			"label": "Meeting Date",
			"fieldtype": "Date",
			"allow_on_submit": 1,
			"depends_on": "senior_meeting_required",
			"insert_after": "assigned_senior",
		},
		{
			"fieldname": "senior_meeting_notes",
			"label": "Meeting Notes",
			"fieldtype": "Small Text",
			"allow_on_submit": 1,
			"depends_on": "senior_meeting_required",
			"insert_after": "senior_meeting_date",
		},
		{
			"fieldname": "follow_up_updates_tab",
			"label": "Follow Up Updates",
			"fieldtype": "Tab Break",
			"insert_after": "connections_tab",
		},
		{
			"fieldname": "follow_up_updates_html",
			"label": "Follow Up Updates",
			"fieldtype": "HTML",
			"insert_after": "follow_up_updates_tab",
		},
	],
}


def setup_sales_module_crm_fields():
	import json

	import frappe

	for fieldname in (
		"gstin",
		"gst_category",
		"site_pin_code",
		"site_address_line_1",
		"site_address_line_2",
		"site_state",
		"site_country",
	):
		cf = frappe.db.get_value("Custom Field", {"dt": "Lead", "fieldname": fieldname})
		if cf:
			frappe.delete_doc("Custom Field", cf, ignore_permissions=True)

	if qtn_fu_cf := frappe.db.get_value("Custom Field", {"dt": "Quotation", "fieldname": "follow_up_status"}):
		frappe.delete_doc("Custom Field", qtn_fu_cf, ignore_permissions=True)

	for df in CUSTOM_FIELDS.get("Quotation", []):
		if df.get("fieldtype") not in ("Section Break", "Column Break", "Tab Break", "HTML"):
			df["allow_on_submit"] = 1

	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)

	# Place "Sagar Lifts Sales" as the 1st tab on Lead (with Status right under Customer Name),
	# followed by "Details" and standard tabs.
	sl_lead_fields = [f["fieldname"] for f in CUSTOM_FIELDS["Lead"]]
	if "status" not in sl_lead_fields:
		idx = sl_lead_fields.index("customer_name") + 1
		sl_lead_fields.insert(idx, "status")
	std_lead_fields = [
		f.fieldname
		for f in frappe.get_meta("Lead", cached=False).fields
		if f.fieldname not in sl_lead_fields
	]
	frappe.make_property_setter(
		{
			"doctype": "Lead",
			"doctype_or_field": "DocType",
			"property": "field_order",
			"value": json.dumps(sl_lead_fields + std_lead_fields),
			"property_type": "Text",
		},
		is_system_generated=True,
	)
	for field in ("notes_tab", "dashboard_tab", "open_activities_html"):
		frappe.make_property_setter(
			{
				"doctype": "Lead",
				"doctype_or_field": "DocField",
				"fieldname": field,
				"property": "hidden",
				"value": "1",
				"property_type": "Check",
			},
			is_system_generated=True,
		)
	frappe.make_property_setter(
		{
			"doctype": "Lead",
			"doctype_or_field": "DocField",
			"fieldname": "activities_tab",
			"property": "label",
			"value": "Follow Up Updates",
			"property_type": "Data",
		},
		is_system_generated=True,
	)

	for field in ("first_name", "company_name"):
		frappe.make_property_setter(
			{
				"doctype": "Lead",
				"doctype_or_field": "DocField",
				"fieldname": field,
				"property": "mandatory_depends_on",
				"value": "",
				"property_type": "Data",
			},
			is_system_generated=True,
		)

	for field in ("items", "currency", "selling_price_list"):
		frappe.make_property_setter(
			{
				"doctype": "Quotation",
				"doctype_or_field": "DocField",
				"fieldname": field,
				"property": "reqd",
				"value": "0",
				"property_type": "Check",
			},
			is_system_generated=True,
		)

	for field in (
		"address_and_contact_tab",
		"terms_tab",
		"more_info_tab",
		"connections_tab",
		"valid_till",
		"currency_and_price_list",
		"currency",
		"selling_price_list",
		"ignore_pricing_rule",
		"items_section",
		"items",
		"sec_break23",
		"total_qty",
		"totals",
		"grand_total",
		"rounding_adjustment",
		"rounded_total",
		"disable_rounded_total",
		"in_words",
		"section_break_44",
		"apply_discount_on",
		"additional_discount_percentage",
		"discount_amount",
		"taxes_section",
		"tax_category",
		"taxes_and_charges",
		"shipping_rule",
		"incoterm",
		"section_break_36",
		"taxes",
		"section_break_39",
		"base_total_taxes_and_charges",
		"total_taxes_and_charges",
		"sec_tax_breakup",
		"other_charges_calculation",
	):
		frappe.make_property_setter(
			{
				"doctype": "Quotation",
				"doctype_or_field": "DocField",
				"fieldname": field,
				"property": "hidden",
				"value": "1",
				"property_type": "Check",
			},
			is_system_generated=True,
		)

	frappe.make_property_setter(
		{
			"doctype": "Quotation",
			"doctype_or_field": "DocField",
			"fieldname": "status",
			"property": "options",
			"value": "Draft\nOpen\nReplied\nPartially Ordered\nOrdered\nWon\nLost\nCancelled\nExpired",
			"property_type": "Text",
		},
		is_system_generated=True,
	)
	frappe.db.set_single_value("Selling Settings", "allow_sales_order_creation_for_expired_quotation", 1)
	frappe.db.sql(
		"UPDATE `tabQuotation` SET status = 'Open', valid_till = NULL WHERE docstatus = 1 AND status = 'Expired'"
	)

	frappe.make_property_setter(
		{
			"doctype": "Quotation",
			"doctype_or_field": "DocField",
			"fieldname": "customer_name",
			"property": "read_only",
			"value": "0",
			"property_type": "Check",
		},
		is_system_generated=True,
	)

	skip_std_submit_edit = {"naming_series", "amended_from"}
	for field in frappe.get_all(
		"DocField",
		filters={
			"parent": "Quotation",
			"fieldtype": ["not in", ["Section Break", "Column Break", "Tab Break", "HTML", "Fold", "Button"]],
		},
		pluck="fieldname",
	):
		if field in skip_std_submit_edit:
			continue
		frappe.make_property_setter(
			{
				"doctype": "Quotation",
				"doctype_or_field": "DocField",
				"fieldname": field,
				"property": "allow_on_submit",
				"value": "1",
				"property_type": "Check",
			},
			is_system_generated=True,
		)

	frappe.db.sql(
		"""UPDATE `tabQuotation` q
		JOIN `tabSL Quotation Request` qr ON qr.name = q.quotation_request
		SET q.site_name = qr.site_name
		WHERE ifnull(q.site_name, '') = '' AND ifnull(qr.site_name, '') != ''"""
	)
	frappe.db.sql(
		"""UPDATE `tabQuotation` q
		JOIN `tabLead` l ON l.name = q.party_name
		SET q.site_name = l.site_name
		WHERE q.quotation_to = 'Lead' AND ifnull(q.site_name, '') = '' AND ifnull(l.site_name, '') != ''"""
	)

	frappe.clear_cache(doctype="Lead")
	frappe.clear_cache(doctype="Opportunity")
	frappe.clear_cache(doctype="Quotation")
