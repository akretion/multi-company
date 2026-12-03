# Copyright (c) 2026 Akretion (https://www.akretion.com).
# @author Kévin Roche <kevin.roche@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    def button_cancel(self):
        lots = self.sudo().order_line.lot_id
        res = super().button_cancel()
        lots._unlink_intercompany_orphan_lots()
        return res

    def unlink(self):
        lots = self.sudo().order_line.lot_id
        res = super().unlink()
        lots._unlink_intercompany_orphan_lots()
        return res
