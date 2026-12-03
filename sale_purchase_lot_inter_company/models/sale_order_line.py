# Copyright (c) 2026 Akretion (https://www.akretion.com).
# @author Kévin Roche <kevin.roche@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, models
from odoo.exceptions import UserError


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def write(self, vals):
        res = super().write(vals)
        if "lot_id" in vals and not self.env.context.get("skip_intercompany_lot_sync"):
            self._sync_intercompany_purchase_lot()
        return res

    def _sync_intercompany_purchase_lot(self):
        purchase_lines = (
            self.env["purchase.order.line"]
            .sudo()
            .search([("auto_sale_line_id", "in", self.ids)])
        )
        old_lots = purchase_lines.lot_id
        for purchase_line in purchase_lines:
            dest_company = purchase_line.company_id
            if not dest_company.propagated_serial_number_so_po:
                continue
            if purchase_line.qty_received:
                raise UserError(
                    _(
                        "You cannot change the lot of %(line)s: the intercompany "
                        "purchase order %(order)s is already received."
                    )
                    % {
                        "line": purchase_line.auto_sale_line_id.display_name,
                        "order": purchase_line.order_id.name,
                    }
                )
            source_lot = purchase_line.auto_sale_line_id.lot_id
            new_lot = (
                source_lot.get_inter_company_lot(dest_company)
                if source_lot
                else self.env["stock.lot"]
            )
            purchase_line.with_context(skip_intercompany_lot_sync=True).write(
                {"lot_id": new_lot.id}
            )
            purchase_line.move_ids.filtered(
                lambda m: m.state not in ("done", "cancel")
            ).write({"restrict_lot_id": new_lot.id})
        (old_lots - purchase_lines.lot_id)._unlink_intercompany_orphan_lots()
