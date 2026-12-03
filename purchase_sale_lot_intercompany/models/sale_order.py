# Copyright 2026 Akretion (https://www.akretion.com).
# @author Kévin Roche <kevin.roche@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def unlink(self):
        lots = self.sudo().order_line.lot_id
        res = super().unlink()
        lots._unlink_intercompany_orphan_lots()
        return res
