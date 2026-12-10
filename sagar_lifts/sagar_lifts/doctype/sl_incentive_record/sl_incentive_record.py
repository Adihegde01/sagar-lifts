# Copyright (c) 2026, Sagar Lifts and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

SHARE_AMOUNT_FIELDS = (
	"scouter_share",
	"caller_share",
	"senior_share",
	"admin_share",
	"additional_member_1_share",
)
SHARE_PERCENT_FIELDS = (
	"scouter_share_percent",
	"caller_share_percent",
	"senior_share_percent",
	"admin_share_percent",
)


INCENTIVE_ROLES = ("scouter", "caller", "senior", "admin")


class SLIncentiveRecord(Document):
	def validate(self):
		total_amount = flt(self.total_incentive_amount)
		for role in INCENTIVE_ROLES:
			if not self.get(f"{role}_involved"):
				self.set(f"{role}_share", 0)
				self.set(f"{role}_share_percent", 0)
			elif total_amount > 0:
				pct = flt(self.get(f"{role}_share_percent"))
				share = flt(self.get(f"{role}_share"))
				if pct > 0 and not share:
					self.set(f"{role}_share", flt((total_amount * pct) / 100.0, 2))
				elif share > 0 and not pct:
					self.set(f"{role}_share_percent", flt((share / total_amount) * 100.0, 2))

		self.total_shares_allocated = flt(sum(flt(self.get(f)) for f in SHARE_AMOUNT_FIELDS), 2)
		self.total_percent_allocated = flt(sum(flt(self.get(f)) for f in SHARE_PERCENT_FIELDS), 2)
		self.balance_unallocated = flt(total_amount - flt(self.total_shares_allocated), 2)

	def on_update_after_submit(self):
		self.validate()
		self.db_update()

	def before_submit(self):
		# "Total Shares Allocated must equal Total Incentive Amount before the
		# record can be submitted. Sales Admin must account for every rupee."
		# (Section 5, MUST) — only enforced at submit when an incentive amount is set.
		if flt(self.total_incentive_amount) > 0 and abs(flt(self.balance_unallocated)) > 0.01:
			frappe.throw(
				_(
					"Total Shares Allocated (₹{0}) must equal Total Incentive Amount (₹{1}) "
					"before this record can be submitted — every rupee must be accounted for."
				).format(self.total_shares_allocated, self.total_incentive_amount)
			)
