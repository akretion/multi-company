# Copyright (c) 2026 Akretion (https://www.akretion.com).
# @author Kévin Roche <kevin.roche@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    def unlink(self):
        lots = self.sudo().lot_id
        res = super().unlink()
        lots._unlink_intercompany_orphan_lots()
        return res
