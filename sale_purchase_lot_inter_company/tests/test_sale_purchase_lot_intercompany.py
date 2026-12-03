# Copyright (c) 2025 Akretion (https://www.akretion.com).
# @author Kévin Roche <kevin.roche@akretion.com>
# @author Guillaume MASSON <guillaume.masson@groupevoltaire.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.addons.sale_purchase_stock_inter_company.tests.test_inter_company_sale_purchase_stock import (  # noqa: B950
    TestSalePurchaseStockInterCompanyBase,
)


class TestSalePurchaseLotInterCompanyBase(TestSalePurchaseStockInterCompanyBase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.lot_test = cls.env["stock.lot"].create(
            {
                "name": "lot_test",
                "product_id": cls.product.id,
                "company_id": cls.warehouse_b.company_id.id,
            }
        )
        cls.sale_company_a.order_line[0].lot_id = cls.lot_test


class TestSalePurchaseLotInterCompany(TestSalePurchaseLotInterCompanyBase):
    def test_with_propagated_serial_number_so_po(self):
        self.company_b.propagated_serial_number_so_po = True
        purchase = self._confirm_so()
        self.assertEqual(purchase.order_line[0].lot_id.name, "lot_test")

    def test_without_propagated_serial_number_so_po(self):
        purchase = self._confirm_so()
        self.assertFalse(purchase.order_line[0].lot_id)

    def _create_source_lot(self, name):
        return self.env["stock.lot"].create(
            {
                "name": name,
                "product_id": self.product.id,
                "company_id": self.sale_company_a.company_id.id,
            }
        )

    def _allow_lot_change_on_confirmed_so(self):
        self.env["res.company"].search([]).write(
            {"allow_to_change_lot_on_confirmed_so": True}
        )

    def test_propagated_lot_is_marked(self):
        self.company_b.propagated_serial_number_so_po = True
        source_lot = self._create_source_lot("lot_test_1")
        self.sale_company_a.order_line[0].lot_id = source_lot
        purchase = self._confirm_so().sudo()
        self.assertEqual(
            purchase.order_line[0].lot_id.intercompany_source_lot_id, source_lot
        )

    def test_change_lot(self):
        self.company_b.propagated_serial_number_so_po = True
        self._allow_lot_change_on_confirmed_so()
        purchase = self._confirm_so().sudo()
        old_lot = purchase.order_line[0].lot_id
        self.sale_company_a.order_line[0].lot_id = self._create_source_lot("lot_test_2")
        new_lot = purchase.order_line[0].lot_id
        self.assertEqual(new_lot.name, "lot_test_2")
        self.assertEqual(new_lot.company_id, self.company_b)
        if old_lot.intercompany_source_lot_id:
            self.assertFalse(old_lot.exists())

    def test_remove_lot(self):
        self.company_b.propagated_serial_number_so_po = True
        self._allow_lot_change_on_confirmed_so()
        purchase = self._confirm_so().sudo()
        self.sale_company_a.order_line[0].lot_id = False
        self.assertFalse(purchase.order_line[0].lot_id)

    def test_change_lot_without_propagation(self):
        self._allow_lot_change_on_confirmed_so()
        purchase = self._confirm_so().sudo()
        self.sale_company_a.order_line[0].lot_id = self._create_source_lot("lot_test_2")
        self.assertFalse(purchase.order_line[0].lot_id)

    def test_unlink_purchase_removes_orphan_lot(self):
        self.company_b.propagated_serial_number_so_po = True
        self.sale_company_a.order_line[0].lot_id = self._create_source_lot("lot_test_3")
        purchase = self._confirm_so().sudo()
        lot = purchase.order_line[0].lot_id
        self.assertTrue(lot.intercompany_source_lot_id)
        purchase.button_cancel()
        purchase.unlink()
        self.assertFalse(lot.exists())

    def test_unlink_source_lot_removes_orphan_lot(self):
        source_lot = self._create_source_lot("lot_test_4")
        lot = source_lot.get_inter_company_lot(self.company_b)
        source_lot.unlink()
        self.assertFalse(lot.exists())

    def test_unlink_source_lot_keeps_used_lot(self):
        self.company_b.propagated_serial_number_so_po = True
        source_lot = self._create_source_lot("lot_test_5")
        self.sale_company_a.order_line[0].lot_id = source_lot
        purchase = self._confirm_so().sudo()
        lot = purchase.order_line[0].lot_id
        source_lot.unlink()
        self.assertTrue(lot.exists())
        self.assertFalse(lot.intercompany_source_lot_id)
