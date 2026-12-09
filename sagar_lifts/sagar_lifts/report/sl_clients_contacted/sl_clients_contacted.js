// Copyright (c) 2026, Sagar Lifts and contributors
// For license information, please see license.txt

function set_timeframe_dates(report, timeframe) {
	const today = frappe.datetime.get_today();
	let from_date = today;
	let to_date = today;

	if (timeframe === "This Week") {
		from_date = frappe.datetime.week_start();
		to_date = frappe.datetime.week_end();
	} else if (timeframe === "This Month") {
		from_date = frappe.datetime.month_start();
		to_date = frappe.datetime.month_end();
	} else if (timeframe === "Custom Range") {
		return;
	}

	report.set_filter_value("from_date", from_date);
	report.set_filter_value("to_date", to_date);
}

frappe.query_reports["SL Clients Contacted"] = {
	filters: [
		{
			fieldname: "timeframe",
			label: __("Timeframe"),
			fieldtype: "Select",
			options: "Today\nThis Week\nThis Month\nCustom Range",
			default: "Today",
			on_change(report) {
				set_timeframe_dates(report, report.get_filter_value("timeframe"));
			},
		},
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
		{
			fieldname: "caller",
			label: __("Caller"),
			fieldtype: "Link",
			options: "User",
		},
	],
};
