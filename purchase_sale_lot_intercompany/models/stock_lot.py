# Copyright 2023 Akretion (https://www.akretion.com).
# @author Kévin Roche <kevin.roche@akretion.com>
# @author Guillaume MASSON <guillaume.masson@groupevoltaire.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class StockProductionLot(models.Model):
    _inherit = "stock.lot"

    intercompany_source_lot_id = fields.Many2one(
        comodel_name="stock.lot",
        string="Intercompany Source Lot",
        readonly=True,
        copy=False,
        index=True,
        ondelete="set null",
    )

    def prepare_intercompany_lot_values(self, company):
        return {
            "name": self.name,
            "product_id": self.product_id.id,
            "company_id": company.id,
            "intercompany_source_lot_id": self.id,
        }

    def get_inter_company_lot(self, company):
        self.ensure_one()
        lot = self.sudo().search(
            [
                ("name", "=", self.name),
                ("product_id", "=", self.product_id.id),
                ("company_id", "=", company.id),
            ]
        )
        if not lot:
            lot = self.sudo().create(self.prepare_intercompany_lot_values(company))
        return lot

    def _get_used_lots(self):
        domain = [("lot_id", "in", self.ids)]
        restricted_moves = (
            self.env["stock.move"]
            .sudo()
            .search([("restrict_lot_id", "in", self.ids), ("state", "!=", "cancel")])
        )
        return (
            self.env["stock.move.line"].sudo().search(domain).lot_id
            | self.env["stock.quant"].sudo().search(domain).lot_id
            | self.env["sale.order.line"].sudo().search(domain).lot_id
            | self.env["purchase.order.line"].sudo().search(domain).lot_id
            | restricted_moves.restrict_lot_id
        )

    def _get_intercompany_orphan_lots(self):
        lots = self.sudo().exists().filtered("intercompany_source_lot_id")
        if not lots:
            return lots
        return lots - lots._get_used_lots()

    def _unlink_intercompany_orphan_lots(self):
        orphan_lots = self._get_intercompany_orphan_lots()
        if orphan_lots:
            orphan_lots.unlink()

    def unlink(self):
        if not self:
            return super().unlink()
        orphan_lots = (
            self.sudo()
            .search([("intercompany_source_lot_id", "in", self.ids)])
            ._get_intercompany_orphan_lots()
        ) - self
        res = super().unlink()
        if orphan_lots:
            orphan_lots.unlink()
        return res
