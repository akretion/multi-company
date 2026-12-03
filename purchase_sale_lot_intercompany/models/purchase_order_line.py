# Copyright 2026 Akretion (https://www.akretion.com).
# @author Kévin Roche <kevin.roche@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, models
from odoo.exceptions import UserError


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    def write(self, vals):
        res = super().write(vals)
        if "lot_id" in vals and not self.env.context.get("skip_intercompany_lot_sync"):
            self._sync_intercompany_sale_lot()
        return res

    def _sync_intercompany_sale_lot(self):
        sale_lines = (
            self.env["sale.order.line"]
            .sudo()
            .search([("auto_purchase_line_id", "in", self.ids)])
        )
        old_lots = sale_lines.lot_id
        for sale_line in sale_lines:
            dest_company = sale_line.company_id
            if not dest_company.propagated_serial_number:
                continue
            if sale_line.qty_delivered:
                raise UserError(
                    _(
                        "You cannot change the lot of %(line)s: the intercompany "
                        "sale order %(order)s is already delivered."
                    )
                    % {
                        "line": sale_line.auto_purchase_line_id.display_name,
                        "order": sale_line.order_id.name,
                    }
                )
            source_lot = sale_line.auto_purchase_line_id.lot_id
            new_lot = (
                source_lot.get_inter_company_lot(dest_company)
                if source_lot
                else self.env["stock.lot"]
            )
            sale_line.with_company(dest_company).with_context(
                skip_intercompany_lot_sync=True
            ).write({"lot_id": new_lot.id})
        (old_lots - sale_lines.lot_id)._unlink_intercompany_orphan_lots()
