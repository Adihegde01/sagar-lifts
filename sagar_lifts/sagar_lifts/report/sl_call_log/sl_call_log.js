// Copyright (c) 2026, Sagar Lifts and contributors
// For license information, please see license.txt

function sl_call_log_set_dates(report, timeframe) {
	const today = frappe.datetime.get_today();
	if (timeframe === "Today") {
		report.set_filter_value("from_date", today);
		report.set_filter_value("to_date", today);
	} else if (timeframe === "This Week") {
		report.set_filter_value("from_date", frappe.datetime.week_start());
		report.set_filter_value("to_date", frappe.datetime.week_end());
	} else if (timeframe === "This Month") {
		report.set_filter_value("from_date", frappe.datetime.month_start());
		report.set_filter_value("to_date", frappe.datetime.month_end());
	} else if (timeframe === "All Time") {
		report.set_filter_value("from_date", "");
		report.set_filter_value("to_date", "");
	}
}

frappe.query_reports["SL Call Log"] = {
	filters: [
		{
			fieldname: "lead",
			label: __("Lead"),
			fieldtype: "Link",
			options: "Lead",
		},
		{
			fieldname: "caller",
			label: __("Caller"),
			fieldtype: "Link",
			options: "User",
		},
		{
			fieldname: "quotation",
			label: __("Quotation"),
			fieldtype: "Link",
			options: "Quotation",
		},
		{
			fieldname: "timeframe",
			label: __("Timeframe"),
			fieldtype: "Select",
			options: "All Time\nToday\nThis Week\nThis Month\nCustom Range",
			default: "All Time",
			on_change(report) {
				sl_call_log_set_dates(report, report.get_filter_value("timeframe"));
			},
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
		},
	],
};
