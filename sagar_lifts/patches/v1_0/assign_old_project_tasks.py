"""Projects made before stage-by-stage assignment have tasks nobody is assigned
to, so they show in no one's My Tasks. Assign each open task whose step before
it is done (or that has none) — the same rule new projects follow."""

import frappe

from sagar_lifts.sagar_lifts.doc_events import PROJECT_TASKS, TASK_DONE, assign_task


def execute():
	for project, sales_order in frappe.get_all(
		"Project", filters={"sales_order": ("is", "set")}, fields=["name", "sales_order"], as_list=True
	):
		if not frappe.db.exists("Sales Order", sales_order):
			continue
		order = frappe.get_doc("Sales Order", sales_order)
		status = dict(frappe.get_all("Task", filters={"project": project}, fields=["subject", "status"], as_list=True))
		for subject, role, after in PROJECT_TASKS:
			if status.get(subject) in (None, *TASK_DONE) or (after and status.get(after) not in TASK_DONE):
				continue
			for name in frappe.get_all(
				"Task", {"project": project, "subject": subject, "status": ("not in", TASK_DONE)}, pluck="name"
			):
				task = frappe.get_doc("Task", name)
				if not task.get("_assign") or task._assign == "[]":
					assign_task(order, task, role)
