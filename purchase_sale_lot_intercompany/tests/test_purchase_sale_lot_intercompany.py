# Copyright 2023 Akretion (https://www.akretion.com).
# @author Kévin Roche <kevin.roche@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import UserError

from odoo.addons.purchase_sale_stock_inter_company.tests.test_inter_company_purchase_sale_stock import (  # noqa: B950
    TestPurchaseSaleStockInterCompany,
)


class TestPurchaseSaleLotIntercompany(TestPurchaseSaleStockInterCompany):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.lot_test = cls.env["stock.lot"].create(
            {
                "name": "lot_test",
                "product_id": cls.product.id,
                "company_id": cls.warehouse_a.company_id.id,
            }
        )
        cls.purchase_company_a.order_line[0].lot_id = cls.lot_test

    def test_with_propagated_serial_number(self):
        self.company_b.propagated_serial_number = True
        sale = self._approve_po()
        self.assertEqual(sale.order_line[0].lot_id.name, "lot_test")

    def test_without_propagated_serial_number(self):
        sale = self._approve_po()
        self.assertFalse(sale.order_line[0].lot_id)

    def _create_source_lot(self, name):
        return self.env["stock.lot"].create(
            {
                "name": name,
                "product_id": self.product.id,
                "company_id": self.warehouse_a.company_id.id,
            }
        )

    def test_propagated_lot_is_marked(self):
        self.company_b.propagated_serial_number = True
        sale = self._approve_po().sudo()
        self.assertEqual(
            sale.order_line[0].lot_id.intercompany_source_lot_id, self.lot_test
        )

    def test_change_lot(self):
        self.company_b.propagated_serial_number = True
        self.company_b.allow_to_change_lot_on_confirmed_so = True
        sale = self._approve_po().sudo()
        old_lot = sale.order_line[0].lot_id
        self.purchase_company_a.order_line[0].lot_id = self._create_source_lot(
            "lot_test_2"
        )
        new_lot = sale.order_line[0].lot_id
        self.assertEqual(new_lot.name, "lot_test_2")
        self.assertEqual(new_lot.company_id, self.company_b)
        self.assertFalse(old_lot.exists())

    def test_change_lot_draft_sale(self):
        self.company_b.propagated_serial_number = True
        self.company_b.sale_auto_validation = False
        sale = self._approve_po().sudo()
        self.purchase_company_a.order_line[0].lot_id = self._create_source_lot(
            "lot_test_2"
        )
        self.assertEqual(sale.order_line[0].lot_id.name, "lot_test_2")

    def test_change_lot_confirmed_sale_not_allowed(self):
        self.company_b.propagated_serial_number = True
        self.company_b.allow_to_change_lot_on_confirmed_so = False
        self._approve_po()
        with self.assertRaises(UserError):
            self.purchase_company_a.order_line[0].lot_id = self._create_source_lot(
                "lot_test_2"
            )

    def test_remove_lot(self):
        self.company_b.propagated_serial_number = True
        self.company_b.allow_to_change_lot_on_confirmed_so = True
        sale = self._approve_po().sudo()
        old_lot = sale.order_line[0].lot_id
        self.purchase_company_a.order_line[0].lot_id = False
        self.assertFalse(sale.order_line[0].lot_id)
        self.assertFalse(old_lot.exists())

    def test_change_lot_without_propagation(self):
        sale = self._approve_po().sudo()
        self.purchase_company_a.order_line[0].lot_id = self._create_source_lot(
            "lot_test_2"
        )
        self.assertFalse(sale.order_line[0].lot_id)

    def test_cancel_keeps_lot(self):
        self.company_b.propagated_serial_number = True
        self.company_b.sale_auto_validation = False
        sale = self._approve_po().sudo()
        lot = sale.order_line[0].lot_id
        self.purchase_company_a.button_cancel()
        self.assertEqual(sale.state, "cancel")
        self.assertTrue(lot.exists())

    def test_unlink_sale_removes_orphan_lot(self):
        self.company_b.propagated_serial_number = True
        self.company_b.sale_auto_validation = False
        sale = self._approve_po().sudo()
        lot = sale.order_line[0].lot_id
        self.purchase_company_a.button_cancel()
        sale.unlink()
        self.assertFalse(lot.exists())

    def test_unlink_sale_keeps_existing_lot(self):
        self.company_b.propagated_serial_number = True
        self.company_b.sale_auto_validation = False
        existing_lot = self.env["stock.lot"].create(
            {
                "name": "lot_test",
                "product_id": self.product.id,
                "company_id": self.company_b.id,
            }
        )
        sale = self._approve_po().sudo()
        self.assertEqual(sale.order_line[0].lot_id, existing_lot)
        self.purchase_company_a.button_cancel()
        sale.unlink()
        self.assertTrue(existing_lot.exists())

    def test_unlink_source_lot_removes_orphan_lot(self):
        source_lot = self._create_source_lot("lot_test_4")
        lot = source_lot.get_inter_company_lot(self.company_b)
        source_lot.unlink()
        self.assertFalse(lot.exists())

    def test_unlink_source_lot_keeps_used_lot(self):
        self.company_b.propagated_serial_number = True
        sale = self._approve_po().sudo()
        lot = sale.order_line[0].lot_id
        self.lot_test.unlink()
        self.assertTrue(lot.exists())
        self.assertFalse(lot.intercompany_source_lot_id)
